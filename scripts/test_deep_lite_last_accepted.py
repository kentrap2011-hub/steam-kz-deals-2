"""Offline regression for historical publication; never mutate production."""
import copy
import unittest
from unittest.mock import patch

import deep_lite
import deep_lite_last_accepted as history
import progressive_personalization as progressive
import priority_ranking
import purchase_offer_model_v3_shadow as v3
import card_explanation_policy as explanations


def entry(tag, status="fit", points=42, date="2026-12-02T00:00:00+00:00"):
    e = dict(appid="123", title="Example", work_id=tag*64,
             profile_pin_sha256="b"*64, profile_semantic_sha256="c"*64,
             dossier_content_sha256="d"*64, authorization_id="e"*64,
             dossier_path="data/cache/dossier_v3/App_123--"+"f"*64+".json",
             accepted_at_utc=date, source_path="data/ai_inbox/deep_lite/results/batch_"+"a"*64+".json",
             positives=["Specific positive"], negatives=["Specific negative"],
             nuances=["Specific nuance"], placement_reason="Specific comparison",
             fit_status=status, fit_points=points if status=="fit" else None,
             anchor_span=["rating:one", None] if status=="fit" else None)
    e["item_id"]=deep_lite.item_id(e)
    high,low=e["anchor_span"] or [None,None]
    result={"contract":deep_lite.CONTRACT,"schema_version":1,
            **{k:e[k] for k in (*deep_lite.IDENTITY_FIELDS,*deep_lite.SECTIONS,"placement_reason","fit_status")},
            "relative_placement":{"higher_anchor_id":high,"lower_anchor_id":low}}
    e["result_sha256"]=deep_lite.sha256(result)
    return e


def state(*entries):
    return {"contract":deep_lite.STATE_CONTRACT,"schema_version":1,
            "entries":{e["item_id"]:e for e in entries}}


class LastAccepted(unittest.TestCase):
    def test_latest_definitive_and_exact_identity(self):
        old=entry("1", points=52)
        recent=entry("2", points=30,date="2026-12-03T00:00:00+00:00")
        insufficient=entry("3","insufficient",date="2026-12-04T00:00:00+00:00")
        idx=history.latest_definitive(state(old,recent,insufficient))
        self.assertEqual(idx["123"]["fit_points"],30)
        self.assertIsNone(history.publication_entry(idx,appid="123",title="Other edition"))
        self.assertIsNone(history.publication_entry(idx,appid="123",title="Example",current_entry={"fit_status":"not_fit"}))
        self.assertEqual(history.publication_entry(idx,appid="123",title="Example",current_entry=insufficient),recent)
        neg=entry("4","not_fit",date="2026-12-05T00:00:00+00:00")
        self.assertEqual(history.latest_definitive(state(old,recent,neg))["123"]["fit_status"],"not_fit")
        neg["result_sha256"]="0"*64
        self.assertEqual(history.latest_definitive(state(old,recent,neg)),{})

    def test_projection_preserves_ordinal_and_v3_eligibility(self):
        old=entry("1", points=42)
        old["acceptance_commit"]="a"*40
        strict={"analysis_state":"not_analyzed","analysis_tier":3,
                "effective_analysis_source":"none","deep_authoritative_completed":False,
                "last_accepted_publication":old}
        before=copy.deepcopy(strict)
        card=progressive.publication_state(strict)
        self.assertEqual(strict,before)
        self.assertEqual(card["current_analysis_state"],"not_analyzed")
        self.assertFalse(card["deep_authoritative_completed"])
        self.assertTrue(card["deep_lite_publication"]["refresh_pending"])
        card.update(id="game:123",base_appids=["123"],family_type="base_game",
                    direct_user_evidence={"rating":5},wishlist=True)
        breakdown=priority_ranking.build_score_breakdown(card,priority_ranking.load_final_policy())
        self.assertEqual(breakdown["personal_score"],46)
        card["personal_score"]=breakdown["personal_score"]
        self.assertIn("123",v3.accepted_game_index([card]))
        strict["last_accepted_publication"]={**entry("2","not_fit"),"acceptance_commit":"a"*40}
        self.assertEqual(progressive.publication_state(strict)["analysis_state"],"analyzed_not_fit")

    def test_card_proof_cannot_self_authorize(self):
        old=entry("1", points=42)
        old["acceptance_commit"]="a"*40
        strict={"analysis_state":"not_analyzed","analysis_tier":3,
                "effective_analysis_source":"none","deep_authoritative_completed":False,
                "last_accepted_publication":old}
        card=progressive.publication_state(strict)
        card.update(id="game:123",base_appids=["123"],family_type="base_game")
        self.assertTrue(progressive.publication_card_matches(card,strict))
        self.assertFalse(progressive.publication_card_matches(card,None))
        for field,value in (("base_appids",["456"]),("deep_lite_fit_points",56),
                            ("analysis_semantic_generation_id","fake"),("pass2_attempted",True)):
            tampered=copy.deepcopy(card)
            tampered[field]=value
            self.assertFalse(progressive.publication_card_matches(tampered,strict),field)
        tampered=copy.deepcopy(card)
        tampered["deep_lite_publication"]["acceptance_commit"]="b"*40
        self.assertFalse(progressive.publication_card_matches(tampered,strict))
        # A genuine insufficient current attempt may be recorded without
        # replacing the last definitive score or claiming completion.
        strict["pass2_attempted"]=True
        strict["deep_stage_state"]="incomplete_or_recovery"
        card=progressive.publication_state(strict)
        card.update(id="game:123",base_appids=["123"],family_type="base_game")
        self.assertTrue(progressive.publication_card_matches(card,strict))

    def test_accepted_gameplay_language_is_not_commercial(self):
        for text in (
            "Разные сценарии меняют задачи.",
            "Разные подходы к короткой сцене.",
            "Понятный рубеж эвакуации.",
            "Высокая цена ошибки даёт ощущение мастерства.",
            "История о вине и цене амбиций.",
            "Функциональное развитие, а не только рейтинг боя.",
        ):
            self.assertFalse(explanations.positive_has_commercial_language(text, accepted_lite=True), text)
        for text in (
            "Цена игры снижена.", "Скидка выгодна.", "Стоит 300 рублей.",
            "Рейтинг покупки высокий.", "Цена игры и сценарии интересные.",
            "Цена ошибки высока, но скидка выгодна.",
        ):
            self.assertTrue(explanations.positive_has_commercial_language(text, accepted_lite=True), text)
        self.assertTrue(explanations.positive_has_commercial_language("Разные сценарии."))
        original=["Низкая цена игры.", "Разные сценарии меняют задачи.", "Понятный рубеж эвакуации."]
        self.assertEqual(explanations.historical_lite_visible_positives(original),original[1:])
        self.assertEqual(original[0],"Низкая цена игры.")

    def test_real_committed_history(self):
        original=deep_lite.state()
        if not original["entries"]:
            self.skipTest("No accepted state in this checkout")
        selected=history.latest_definitive(original)
        self.assertGreater(len(selected),0)
        verified=history.accepted_publication_index(original)
        self.assertGreater(len(verified),0,"Canonical acceptance and original Dossier proof must restore real history")
        idx=progressive.build_state_index()
        # On real committed data, compare every field consumed by PASS 1.
        # Fail immediately if work preparation performs publication-only proof
        # or any display-date / Dossier-stage lookup.
        with (
            patch.object(history, 'accepted_publication_index', side_effect=AssertionError('historical publication in work preparation')),
            patch.object(progressive.progressive_profile_content_dates, 'profile_version_date', side_effect=AssertionError('display date in work preparation')),
            patch.object(progressive.progressive_deep_history, 'latest_completed', side_effect=AssertionError('historical completion in work preparation')),
            patch.object(progressive.progressive_pass2, 'dossier_stage_state', side_effect=AssertionError('Dossier presentation in work preparation')),
            patch.object(progressive.progressive_pass2, 'deep_recovery_state', side_effect=AssertionError('recovery presentation in work preparation')),
        ):
            work = progressive.build_pass1_work_state_index()
        fields = ('analysis_state', 'analysis_semantic_source', 'deep_authoritative_completed')
        self.assertEqual(work, {k: {field: row.get(field) for field in fields} for k, row in idx.items()})
        print("PASS1_CURRENT_STATE_EQUIVALENCE_OK", len(work))
        provisional=[s for s in idx.values() if s.get("last_accepted_publication")]
        self.assertGreater(len(provisional),0,"Real current catalogue must retain historical assessments")
        for s in provisional:
            self.assertFalse(s["deep_authoritative_completed"])
            self.assertTrue(progressive.publication_state(s)["deep_lite_publication"]["refresh_pending"])
        print("verified historical AppIDs",len(verified),"current provisional families",len(provisional))


if __name__=="__main__":
    unittest.main()
