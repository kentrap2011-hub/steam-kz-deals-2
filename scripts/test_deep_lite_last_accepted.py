"""Offline regression for historical publication; never mutate production."""
import copy
import os
import unittest
from functools import wraps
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


def legacy_repin_policy(fn):
    @wraps(fn)
    def run(*args, **kwargs):
        cfg = copy.deepcopy(deep_lite.contract())
        cfg.pop("sale_episode_policy", None)
        cfg.pop("refresh_policy", None)
        cfg.pop("queue_policy", None)
        with patch.object(deep_lite, "contract", return_value=cfg):
            return fn(*args, **kwargs)
    return run


class LastAccepted(unittest.TestCase):
    def test_scoped_exact_git_inputs_and_negative_queries(self):
        import subprocess
        import tempfile
        from pathlib import Path
        from dossier_v3_canonical import _read_only_git_scope
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            def direct(*args):
                return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.DEVNULL)
            direct("init", "-q")
            direct("config", "user.name", "Fixture")
            direct("config", "user.email", "fixture@example.com")
            path = root / "data/example.json"
            path.parent.mkdir()
            path.write_text('{"old":1}')
            direct("add", ".")
            direct("commit", "-m", "old")
            first = direct("rev-parse", "HEAD").decode().strip()
            path.write_text('{"new":2}')
            direct("add", ".")
            direct("commit", "-m", "new")
            head = direct("rev-parse", "HEAD").decode().strip()
            queries = [("show", first + ":data/example.json"),
                       ("show", head + "^:data/example.json"),
                       ("rev-parse", head + "^"),
                       ("show", "-s", "--format=%s", head),
                       ("ls-tree", "-r", "--name-only", head, "--", "data"),
                       ("log", "--first-parent", "--format=%H", head, "--", "data"),
                       ("merge-base", "--is-ancestor", first, head)]
            with patch.object(history, "ROOT", root), _read_only_git_scope():
                for args in queries:
                    for _ in range(2):
                        self.assertEqual(history._git(*args), direct(*args))
                for args in (("show", head + ":data/missing.json"),
                             ("merge-base", "--is-ancestor", head, first)):
                    with self.assertRaises(subprocess.CalledProcessError):
                        history._git(*args)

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

    def test_original_manual_candidate_requires_exact_manifest_and_self_hash(self):
        material = {"contract": deep_lite.WORK_CONTRACT, "schema_version": 1,
                    "mode": "production_active", "active": True, "items": []}
        manifest = deep_lite.sha256(material)
        path = "data/ai_inbox/deep_lite/results/batch_" + manifest + ".json"
        work = {**material, "manual_manifest_id": manifest,
                "manual_submission_path": path}
        self.assertEqual(history._historical_manual_candidate(work, manifest, path), work)
        for bad in ({**work, "active": False}, {**work, "mode": "pilot_only"},
                    {**work, "manual_submission_path": "wrong"},
                    {**work, "manual_manifest_id": "0"*64},
                    {**work, "extra": "changed bytes"}):
            self.assertIsNone(history._historical_manual_candidate(bad, manifest, path))
        batch = {"manifest_id": manifest}
        history._original_manual_work.cache_clear()
        try:
            with patch.object(history, "_committed_json", return_value=batch), \
                 patch.object(history, "_nearby_original_manual_work", return_value=None), \
                 patch("ingest_deep_lite.committed_manual_work", return_value=work) as fallback:
                self.assertEqual(history._original_manual_work("a"*40, path), (work, batch))
                fallback.assert_called_once_with(path, batch)
            history._original_manual_work.cache_clear()
            with patch.object(history, "_committed_json", return_value=batch), \
                 patch.object(history, "_nearby_original_manual_work", return_value=None), \
                 patch("ingest_deep_lite.committed_manual_work", return_value=None):
                with self.assertRaises(ValueError):
                    history._original_manual_work("a"*40, path)
        finally:
            history._original_manual_work.cache_clear()

    def test_batched_receipt_history_preserves_original_writer_and_parent_gate(self):
        import json
        import subprocess
        import tempfile
        from pathlib import Path
        from dossier_v3_canonical import _read_only_git_scope

        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def git(*args):
                return subprocess.check_output(["git","-C",str(root),*args],stderr=subprocess.DEVNULL).decode().strip()
            git("init","-q")
            git("config","user.name","steam-kz-bot")
            git("config","user.email","steam-kz-bot@users.noreply.github.com")
            (root/"marker").write_text("initial")
            git("add",".")
            git("commit","-qm","initial")
            # Deliberately make a non-state commit between state writes.
            # Path-limited log must use the actual first parent, not the
            # preceding state-changing commit.
            def write(doc,accepted,author="steam-kz-bot@users.noreply.github.com"):
                for path,value in ((history.STATE_PATH,doc),(history.REPORT_PATH,{"accepted":accepted})):
                    p=root/path
                    p.parent.mkdir(parents=True,exist_ok=True)
                    p.write_text(json.dumps(value),encoding="utf-8")
                git("config","user.email",author)
                git("add",".")
                git("commit","-qm","data(deep-lite): ingest independent exact-bound one-pass results")
                return git("rev-parse","HEAD")
            a,b,c=entry("1"),entry("2"),entry("3")
            def row(e):
                return {k:e[k] for k in ("item_id","appid","fit_points")}
            good=write(state(a),[row(a)])
            # Noncanonical author cannot create an authoritative receipt.
            write(state(a,b),[row(b)],"other@example.org")
            git("config","user.email","steam-kz-bot@users.noreply.github.com")
            (root/"marker").write_text("next")
            git("add","marker")
            git("commit","-qm","unrelated input")
            parent=git("rev-parse","HEAD")
            # A report that repeats an already-existing result must not
            # retrospectively grant acceptance to an unauthorized writer.
            last=write(state(a,b,c),[row(b),row(c)])
            self.assertEqual(git("rev-parse",last+"^"),parent)
            history._accepted_receipts.cache_clear()
            try:
                with patch.object(history,"ROOT",root), _read_only_git_scope():
                    actual=history._accepted_receipts(last,deep_lite.sha256(state(a,b,c)))
                    self.assertEqual(actual,{a["item_id"]:good,c["item_id"]:last})
                    self.assertEqual(history._accepted_receipts(last,"0"*64),{})
            finally:
                history._accepted_receipts.cache_clear()

    def test_receipt_state_reader_reuses_exact_large_bytes_only(self):
        import json
        from unittest.mock import patch
        # Identical bytes across different immutable revisions share decoding;
        # edits (including same-length edits) are always decoded independently.
        doc_a = b'{"entries":{},"padding":"' + b'a' * (9 * 1024 * 1024) + b'"}'
        doc_b = doc_a.replace(b'aaaa', b'baaa', 1)
        with patch("dossier_v3_canonical._git_bytes",
                   side_effect=[doc_a, bytes(bytearray(doc_a)), doc_b, doc_a]) as reads, \
             patch.object(history.json, "loads", wraps=json.loads) as decode:
            reader = history._receipt_state_reader()
            first = reader("a" * 40)
            self.assertIs(reader("b" * 40), first)
            self.assertNotEqual(reader("c" * 40), first)
            self.assertIs(reader("d" * 40), first)
            self.assertEqual(reads.call_count, 4)
            self.assertEqual(decode.call_count, 2)

    def test_receipt_replay_scale_counts_distinct_history_reads(self):
        # Simulate increasing counts of completed 40-row canonical batches,
        # without touching production. This measures exact algorithmic I/O
        # counts, not runner latency. Full historical state bytes still grow
        # cumulatively and are a separately reported architecture limitation.
        for batches in (1,2,5,10):
            docs={}
            entries={}
            expected={}
            lines=[]
            for n in range(batches):
                commit=f"{n+1:040x}"
                parent=f"{n+1001:040x}"
                docs[parent,history.STATE_PATH]={"entries":dict(entries)}
                rows=[]
                for i in range(40):
                    k=deep_lite.sha256([n,i])
                    e={"item_id":k,"appid":str(n*40+i+1),"fit_points":42}
                    entries[k]=e
                    rows.append(e)
                    expected[k]=commit
                docs[commit,history.STATE_PATH]={"entries":dict(entries)}
                docs[commit,history.REPORT_PATH]={"accepted":rows}
                lines.append("\0".join((commit,"steam-kz-bot@users.noreply.github.com",
                    "data(deep-lite): ingest independent exact-bound one-pass results",parent)))
            head=f"{batches:040x}"
            digest=deep_lite.sha256(docs[head,history.STATE_PATH])
            history._accepted_receipts.cache_clear()
            try:
                with patch.object(history,"_git",return_value="\n".join(reversed(lines)).encode()) as git, \
                     patch.object(history,"_committed_json",side_effect=lambda c,p:docs[c,p]) as read, \
                     patch.object(history,"_receipt_state_reader",return_value=lambda c:read(c,history.STATE_PATH)):
                    result=history._accepted_receipts(head,digest)
                    self.assertEqual(result,expected)
                    self.assertEqual(git.call_count,1)
                    self.assertEqual(read.call_count,1+3*batches)
                    state_rows=sum(len(docs[call.args]["entries"]) for call in read.call_args_list
                                   if call.args[1]==history.STATE_PATH)
                    self.assertEqual(state_rows,40*batches*(batches+1))
                    print("RECEIPT_HISTORY_SCALE",len(entries),"metadata_traversals",git.call_count,
                          "document_reads",read.call_count,"state_rows_replayed",state_rows)
            finally:
                history._accepted_receipts.cache_clear()

    @deep_lite.read_only_git_snapshot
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
        if not deep_lite.contract().get("sale_episode_policy"):
            self.assertGreater(len(provisional),0,"Real current catalogue must retain historical assessments")
        for s in provisional:
            self.assertFalse(s["deep_authoritative_completed"])
            self.assertTrue(progressive.publication_state(s)["deep_lite_publication"]["refresh_pending"])
        print("verified historical AppIDs",len(verified),"current provisional families",len(provisional))


    @deep_lite.read_only_git_snapshot
    @legacy_repin_policy
    def test_frozen_repin_census(self):
        """Actual frozen 09 Dec state and canonical work; no writer or semantic run."""
        import json
        import shutil
        import subprocess
        import sys
        import tempfile
        from pathlib import Path
        import progressive_pass1

        pin = "d9b0806a2ac6a71b508de1af2d71583f2124d244"
        expected = "74b952d3981cf09bd345cf4d8d291bab679c9f58"
        root = deep_lite.ROOT
        def blob(path):
            return subprocess.check_output(
                ["git", "-C", str(root), "hash-object", str(path)], text=True).strip()
        actual = blob(deep_lite.STATE)
        if (actual != expected
                or blob(deep_lite.SOURCE_WORK) != "56b6933d0cb502a808150bc8ab8abe0592a240e3"
                or blob(root / "data/production/visual/current.json") != "46ae510884259c0f22f7f936d6544688fa13cf97"
                or blob(root / "data/production/site/current_status.json") != "67c8f38a1d833ad85a60329b104ec6a07a2b79a4"):
            # Even if main advances while CI is queued, test exactly the issued
            # actual snapshot, with only the source/test overlay in a disposable checkout.
            with tempfile.TemporaryDirectory() as tmp:
                frozen = Path(tmp) / "frozen"
                subprocess.run(["git", "-C", str(root), "worktree", "add",
                                "--detach", str(frozen), pin], check=True)
                try:
                    for rel in ("scripts/deep_lite.py", "scripts/deep_lite_last_accepted.py",
                                "scripts/taste_steam_review_dossier_strict.py", "scripts/dossier_lean_canonical_dual.py", "scripts/bundle_member_analysis.py",
                                "scripts/deep_lite_reserved_batches.py", "scripts/ingest_deep_lite.py",
                                "scripts/progressive_personalization.py",
                                "scripts/build_visual_feed_v2.py", "scripts/build_final_visual_payload.py",
                                "scripts/grounded_negative_visual.py", "scripts/build_site_status.py",
                                "scripts/test_deep_lite_last_accepted.py", "config/deep_lite_contract.json"):
                        shutil.copyfile(root / rel, frozen / rel)
                    subprocess.run([sys.executable, "scripts/test_deep_lite_last_accepted.py",
                                    "LastAccepted.test_frozen_repin_census"],
                                   cwd=frozen, check=True)
                finally:
                    subprocess.run(["git", "-C", str(root), "worktree", "remove",
                                    "--force", str(frozen)], check=True)
            return
        self.assertEqual(subprocess.check_output(
            ["git", "-C", str(root), "hash-object", str(deep_lite.SOURCE_WORK)],
            text=True).strip(), "56b6933d0cb502a808150bc8ab8abe0592a240e3")
        state = deep_lite.state()
        saved = copy.deepcopy(state)
        source = deep_lite.load(deep_lite.SOURCE_WORK)
        prior_work = deep_lite.load(deep_lite.WORK)
        when = deep_lite.utc("2026-12-09T07:10:05.614736+00:00")
        current_profile = source["semantic_bindings"]["profile_semantic_sha256"]
        same = [e for e in state["entries"].values()
                if e["profile_semantic_sha256"] == current_profile]
        today = [e for e in same if e["accepted_at_utc"].startswith("2026-12-09")]
        self.assertEqual((len(state["entries"]), len(same), len(today)), (503, 71, 40))
        generation, bindings, _ = progressive_pass1.current_bindings()
        self.assertEqual(len(bindings), 521)
        self.assertEqual(len(source["items"]), 421)
        old_cfg = copy.deepcopy(deep_lite.contract())
        old_cfg["publication_authority"]["current_assessment"] = "strict_exact_profile_dossier_work_and_receipt_unchanged"
        with patch.object(deep_lite, "contract", return_value=old_cfg):
            self.assertEqual(deep_lite.accepted_current_index(source, state, when,
                                                              current_generation=generation), {})
        # The real two source batches must resolve on the bounded immutable
        # first-parent route. A future old batch may legitimately need fallback,
        # but these frozen fixtures must not decompress the entire work history.
        history._original_manual_work.cache_clear()
        with patch("ingest_deep_lite.committed_manual_work",
                   side_effect=AssertionError("frozen recent batch used full pickaxe search")):
            selected = deep_lite.accepted_current_index(source, state, when,
                                                        current_generation=generation)
        print("FROZEN_REPIN_BOUNDED_MANIFEST_PROOF_OK")
        selected_ids = {e["item_id"] for e, item in selected.values()}
        candidate_ids = {e["item_id"] for e in same if any(
            deep_lite.item_id(i) == e["item_id"] for i in source["items"])}
        self.assertEqual(len(candidate_ids), 67)
        self.assertEqual(selected_ids, candidate_ids,
                         "A real accepted equivalent must have original receipt/work/batch proof")
        self.assertEqual(sum(e["item_id"] in selected_ids for e in today), 38)
        self.assertTrue(all(i.get("current_compatibility", {}).get("contract")
                            == "DEEP-LITE-CURRENT-EQUIVALENCE-V1" for e, i in selected.values()))
        self.assertEqual({e["appid"] for e in same if e["item_id"] not in selected_ids},
                         {"552500", "922050", "527430", "463530"})
        self.assertNotIn("552500", {e["appid"] for e, _ in selected.values()})
        self.assertTrue({"922050", "527430", "463530"}.isdisjoint(
            {b["appid"] for b in bindings.values()}))
        # Price/queue/repin changes do not consume new attempts, and only the
        # shared current definitive selection seeds calibration.
        baseline = [a for a in prior_work["reference_anchors"]
                    if a["source"] == "historical_owner_rating"]
        with patch.object(deep_lite, "_baseline_anchors", return_value=baseline):
            rebuilt = deep_lite.build_work(source, state, when)
            again = deep_lite.build_work(source, state, when)
        self.assertEqual(rebuilt, again)
        self.assertEqual([i["item_id"] for i in rebuilt["items"]],
                         [i["item_id"] for i in prior_work["items"]])
        self.assertEqual(len(rebuilt["items"]), 354)
        anchors = rebuilt["items"][0]["reference_anchors"]
        self.assertEqual({a["anchor_id"].removeprefix("lite:") for a in anchors
                          if a["source"] == "accepted_lite"}, selected_ids)
        # Adverse original proof and material input mutations fail closed.
        entry_, item = next(iter(selected.values()))
        lite_item = deep_lite._lite_item(item)
        context = history.current_reuse_context()
        proof = history.compatible_current_evidence(entry_, lite_item, source, context)
        self.assertIsNotNone(proof)
        self.assertIsNone(history.compatible_current_evidence(entry_, lite_item, source, None))
        for field in ("candidate_context_sha256", "taste_fingerprint", "dossier_content_sha256",
                      "authorization_id", "title", "work_id"):
            self.assertIsNone(history.compatible_current_evidence(
                entry_, {**lite_item, field: "invalid"}, source, context), field)
        for field in ("taste_model_version", "taste_semantics_sha256", "candidate_context_contract_blob_sha"):
            bad = copy.deepcopy(source)
            bad["semantic_bindings"][field] = "changed"
            self.assertIsNone(history.compatible_current_evidence(entry_, lite_item, bad, context), field)
        bad = copy.deepcopy(source)
        bad["profile_pin"] = {}
        self.assertIsNone(history.compatible_current_evidence(entry_, lite_item, bad, context))
        for field, value in (("fit_points", 0), ("fit_status", "insufficient"),
                             ("result_sha256", "0"*64), ("accepted_at_utc", "invalid")):
            self.assertIsNone(history.compatible_current_evidence(
                {**entry_, field: value}, lite_item, source, context), field)
        with patch.object(history, "_original_manual_work", side_effect=ValueError("missing original work")):
            self.assertIsNone(history.compatible_current_evidence(entry_, lite_item, source, context))
        with patch.object(history, "_original_dossier_valid", return_value=False):
            self.assertIsNone(history.compatible_current_evidence(entry_, lite_item, source, context))
        # Published V3 cards are a bounded projection of the frozen actual list,
        # not a new commercial/production run. The old 100 all used provisional
        # scores; only 17 have an equivalent current accepted assessment.
        visual = deep_lite.load(root / "data/production/visual/current.json")
        cards = visual["purchase_v3_view"]["catalog_items"]
        self.assertEqual(len(cards), 100)
        self.assertTrue(all(c["analysis_semantic_source"] == "deep_lite_last_accepted" for c in cards))
        import time
        with patch.object(deep_lite, "accepted_current_index", return_value=selected):
            started = time.perf_counter()
            idx = progressive.build_state_index()
            print("FROZEN_STRICT_PROJECTION_SECONDS", round(time.perf_counter() - started, 3))
            expected_taste = deep_lite.current_fit_semantic_entries()
        # The final renderer and the grounded-negative stage use the strict
        # projection, never the serialized cards. It must yield precisely the
        # same independent current semantic lookup, including every fit score.
        with patch.object(deep_lite, "accepted_current_index",
                          side_effect=AssertionError("duplicate acceptance lookup")):
            actual_taste = progressive.lite_fit_entries_from_state_index(idx)
            self.assertEqual(actual_taste, expected_taste)
            self.assertEqual(len(actual_taste), 67)
            started = time.perf_counter()
            narrow = progressive.build_lite_publication_index(
                _verified_lite_source=(source, selected))
            print("FROZEN_SHARED_STATUS_PROJECTION_SECONDS", round(time.perf_counter() - started, 3))
        self.assertEqual(narrow, {
            k: {"last_accepted_publication": v.get("last_accepted_publication")}
            for k, v in idx.items()})
        # A caller with a different source cannot reuse the old matches.
        with patch.object(deep_lite, "accepted_current_index", return_value=selected) as rebuild:
            changed_source = {**source, "unexpected_test_source_change": True}
            mismatch = progressive.build_lite_publication_index(
                _verified_lite_source=(changed_source, {}))
            rebuild.assert_called_once()
            self.assertEqual(mismatch, narrow)
        print("FROZEN_SHARED_PROJECTIONS_EQUIVALENCE_OK", len(idx), len(actual_taste))
        current_count = sum(1 for v in idx.values() if v["deep_authoritative_completed"])
        self.assertEqual(current_count, 67)
        counts = {"current": 0, "provisional": 0, "unassessed": 0}
        for card in cards:
            family = card["purchase_v3"]["anchor_family_id"]
            projection = progressive.publication_state(idx[family])
            if projection["analysis_semantic_source"] == "deep_lite":
                counts["current"] += 1
                self.assertEqual(projection["deep_lite_fit_points"], card["deep_lite_fit_points"])
                self.assertEqual(projection["deep_lite"]["item_id"], card["deep_lite"]["item_id"])
            elif projection["analysis_semantic_source"] == "deep_lite_last_accepted":
                counts["provisional"] += 1
            else:
                counts["unassessed"] += 1
        self.assertEqual(counts, {"current": 17, "provisional": 83, "unassessed": 0})
        cards_from_snapshot = cards
        # Re-run the actual V3 producer on the entire frozen family scope,
        # without calling visual main(), any collectors or any network service.
        # All commercial facts remain the exact committed observation files.
        import purchase_v3_publication as publication
        import build_final_visual_payload as final
        import build_site_status as site_status
        from collect_purchase_archive_history_v3 import collect
        from unittest.mock import patch as scoped_patch
        contexts = progressive.load_jsonl(progressive.PROGRESSIVE_CONTEXT)
        self.assertEqual(len(contexts), 521)
        families = {r["family_id"]: r for r in deep_lite.load(
            root / "data/production/pre_ai/family_graph.json")["families"]}
        historical = history.accepted_publication_index(state, appids={
            e["appid"] for e, _ in selected.values()})
        before = copy.deepcopy(idx)
        for e, item in selected.values():
            old = before[item["family_id"]]
            prior = historical.get(e["appid"])
            self.assertIsNotNone(prior)
            old.update(analysis_state="not_analyzed", effective_analysis_source="none",
                       analysis_semantic_source="deep_lite_pending",
                       deep_authoritative_completed=False, last_accepted_publication=prior)
        def scoring_projection(index):
            cards = []
            for row in contexts:
                family = row["family_id"]
                p = progressive.publication_state(index[family])
                if p["analysis_state"] == "analyzed_not_fit":
                    continue
                scenario = progressive.selected_scenario(row, p.get("fit"))
                if p["analysis_state"] == "analyzed_fit" and scenario.get("disposition") != "INCLUDE":
                    continue
                purchase = row.get("purchase") or {}
                end = publication.model.timestamp(purchase.get("sale_end_utc"))
                if end and end <= when:
                    continue
                card = {
                    "id": family, "family_type": row.get("family_type"),
                    "title": purchase.get("title"),
                    "base_appids": (row.get("semantic_condition") or {}).get("base_appids")
                                   or (families.get(family) or {}).get("base_appids") or [],
                    "wishlist": bool((row.get("context_only") or {}).get("wishlist")),
                    "fit": p.get("fit"), "sale_end_utc": purchase.get("sale_end_utc"),
                    "current_price_rub": purchase.get("current_price_rub_display"),
                    "practical": {},
                }
                progressive.apply_state_fields(card, p)
                cards.append(card)
            return progressive.prepare_personal_projection(cards, when)
        payload = deep_lite.load(root / "data/production/pre_ai/chatgpt_payload.json")
        old_cards, new_cards = scoring_projection(before), scoring_projection(idx)
        self.assertEqual([x["id"] for x in old_cards], [x["id"] for x in new_cards])
        self.assertEqual({x["id"]: x.get("personal_score") for x in old_cards},
                         {x["id"]: x.get("personal_score") for x in new_cards})
        observations = publication.model.load(publication.SIDE)
        self.assertTrue(publication.usable(observations, payload["source_mailing_updated_at_utc"], when))
        archive = collect(publication.model.timestamp(observations["observed_at_utc"]))
        def replay(cards):
            result = {}
            with scoped_patch("collect_purchase_archive_history_v3.collect", return_value=archive):
                publication.attach_view(result, cards, payload, when)
            self.assertEqual(result["purchase_v3_status"]["status"], "available", result)
            final.annotate_v3_provisional(result, cards)
            final.project_v3_catalog(result, cards, visual, when)
            result["purchase_ranking_authority"] = publication.RANKING_AUTHORITY
            result["purchase_v3_view"].update(canonical_v2_retained=False,
                ranking_authority=publication.RANKING_AUTHORITY)
            publication.seal_verified_view(result, when)
            rendered = publication.verified_diagnostic_cards(result)
            self.assertEqual(len(rendered), 100)
            return rendered
        old_top, new_top = replay(old_cards), replay(new_cards)
        def ranks(cards):
            return [(c["id"], c["purchase_v3"]["offer_id"], c["purchase_v3"]["score"]) for c in cards]
        self.assertEqual(ranks(old_top), ranks(new_top))
        full_top_counts = {"current": 0, "provisional": 0, "unassessed": 0}
        for c in new_top:
            source_name = c.get("analysis_semantic_source")
            kind = {"deep_lite": "current", "deep_lite_last_accepted": "provisional"}.get(source_name, "unassessed")
            full_top_counts[kind] += 1
        self.assertTrue(full_top_counts["current"] > 0)
        self.assertEqual(full_top_counts["unassessed"], 0)
        self.assertTrue(all(c["analysis_semantic_source"] == "deep_lite_last_accepted" for c in old_top))
        with scoped_patch.object(deep_lite, "accepted_current_index", return_value=selected), \
             scoped_patch.object(progressive, "build_lite_publication_index", return_value=idx):
            metrics = site_status.build_deep_lite_metrics(source)
        self.assertEqual((metrics["deep_lite_accepted_count"], metrics["deep_lite_fit_count"],
                          metrics["deep_lite_not_fit_count"], metrics["deep_lite_insufficient_count"],
                          metrics["deep_lite_ready_count"]), (67, 67, 0, 0, 354))
        status = deep_lite.load(root / "data/production/site/current_status.json")["processing_status"]
        self.assertEqual(status["dossier_accepted_count"], 0)
        self.assertEqual(status["dossier_v3_queue_progress"]["fresh"], 421)
        print("FULL_FROZEN_V3_REPLAY", json.dumps({
            "full_scoring_scope": len(new_cards), "before_top100": {"current": 0, "provisional": 100},
            "after_top100": full_top_counts, "same_order_and_scores": True,
            "matches_original_published_top100": ranks(old_top) == ranks(cards_from_snapshot),
            "site_metrics": metrics,
        }, sort_keys=True))
        self.assertEqual(state, saved)
        print("FROZEN_REPIN_CENSUS", json.dumps({
            "scope": len(bindings), "ready_dossiers": len(source["items"]),
            "old_current": 0, "new_current": len(selected), "today_current": 38,
            "pending": len(rebuilt["items"]), "fixed_published_top100": counts,
            "excluded_context": 1, "outside_scope": 3,
        }, sort_keys=True))


class SaleEpisode(unittest.TestCase):
    @staticmethod
    def observation(day, *, appid="123", status="active", end="2026-12-20T18:00:00+00:00",
                    price=100, discount=90, offer=10):
        stamp = f"2026-12-{day:02d}T00:00:00+00:00"
        key = "App_" + appid
        row = dict(key=key, appid=appid, final_kzt=price, discount_percent=discount,
                   discount_end_utc=end, purchase_packageid=offer)
        active = {key: row} if status == "active" else {}
        inactive = {}
        if status == "no_sale":
            inactive[key] = dict(key=key, appid=appid, reason="observed_option_is_not_an_active_paid_discount",
                                 observed_discount_percent=0, observed_final_kzt=price)
        elif status == "outside_budget":
            inactive[key] = dict(key=key, appid=appid,
                reason="observed_option_outside_paid_50_percent_4500_kzt_scope",
                observed_discount_percent=discount, observed_final_kzt=price)
        n = len(active) + len(inactive)
        return dict(schema_version=3, purpose="pre_ai_current_store_snapshot", status="complete",
                    classification_complete=True, observed_at_utc=stamp, entry_count=len(active),
                    source_item_count=n, classified_source_candidate_count=n,
                    discovery_source_updated_at_utc=stamp, entries=active, inactive_entries=inactive,
                    discovery_freshness=dict(status="fresh", fresh=True,
                        candidate_universe_rebuilt_for_current_cycle=True,
                        price_refresh_can_substitute_for_discovery_refresh=False,
                        commercial_observed_at_utc=stamp, discovery_generated_at_utc=stamp))

    def ctx(self, *docs, bindings=None):
        from datetime import timedelta
        stamp = deep_lite.utc(docs[-1]["observed_at_utc"])
        return docs[-1], tuple((deep_lite.utc(d["observed_at_utc"]), d) for d in docs[:-1]), stamp + timedelta(hours=1), bindings or {}

    def test_sale_observation_boundaries(self):
        a = self.observation(1)
        b = self.observation(2, price=180, discount=80, offer=20, end="2026-12-22T18:00:00+00:00")
        c = self.observation(3, status="outside_budget", price=5000, discount=40)
        accepted = "2026-12-01T01:00:00+00:00"
        self.assertEqual(history.classify_sale_episode("123", accepted, self.ctx(a,b,c))["relation"], "same")
        self.assertEqual(history.classify_sale_episode("456", accepted, self.ctx(a,b,c))["relation"], "unknown")
        missing = self.observation(2,status="missing")
        self.assertEqual(history.classify_sale_episode("123", accepted,self.ctx(a,missing,self.observation(3)))["relation"],"same")
        self.assertEqual(history.classify_sale_episode("123", accepted,self.ctx(a,self.observation(4)))["relation"],"same")
        self.assertEqual(history.classify_sale_episode("123", accepted,self.ctx(a,self.observation(2,status="no_sale"),self.observation(3)))["relation"],"same")
        expired = self.observation(1,end="2026-12-01T12:00:00+00:00")
        # The known selected App end is the operational boundary.
        self.assertEqual(history.classify_sale_episode("123",accepted,self.ctx(expired,b))["relation"],"new")
        self.assertEqual(history._classify_sale_episode_legacy("123",accepted,self.ctx(expired,b))["relation"],"unknown")
        # Same calendar day, exact expiry equality is already a new episode.
        boundary=self.observation(1,end="2026-12-02T00:00:00+00:00")
        self.assertEqual(history.classify_sale_episode("123",accepted,self.ctx(boundary,b))["relation"],"new")
        extension=self.observation(2,end="2026-12-24T18:00:00+00:00")
        short=self.observation(1,end="2026-12-02T12:00:00+00:00")
        self.assertEqual(history.classify_sale_episode("123",accepted,self.ctx(short,extension,self.observation(4)))["relation"],"same")
        self.assertEqual(history.classify_sale_episode("123",accepted,self.ctx(expired,self.observation(3,end=None)))["relation"],"unknown")
        self.assertEqual(history.classify_sale_episode("123",accepted,self.ctx(self.observation(1,end=None),b))["relation"],"unknown")
        stale = list(self.ctx(a,b))
        from datetime import timedelta
        stale[2] += timedelta(days=2)
        self.assertEqual(history.classify_sale_episode("123",accepted,stale)["relation"],"unknown")
        incomplete = copy.deepcopy(b)
        incomplete["classification_complete"] = False
        self.assertEqual(history.classify_sale_episode("123",accepted,self.ctx(a,incomplete))["relation"],"unknown")

    @staticmethod
    def source(tag, appids=("123",)):
        import progressive_pass1 as p1
        import progressive_pass2 as p2
        identity = dict(repository=p1.CANONICAL_PROFILE_REPOSITORY, path=p1.CANONICAL_PROFILE_PATH,
                        resolved_commit_sha=tag*40, blob_sha=tag*40, content_sha256=tag*64, bytes=100)
        pin = p1.profile_pin_from_projection({"current_profile":identity})
        sem = p1.profile_semantic_identity(pin)["profile_semantic_sha256"]
        binds = dict(profile_blob_sha=tag*40, profile_content_sha256=tag*64,
                     profile_semantic_sha256=sem, taste_model_version="taste-v3",
                     taste_semantics_sha256="e"*64, candidate_context_contract_blob_sha="f"*40)
        generation = deep_lite.sha256(binds)
        items = []
        for app in appids:
            material = dict(semantic_generation_id=generation, profile_semantic_sha256=sem,
                family_id="game:"+app,taste_subject_key="App_"+app,appid=app,
                taste_fingerprint="3"*64,candidate_context_sha256="4"*64)
            row = {**material, "profile_pin_sha256":pin["pin_sha256"],
                   "work_id":deep_lite.sha256(material),"work_mode":"normal_first_pass",
                   "semantic_input":{"title":"Example "+app,"semantic_condition":{"base_appids":[app]}},
                   "dossier_path":"data/cache/dossier_v3/App_"+app+"--"+"5"*64+".json",
                   "dossier_content_sha256":"6"*64,
                   "dossier_compatibility_binding":{"contract":"verified","receipt_content_sha256":"7"*64},
                   "score_evidence_contract":copy.deepcopy(p2.SCORE_EVIDENCE_CONTRACT)}
            row["authorization_id"] = p2.authorization_id(
                row,row["dossier_content_sha256"],row["dossier_compatibility_binding"],
                score_evidence_contract_value=row["score_evidence_contract"])
            items.append(row)
        return dict(contract="PROGRESSIVE-PASS2-WORK-V1",pass2_active=True,implemented=True,
                    profile_pin=pin,semantic_bindings=binds,semantic_generation_id=generation,items=items)

    @staticmethod
    def anchors():
        return [{"anchor_id":"rating:one","title":"One","source":"historical_owner_rating","fit_points":44},
                {"anchor_id":"rating:two","title":"Two","source":"historical_owner_rating","fit_points":32}]

    def manual(self, src, tag):
        manifest=tag*64
        return dict(contract=deep_lite.WORK_CONTRACT,manual_manifest_id=manifest,
                    source_work_sha256=deep_lite.sha256(src),
                    profile_pin=src["profile_pin"],semantic_bindings=src["semantic_bindings"],
                    items=[deep_lite._lite_item(i,self.anchors()) for i in src["items"]])

    def result(self, work):
        batch={"contract":"DEEP-LITE-MANUAL-BATCH-V1","manifest_id":work["manual_manifest_id"],
               "ranked_games":[{"appid":"123","positives":["Positive"],"negatives":["Negative"],
                 "nuances":["Nuance"],"placement_reason":"Comparison","fit_status":"fit",
                 "higher_anchor_id":"rating:one","lower_anchor_id":"rating:two"}]}
        path="data/ai_inbox/deep_lite/results/batch_"+work["manual_manifest_id"]+".json"
        return path,batch

    def test_sale_projection_scaling_and_rejection_only_gate(self):
        # The old policy deliberately pruned unknown-sale evidence. The new
        # policy instead verifies it for reuse; preserve this historical test.
        cfg = deep_lite.contract()
        cfg.pop("refresh_policy", None)
        cfg.pop("queue_policy", None)
        guard = patch.object(deep_lite, "contract", return_value=cfg)
        guard.start()
        self.addCleanup(guard.stop)
        # The whole-Store classification is linear in catalogue size. The
        # producer validates it once per immutable input, not once per AppID.
        # Compare actual temporal outcomes at 1x/2x/5x/10x catalogue sizes.
        from datetime import timedelta
        for size in (50,100,250,500):
            docs=[]
            for day in (1,2,3):
                doc=self.observation(day)
                rows={}
                for n in range(size):
                    appid=str(10000+n)
                    sample=self.observation(day,appid=appid)
                    rows.update(sample["entries"])
                doc["entries"]=rows
                doc["entry_count"]=doc["source_item_count"]=doc["classified_source_candidate_count"]=size
                docs.append(doc)
            raw=self.ctx(*docs)
            source=docs[-1]["discovery_source_updated_at_utc"]
            def load(path):
                name=str(path)
                if name.endswith(history.STORE_SNAPSHOT_PATH):
                    return docs[-1]
                if name.endswith("manifest.json"):
                    return {"updated_at_utc":source}
                return {"source_updated_at_utc":source}
            with patch.object(deep_lite,"load",side_effect=load), \
                 patch.object(history,"_git",return_value=b"a"*40), \
                 patch.object(history,"_sale_archive",return_value=raw[1]), \
                 patch.object(history,"_previous_episode_bindings",return_value={}), \
                 patch.object(history,"_sale_snapshot",wraps=history._sale_snapshot) as validate:
                checked=history.sale_episode_context(raw[2],deep_lite.utc(docs[0]["observed_at_utc"]))
                self.assertIsNotNone(checked)
                issued="2026-12-01T01:00:00+00:00"
                actual=[history.classify_sale_episode(str(10000+n),issued,checked)
                        for n in range(size)]
                self.assertEqual(validate.call_count,1)
                expected=[history.classify_sale_episode(str(10000+n),issued,raw)
                          for n in range(size)]
                self.assertEqual(validate.call_count,size+1)
                self.assertEqual(actual,expected)
                self.assertTrue(all(x["relation"]=="same" for x in actual))
                print("SALE_SNAPSHOT_SCALE",size,"whole_snapshot_validations",size,1,
                      "identical_temporal_outcomes",len(actual))
        # Unproved sale continuity cannot produce current authority in a
        # read-only consumer. The work producer still checks original proof
        # because it must distinguish a proved hold from untrusted history.
        a,b=self.source("a"),self.source("b")
        old=self.manual(a,"1")
        path,batch=self.result(old)
        prior,_=deep_lite.ingest_manual_batch(old,path,batch,starting_state=state(),
            accepted_at="2026-12-01T01:00:00+00:00")
        with patch.object(history,"sale_episode_context",return_value=None), \
             patch.object(history,"current_reuse_context",side_effect=AssertionError("impossible authority")), \
             patch.object(deep_lite,"exact_dossier",side_effect=AssertionError("impossible authority")):
            self.assertEqual(deep_lite._accepted_matches(b,b["items"],prior,None,deep_lite.contract()),{})
        with patch.object(history,"sale_episode_context",return_value=None), \
             patch.object(history,"current_reuse_context",return_value=object()), \
             patch.object(deep_lite,"exact_dossier",return_value={}), \
             patch.object(history,"compatible_current_evidence",return_value={"verified":True}) as proof:
            holds={}
            self.assertEqual(deep_lite._accepted_matches(b,b["items"],prior,None,deep_lite.contract(),holds=holds),{})
            proof.assert_called_once()
            self.assertEqual(len(holds),1)

    def test_inflight_batch_common_proof_reused(self):
        origin, commit = "a"*40, "b"*40
        manifest = "c"*64
        path = "data/ai_inbox/deep_lite/results/batch_"+manifest+".json"
        work_path = "data/production/pre_ai/deep_lite_work.json"
        doc = {"manual_manifest_id": manifest}
        def git(*args):
            if args[0] == "log":
                return b"d"*40
            if args[0] == "show":
                return b"2026-12-01T01:00:00+00:00"
            if args[0] == "merge-base":
                return b""
            raise AssertionError(args)
        history._inflight_origin_proof.cache_clear()
        history._acceptance_source_digest.cache_clear()
        try:
            with patch.object(history, "_git", side_effect=git) as calls, \
                 patch.object(history, "_committed_json", return_value=doc) as reads, \
                 patch.object(history, "_historical_manual_candidate", return_value=doc) as proof, \
                 patch.object(history, "_acceptance_source", return_value=doc), \
                 patch.object(deep_lite, "sha256", wraps=deep_lite.sha256) as digest:
                for _ in range(40):
                    verified, issued = history._inflight_origin_proof(
                        commit, origin, path, manifest, work_path)
                    self.assertEqual(verified, doc)
                    self.assertEqual(issued, deep_lite.utc("2026-12-01T01:00:00+00:00"))
                    self.assertEqual(history._acceptance_source_digest(commit), deep_lite.sha256(doc))
                self.assertEqual(calls.call_count, 4)
                self.assertEqual(reads.call_count, 1)
                self.assertEqual(proof.call_count, 1)
                self.assertEqual(digest.call_count, 41)
                history._inflight_origin_proof(commit, "e"*40, path, manifest, work_path)
                self.assertEqual(proof.call_count, 2)
        finally:
            history._inflight_origin_proof.cache_clear()
            history._acceptance_source_digest.cache_clear()

    def test_original_profile_binding_and_inflight(self):
        a,b = self.source("a"),self.source("b")
        old,new = self.manual(a,"1"),self.manual(b,"2")
        path,batch = self.result(old)
        self.assertTrue(history.profile_only_input(old["items"][0],new["items"][0],old,new,b["items"][0]))
        for field in ("taste_fingerprint","candidate_context_sha256","dossier_content_sha256","title","family_id","authorization_id"):
            changed=copy.deepcopy(new["items"][0]);changed[field]="invalid"
            self.assertFalse(history.profile_only_input(old["items"][0],changed,old,new,b["items"][0]),field)
        ctx=self.ctx(self.observation(1),self.observation(2))
        issued=deep_lite.utc("2026-12-01T01:00:00+00:00")
        origin={"commit":"c"*40,"issued_at":issued,"context":ctx,
                "source_items":{b["items"][0]["work_id"]:b["items"][0]}}
        baseline,_=deep_lite.ingest_manual_batch(old,path,batch,starting_state=state(),accepted_at=issued.isoformat())
        current,report=deep_lite.ingest_manual_batch(old,path,batch,starting_state=state(),
            current_work=new,sale_origin=origin,accepted_at=ctx[2].isoformat())
        self.assertEqual(len(report["accepted"]),1,report)
        original=next(iter(baseline["entries"].values()))
        accepted=next(iter(current["entries"].values()))
        self.assertEqual(accepted["item_id"],original["item_id"])
        self.assertEqual(accepted["fit_points"],original["fit_points"])
        self.assertEqual(accepted["profile_pin_sha256"],original["profile_pin_sha256"])
        self.assertEqual(accepted["result_sha256"],original["result_sha256"])
        self.assertEqual(accepted["sale_inflight_acceptance"]["accepted_against_item_id"],new["items"][0]["item_id"])
        for bad in (None,{**origin,"context":self.ctx(self.observation(1,end="2026-12-01T12:00:00+00:00"),self.observation(3))},
                    {**origin,"context":None}):
            rejected,r=deep_lite.ingest_manual_batch(old,path,batch,starting_state=state(),current_work=new,sale_origin=bad)
            self.assertEqual(rejected["entries"],{})
            self.assertEqual(len(r["rejected"]),1)

    def test_private_inflight_bundle_relevance_preserves_original_comparison(self):
        from bundle_member_analysis import continuous_bundle_relevance
        import bundle_member_analysis as members
        a, b = self.source("a"), self.source("b")
        old, new = self.manual(a, "1"), self.manual(b, "2")
        old["reserved_batch"] = {"contract": "DEEP-LITE-RESERVED-BATCH-V1"}
        old["bundle_analysis_scope"] = {"private_appids": ["123"]}
        path, batch = self.result(old)
        issued = deep_lite.utc("2026-12-01T01:00:00+00:00")
        accepted_at = deep_lite.utc("2026-12-02T01:00:00+00:00")
        def member(day):
            clock = "2026-12-%02dT00:00:00+00:00" % day
            return {"123": {"title": "Example 123", "offer_ids": ["Bundle_10"],
                "offer_observations": {"Bundle_10": {"observed_at_utc": clock,
                    "end_utc": "2026-12-05T00:00:00+00:00"}}}}
        b["analysis_bundle_members"] = member(2)
        new["source_work_sha256"] = deep_lite.sha256(b)
        archive = [(deep_lite.utc("2026-12-01T00:00:00+00:00"), member(1))]
        def proof(appid, start, source, at):
            return continuous_bundle_relevance(appid, start, source["analysis_bundle_members"], archive, at)
        origin = {"commit": "c"*40, "issued_at": issued, "context": None, "source": b,
                  "source_items": {b["items"][0]["work_id"]: b["items"][0]}}
        baseline, _ = deep_lite.ingest_manual_batch(old, path, batch, starting_state=state(),
                                                    accepted_at=accepted_at.isoformat())
        with patch.object(members, "current_relevance_proof", side_effect=proof):
            saved, report = deep_lite.ingest_manual_batch(old, path, batch, starting_state=state(),
                current_work=new, sale_origin=origin, accepted_at=accepted_at.isoformat())
            self.assertEqual(len(report["accepted"]), 1, report)
            entry = next(iter(saved["entries"].values()))
            base = next(iter(baseline["entries"].values()))
            self.assertEqual(entry["fit_points"], base["fit_points"])
            self.assertEqual(entry["result_sha256"], base["result_sha256"])
            self.assertEqual(entry["profile_pin_sha256"], base["profile_pin_sha256"])
            self.assertNotIn("sale_inflight_acceptance", entry)
            self.assertEqual(entry["bundle_inflight_acceptance"]["accepted_against_item_id"], new["items"][0]["item_id"])
            # No current proof after expiry; original result must not be relabelled.
            rejected, report = deep_lite.ingest_manual_batch(old, path, batch, starting_state=state(),
                current_work=new, sale_origin=origin, accepted_at="2026-12-05T00:00:00+00:00")
            self.assertFalse(rejected["entries"])
            self.assertEqual(len(report["rejected"]), 1)

    def test_shared_queue_protection_unknown_new_sale_and_reuse(self):
        cfg = deep_lite.contract()
        cfg.pop("refresh_policy", None)
        cfg.pop("queue_policy", None)
        guard = patch.object(deep_lite, "contract", return_value=cfg)
        guard.start()
        self.addCleanup(guard.stop)
        a,b,c = self.source("a"),self.source("b",("123","456")),self.source("c",("123","456"))
        old=self.manual(a,"1")
        path,batch=self.result(old)
        accepted_at="2026-12-01T01:00:00+00:00"
        prior,_=deep_lite.ingest_manual_batch(old,path,batch,starting_state=state(),accepted_at=accepted_at)
        saved=copy.deepcopy(prior)
        orig=next(iter(prior["entries"].values()))
        active=self.ctx(self.observation(1),self.observation(2,price=123,offer=20))
        initial=self.observation(1,end="2026-12-01T12:00:00+00:00")
        new_sale=self.ctx(initial,self.observation(2,status="missing"),self.observation(3))
        unknown=self.ctx(initial,self.observation(2,status="missing"),self.observation(3,end=None))
        def proof(e,item,source,context,*,sale_source=None):
            if sale_source and history.profile_only_input(old["items"][0],item,old,source,sale_source):
                return {"contract":"DEEP-LITE-SALE-EPISODE-V1","accepted_item_id":e["item_id"]}
            return None
        with patch.object(deep_lite,"_current_v3_backfill",return_value=[]), \
             patch.object(deep_lite,"_baseline_anchors",return_value=self.anchors()), \
             patch.object(deep_lite,"exact_dossier",return_value={}), \
             patch.object(history,"current_reuse_context",return_value=object()), \
             patch.object(history,"compatible_current_evidence",side_effect=proof), \
             patch.object(history,"sale_episode_context",return_value=active):
            for source in (b,c):
                work=deep_lite.build_work(source,prior,active[2])
                self.assertEqual([x["appid"] for x in work["items"]],["456"])
                self.assertEqual(work["sale_episode_bindings"][orig["item_id"]]["accepted_item_id"],orig["item_id"])
                matches=deep_lite._accepted_matches(source,source["items"],prior,active[2],deep_lite.contract())
                e,item=next(iter(matches.values()))
                self.assertEqual(e,orig)
                self.assertEqual(item["current_compatibility"]["assessment_profile_status"],"current_for_sale")
                self.assertIn("lite:"+orig["item_id"],[x["anchor_id"] for x in work["items"][0]["reference_anchors"]])
            with patch.object(history,"sale_episode_context",return_value=unknown):
                work=deep_lite.build_work(b,prior,unknown[2])
                self.assertEqual([x["appid"] for x in work["items"]],["456"])
                self.assertEqual(work["blocked"][0]["reason"],"sale_episode_unknown")
                self.assertFalse(deep_lite._accepted_matches(b,b["items"],prior,unknown[2],deep_lite.contract()))
            with patch.object(history,"sale_episode_context",return_value=new_sale):
                work=deep_lite.build_work(b,prior,new_sale[2])
                self.assertEqual(set(x["appid"] for x in work["items"]),{"123","456"})
                # Byte-identical profile A reuses accepted A in the next sale,
                # and the producer records the new episode anchor.
                rebound=deep_lite.build_work(a,prior,new_sale[2])
                self.assertEqual(rebound["items"],[])
                pins=rebound["sale_episode_bindings"]
                self.assertEqual(pins[orig["item_id"]]["protected_since_observed_at_utc"],self.observation(3)["observed_at_utc"])
            third=self.ctx(initial,self.observation(2,status="missing"),
                           self.observation(3),self.observation(4),bindings=pins)
            with patch.object(history,"sale_episode_context",return_value=third):
                self.assertEqual([x["appid"] for x in deep_lite.build_work(b,prior,third[2])["items"]],["456"])
        self.assertEqual(prior,saved)



    def test_immutable_sale_observation_projection_is_lossless_for_classifiers(self):
        raw = self.observation(1)
        stamp = history._sale_snapshot(raw)
        commits = ("a"*40, "b"*40)
        history._archive_sale_observation.cache_clear()
        try:
            with patch.object(history, "_committed_json", return_value=raw) as read:
                for commit in (*commits, *commits):
                    when, doc = history._archive_sale_observation(commit)
                    self.assertEqual(when, stamp)
                    appids = {key[4:] for section in ("entries", "inactive_entries")
                              for key in raw[section]} | {"999999999"}
                    for appid in appids:
                        self.assertEqual(history._sale_fact(doc, appid, observed=when),
                                         history._sale_fact(raw, appid, observed=stamp))
                self.assertEqual(read.call_count, 2)
                with self.assertRaisesRegex(ValueError, "immutable"):
                    history._archive_sale_observation("HEAD")
        finally:
            history._archive_sale_observation.cache_clear()

    @deep_lite.read_only_git_snapshot
    def test_sale_archive_date_only_has_explicit_utc_boundary(self):
        history._sale_archive.cache_clear()
        try:
            with patch.object(history, "_git", return_value=b"") as git:
                self.assertEqual(history._sale_archive("a"*40, "2026-12-08"), ())
                git.assert_called_once_with("log", "--first-parent", "--format=%H",
                    "--since=2026-12-08T00:00:00+00:00", "a"*40, "--",
                    history.STORE_SNAPSHOT_PATH)
        finally:
            history._sale_archive.cache_clear()

    @deep_lite.read_only_git_snapshot
    def test_frozen_turlock_inflight_receipt_replay(self):
        """Actual immutable receipt and collision; replay must not use wall clock."""
        import os
        import shutil
        import subprocess
        import sys
        import tempfile
        from pathlib import Path

        pin = "4ce2488a53c7d63f89e80d7ed91dd68d485bc120"
        commit = "0b69c4e551f2ca7690767c5db883e76b32e184d7"
        key = "18cf457f720722c16a72f702990646522812f4f1c5bdce4f3bee14c9034bda0b"
        root = deep_lite.ROOT
        if history._git("rev-parse", "HEAD").decode().strip() != pin:
            with tempfile.TemporaryDirectory() as tmp:
                frozen = Path(tmp) / "frozen"
                subprocess.run(["git", "-C", str(root), "worktree", "add",
                                "--detach", str(frozen), pin], check=True)
                try:
                    # The receipt reader calls helpers introduced in deep_lite;
                    # keep the frozen policy and original receipt bytes intact.
                    for rel in ("scripts/deep_lite.py", "scripts/deep_lite_last_accepted.py",
                                "scripts/taste_steam_review_dossier_strict.py", "scripts/dossier_lean_canonical_dual.py",
                                "scripts/test_deep_lite_last_accepted.py",
                                "scripts/bundle_member_analysis.py"):
                        shutil.copyfile(root / rel, frozen / rel)
                    subprocess.run([sys.executable, "scripts/test_deep_lite_last_accepted.py",
                                    "SaleEpisode.test_frozen_turlock_inflight_receipt_replay"],
                                   cwd=frozen, check=True)
                finally:
                    subprocess.run(["git", "-C", str(root), "worktree", "remove",
                                    "--force", str(frozen)], check=True)
            return
        saved = deep_lite.state()
        saved_copy = copy.deepcopy(saved)
        source = deep_lite.load(deep_lite.SOURCE_WORK)
        current = next(i for i in source["items"] if i["appid"] == "2142160")
        prior = history.latest_definitive(saved)["2142160"]
        self.assertEqual(prior["item_id"], key)
        self.assertEqual(prior["fit_status"], "not_fit")
        self.assertEqual(saved["entries"][deep_lite.item_id(current)]["fit_status"], "insufficient")
        self.assertEqual(history._committed_json(commit, history.STATE_PATH)["entries"][key], prior)
        self.assertNotIn(key, history._committed_json(commit+"^", history.STATE_PATH)["entries"])
        self.assertIn({"appid": "2142160", "item_id": key, "fit_points": None},
                      history._committed_json(commit, history.REPORT_PATH)["accepted"])
        self.assertEqual(history._git("show", "-s", "--format=%ae", commit).decode().strip(),
                         "steam-kz-bot@users.noreply.github.com")
        original_work, batch = history._original_manual_work(commit, prior["source_path"])
        original = next(i for i in original_work["items"] if i["item_id"] == key)
        proof = prior["sale_inflight_acceptance"]
        self.assertEqual(proof["sale_episode_id"],
                         "f1cf4847ec38854f794189f1c2e7089cac47ddd0de75aae9578a103480eaf325")
        when = deep_lite.utc("2026-12-12T16:36:16+00:00")
        receipt_context = (pin, saved["entries"], {key: commit})
        # The same frozen incident has five genuinely expired holds. Prove
        # their actual current commercial evidence independently, not merely
        # their presence in the serialized blocked list.
        from bundle_member_analysis import current_relevance_proof
        expired = {"1261040", "2890830", "232890", "40960", "40970"}
        frozen_holds = {row["appid"]: row for row in deep_lite.load(deep_lite.WORK)["blocked"]}
        self.assertEqual(set(frozen_holds), expired | {"2142160"})
        latest = history.latest_definitive(saved)
        sale_context = history.sale_episode_context(when, min(
            deep_lite.utc(latest[appid]["accepted_at_utc"]) for appid in expired))
        self.assertIsNotNone(sale_context)
        for appid in sorted(expired):
            self.assertEqual(frozen_holds[appid]["reason"], "sale_episode_unknown")
            episode = history.classify_sale_episode(
                appid, history.prior_episode_anchor(latest[appid], sale_context), sale_context)
            self.assertEqual(episode["relation"], "unknown")
            self.assertEqual(episode["reason"], "current_exact_app_sale_unproved")
            self.assertIsNone(current_relevance_proof(
                appid, latest[appid]["accepted_at_utc"], source, when, head=pin))
        try:
            for stamp in ("2026-12-11T04:05:20+00:00", "2026-12-12T16:34:12+00:00"):
                with self.subTest(clock=stamp), patch.dict(os.environ, {
                        "GIT_TEST_DATE_NOW": str(int(deep_lite.utc(stamp).timestamp())), "TZ": "UTC"}):
                    history._sale_archive.cache_clear()
                    history._historical_sale_context.cache_clear()
                    self.assertTrue(history._verify_inflight_acceptance(
                        commit, prior, original_work, original, current))
                    evidence = history.compatible_current_evidence(
                        prior, deep_lite._lite_item(current), source, receipt_context,
                        sale_source=current)
                    self.assertIsNotNone(evidence)
                    self.assertEqual(evidence["accepted_item_id"], key)
                    with patch.object(history, "current_reuse_context", return_value=receipt_context):
                        holds = {}
                        matches = deep_lite._accepted_matches(
                            source, [current], saved, when, deep_lite.contract(), holds=holds)
                    self.assertEqual(holds, {})
                    self.assertEqual(matches[current["work_id"]][0], prior)
                    self.assertEqual(matches[current["work_id"]][1]["current_compatibility"]
                                     ["assessment_profile_status"], "current_for_sale")
            self.assertEqual(saved, saved_copy)
        finally:
            history._sale_archive.cache_clear()
            history._historical_sale_context.cache_clear()

    def test_owner_approved_28_sale_end_boundaries(self):
        pin = "f920aa48668aa39934ebb652da90e76e48e93a0b"
        snapshot = history._committed_json(pin, history.STORE_SNAPSHOT_PATH)
        saved = history._committed_json(pin, str(deep_lite.STATE.relative_to(deep_lite.ROOT)))
        latest = history.latest_definitive(saved)
        clock = deep_lite.utc("2026-12-11T09:48:38+00:00")
        archive = history._sale_archive(pin, "2026-11-30")
        context = (snapshot, archive, clock, {})
        same = "1659040 1286990 2591280 2890830 232890 1654660 1772830 2243110 2597810 252410 1822060 263620 2533600 1755030 1939560 2202470 3110010 2276930 1018800 1084600".split()
        new = "1730700 431240 788100 814370 1137350 1402110".split()
        unknown = "3107800 2532550".split()
        for relation, appids in (("same", same), ("new", new), ("unknown", unknown)):
            for appid in appids:
                with self.subTest(appid=appid):
                    actual = history.classify_sale_episode(appid, latest[appid]["accepted_at_utc"], context)
                    self.assertEqual(actual["relation"], relation, actual)


    @deep_lite.read_only_git_snapshot
    @patch.object(history, "classify_sale_episode", history._classify_sale_episode_legacy)
    def test_frozen_current_sale_episode_census(self):
        # This is the exact pre-refresh-policy historical regression.
        cfg = deep_lite.contract()
        cfg.pop("refresh_policy", None)
        cfg.pop("queue_policy", None)
        guard = patch.object(deep_lite, "contract", return_value=cfg)
        guard.start()
        self.addCleanup(guard.stop)
        import json
        import shutil
        import subprocess
        import sys
        import tempfile
        from datetime import timedelta
        from pathlib import Path
        import progressive_pass1
        import build_site_status

        pin = "ca732126d29a8f2fe85d65628cc8058c3081ca4b"
        root = deep_lite.ROOT
        expected = "2d116c891b228efe18c5fec2c15ffa9ba695c3c2"
        actual = subprocess.check_output(
            ["git", "-C", str(root), "hash-object", str(deep_lite.STATE)], text=True).strip()
        head = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
        if actual != expected or head != pin:
            with tempfile.TemporaryDirectory() as tmp:
                frozen = Path(tmp) / "frozen"
                subprocess.run(["git","-C",str(root),"worktree","add","--detach",str(frozen),pin],check=True)
                try:
                    for rel in ("scripts/deep_lite.py", "scripts/deep_lite_last_accepted.py",
                                "scripts/taste_steam_review_dossier_strict.py", "scripts/dossier_lean_canonical_dual.py","scripts/bundle_member_analysis.py",
                                "scripts/deep_lite_reserved_batches.py",
                                "scripts/ingest_deep_lite.py","scripts/build_site_status.py",
                                "scripts/test_deep_lite_last_accepted.py","config/deep_lite_contract.json"):
                        shutil.copyfile(root/rel,frozen/rel)
                    subprocess.run([sys.executable,"scripts/test_deep_lite_last_accepted.py",
                        "SaleEpisode.test_frozen_current_sale_episode_census"],cwd=frozen,check=True)
                finally:
                    subprocess.run(["git","-C",str(root),"worktree","remove","--force",str(frozen)],check=True)
            return
        saved=deep_lite.state()
        saved_copy=copy.deepcopy(saved)
        source=deep_lite.load(deep_lite.SOURCE_WORK)
        prior=deep_lite.expand_work(deep_lite.load(deep_lite.WORK))
        store=deep_lite.load(root/history.STORE_SNAPSHOT_PATH)
        self.assertEqual(len(saved["entries"]),583)
        self.assertEqual(len(prior["items"]),358)
        self.assertEqual(len(source["items"]),505)
        when=max([deep_lite.utc(store["observed_at_utc"])]
                 +[deep_lite.utc(e["accepted_at_utc"]) for e in saved["entries"].values()])+timedelta(seconds=1)
        baseline=[a for a in prior["items"][0]["reference_anchors"] if a["source"]=="historical_owner_rating"]
        cfg=copy.deepcopy(deep_lite.contract())
        cfg.pop("sale_episode_policy",None)
        with patch.object(deep_lite,"_baseline_anchors",return_value=baseline):
            with patch.object(deep_lite,"contract",return_value=cfg):
                before=deep_lite.build_work(source,saved,when)
            after=deep_lite.build_work(source,saved,when)
        generation=progressive_pass1.semantic_generation()
        matches=deep_lite.accepted_current_index(source,saved,when,current_generation=generation)
        protected={i["work_id"]:e for e,i in matches.values()
                   if (i.get("current_compatibility") or {}).get("assessment_profile_status")=="current_for_sale"}
        before_ids={i["work_id"] for i in before["items"]}
        after_ids={i["work_id"] for i in after["items"]}
        self.assertTrue(after_ids<=before_ids)
        self.assertFalse(set(protected)&after_ids)
        unknown=[x for x in after["blocked"] if x.get("reason")=="sale_episode_unknown"]
        for e,i in matches.values():
            self.assertEqual(e,saved["entries"][e["item_id"]])
            if i["work_id"] in protected:
                self.assertEqual(after["sale_episode_bindings"][e["item_id"]]["accepted_item_id"],e["item_id"])
        self.assertEqual(saved,saved_copy)
        self.assertEqual(len(after_ids),len(after["items"]))
        self.assertEqual((len(before_ids),len(after_ids),len(protected),len(unknown),len(matches)),(358,174,130,54,277))
        with patch.object(deep_lite,"accepted_current_index",return_value=matches):
            idx=progressive.build_state_index()
        current_count=sum(bool(x["deep_authoritative_completed"]) for x in idx.values())
        self.assertEqual(current_count,sum(e["fit_status"] in {"fit","not_fit"} for e,_ in matches.values()))
        visual=deep_lite.load(root/"data/production/visual/current.json")
        cards=visual["purchase_v3_view"]["catalog_items"]
        counts={"current_latest_profile":0,"current_for_sale":0,"provisional":0,"unassessed":0}
        for card in cards:
            row=progressive.publication_state(idx[card["purchase_v3"]["anchor_family_id"]])
            if row["analysis_semantic_source"]=="deep_lite":
                key=("current_for_sale" if (row.get("deep_lite",{}).get("current_compatibility") or {}).get("assessment_profile_status")=="current_for_sale"
                     else "current_latest_profile")
                counts[key]+=1
            elif row["analysis_semantic_source"]=="deep_lite_last_accepted":
                counts["provisional"]+=1
            else:
                counts["unassessed"]+=1
        normal=[i for i in source["items"] if i.get("work_mode")=="normal_first_pass"]
        extra=deep_lite._current_v3_backfill(source,{i["work_id"] for i in normal},when)
        original_load=deep_lite.load
        with patch.object(deep_lite,"accepted_current_index",return_value=matches), \
             patch.object(deep_lite,"_current_v3_backfill",return_value=extra), \
             patch.object(deep_lite,"load",side_effect=lambda p: deep_lite.compact_work(after) if Path(p)==deep_lite.WORK else original_load(p)):
            metrics=build_site_status.build_deep_lite_metrics(source)
        self.assertEqual(metrics["deep_lite_ready_count"],len(after["items"]))
        self.assertEqual(metrics["deep_lite_sale_protected_count"],len(protected))
        self.assertEqual(metrics["deep_lite_sale_unknown_count"],len(unknown))
        self.assertEqual(metrics["deep_lite_completed_count"],current_count)
        latest=history.latest_definitive(saved)
        inputs=history.sale_episode_context(when,min(deep_lite.utc(e["accepted_at_utc"]) for e in latest.values()))
        proof_context=history.current_reuse_context()
        refresh=0
        for item in normal+extra:
            if item["work_id"] not in after_ids:
                continue
            e=latest.get(item["appid"])
            if not e or e["profile_semantic_sha256"]==item["profile_semantic_sha256"]:
                continue
            relation=history.classify_sale_episode(e["appid"],history.prior_episode_anchor(e,inputs),inputs)
            if relation["relation"]=="new" and history.compatible_current_evidence(
                    e,deep_lite._lite_item(item),source,proof_context,sale_source=item):
                refresh+=1
        print("FROZEN_SALE_EPISODE_CENSUS",json.dumps({
            "pin":pin,"clock":when.isoformat(),"persisted_queue":len(prior["items"]),
            "before":len(before_ids),"after":len(after_ids),"excluded_proved_same_sale":len(before_ids&set(protected)),
            "protected_current":len(protected),"unknown_held":len(unknown),"confirmed_new_sale_refresh":refresh,
            "current_completion":current_count,"published_top100_projection":counts,"site_metrics":metrics
        },sort_keys=True))


    def test_expired_dossier_clock_and_private_authority(self):
        doc = {"generated_at_utc": "2026-10-01T00:00:00Z",
               "expires_at_utc": "2026-10-21T00:00:00Z"}
        now = deep_lite.utc("2026-12-13T00:00:00Z")
        with self.assertRaises(ValueError):
            deep_lite.dossier_validation_time(doc, now)
        self.assertEqual(deep_lite.dossier_validation_time(doc, now, historical=True),
                         deep_lite.utc(doc["generated_at_utc"]))
        with self.assertRaises(ValueError):
            deep_lite.dossier_validation_time(doc, deep_lite.utc("2026-09-01T00:00:00Z"), historical=True)
        item = {"appid": "123", "item_id": "id", "dossier_path": "old",
                "dossier_content_sha256": "digest"}
        work = {"bundle_analysis_scope": {"contract": "BUNDLE-MEMBER-ANALYSIS-SCOPE-V1",
                "private_appids": ["123"], "appids": ["123"]},
                "historical_dossier_bindings": {"id": {k: item[k] for k in
                    ("appid", "dossier_path", "dossier_content_sha256")}}}
        self.assertTrue(deep_lite.historical_dossier_authorized(work, item))
        self.assertFalse(deep_lite.historical_dossier_authorized(work, {**item, "dossier_path": "other"}))
        work["bundle_analysis_scope"]["private_appids"] = []
        self.assertFalse(deep_lite.historical_dossier_authorized(work, item))
        ordinary = {**item, "family_id": "game:123", "taste_subject_key": "App_123",
                    "semantic_input": {"semantic_condition": {"base_appids": ["123"]}}}
        self.assertFalse(deep_lite.historical_dossier_authorized(work, ordinary))
        new_work = {**work, "dossier_history_policy": "DOSSIER-NATIVE-REVIEW-CATEGORY-V1"}
        self.assertTrue(deep_lite.historical_dossier_authorized(new_work, ordinary))
        self.assertFalse(deep_lite.historical_dossier_authorized(new_work,
            {**ordinary, "taste_subject_key": "Sub_123"}))
        self.assertFalse(deep_lite.historical_dossier_authorized(new_work,
            {**ordinary, "dossier_content_sha256": "wrong"}))

    def test_current_exact_game_aged_primary_dossier_keeps_strict_original_validation(self):
        item = {"appid": "123", "family_id": "game:123", "taste_subject_key": "App_123",
                "semantic_input": {"semantic_condition": {"base_appids": ["123"]}}}
        cfg = {"refresh_policy": {"contract": "DEEP-LITE-REFRESH-POLICY-V1"}}
        now = deep_lite.utc("2026-12-13T00:00:00Z")
        with patch.object(deep_lite, "exact_dossier", side_effect=[
                ValueError("Dossier expired at acceptance boundary"), {}]) as verify:
            self.assertTrue(deep_lite.current_work_dossier(item, now, cfg))
            self.assertEqual(verify.call_count, 2)
            verify.assert_called_with(item, at=now, historical=True)
        with patch.object(deep_lite, "exact_dossier",
                          side_effect=ValueError("Dossier expired at acceptance boundary")) as verify:
            with self.assertRaises(ValueError):
                deep_lite.current_work_dossier({**item, "taste_subject_key": "Sub_123"}, now, cfg)
            self.assertEqual(verify.call_count, 1)
        with patch.object(deep_lite, "exact_dossier", side_effect=ValueError("bad binding")) as verify:
            with self.assertRaises(ValueError):
                deep_lite.current_work_dossier(item, now, cfg)
            self.assertEqual(verify.call_count, 1)

    def test_refresh_requires_both_conditions_for_ordinary_only(self):
        for private in (False, True):
            for changed in (False, True):
                for relation in ("same", "unknown", "new"):
                    self.assertEqual(deep_lite.repeat_required(private=private,
                        profile_changed=changed, relation=relation),
                        not private and changed and relation == "new")

    def test_six_calendar_months_exact_boundary_and_timezone(self):
        policy = deep_lite.queue_policy(deep_lite.contract())
        # Historical fixtures deliberately retain their original contract.
        if policy is None:
            policy = {"ordinary_repeat_minimum_calendar_months": 6,
                      "calendar_timezone": "Europe/Samara"}
        for start, boundary in (
            ("2026-01-31T12:34:56+04:00", "2026-07-31T12:34:56+04:00"),
            ("2025-08-31T23:59:59+04:00", "2026-02-28T23:59:59+04:00"),
            ("2023-08-31T23:59:59+04:00", "2024-02-29T23:59:59+04:00"),
            ("2024-02-29T00:00:00+04:00", "2024-08-29T00:00:00+04:00"),
            ("2026-11-30T23:30:00+04:00", "2027-05-30T19:30:00Z"),
            ("2026-08-30T21:00:00Z", "2027-02-27T21:00:00Z"),
        ):
            from datetime import timedelta
            at = deep_lite.utc(boundary)
            with self.subTest(start=start, boundary=boundary):
                self.assertFalse(deep_lite.repeat_interval_elapsed(start, at-timedelta(microseconds=1), policy))
                self.assertTrue(deep_lite.repeat_interval_elapsed(start, at, policy))
                self.assertTrue(deep_lite.repeat_interval_elapsed(start, at+timedelta(microseconds=1), policy))
        for bad in (None, "", "2026-01-01", "garbage", "2028-01-01T10:00:00Z"):
            self.assertFalse(deep_lite.repeat_interval_elapsed(bad, "2027-01-01T10:00:00Z", policy))
        for private in (False, True):
            for changed in (False, True):
                for relation in ("same", "unknown", "new"):
                    self.assertEqual(deep_lite.repeat_required(private=private, profile_changed=changed,
                        relation=relation, accepted_at="2026-01-01T10:00:00Z",
                        at="2026-07-01T10:00:00Z", policy=policy),
                        not private and changed and relation=="new")
                    self.assertFalse(deep_lite.repeat_required(private=private, profile_changed=changed,
                        relation=relation, accepted_at="2026-01-01T10:00:00Z",
                        at="2026-06-30T10:00:00Z", policy=policy))

    def test_inflight_original_primary_proof_survives_later_dossier_change(self):
        a, b = self.source("a"), self.source("b")
        original, candidate_work = self.manual(a, "1"), self.manual(b, "2")
        item = original["items"][0]
        candidate = {k: v for k, v in candidate_work["items"][0].items() if k != "reference_anchors"}
        issued = deep_lite.utc("2026-12-01T01:00:00+00:00")
        accepted = deep_lite.utc("2026-12-02T01:00:00+00:00")
        episode = {"relation": "same", "episode_id": "d"*64,
                   "current_observed_at_utc": "2026-12-02T00:00:00+00:00"}
        proof = {"contract": "DEEP-LITE-SALE-INFLIGHT-V1",
                 "original_work_commit": "a"*40, "issued_at_utc": issued.isoformat(),
                 "accepted_against_item": candidate,
                 "accepted_against_item_id": candidate["item_id"],
                 "accepted_against_work_id": candidate["work_id"],
                 "accepted_against_profile_pin_sha256": candidate["profile_pin_sha256"],
                 "accepted_against_source_work_sha256": deep_lite.sha256(b),
                 "accepted_against_manifest_id": "2"*64,
                 "sale_episode_id": episode["episode_id"],
                 "sale_observed_at_utc": episode["current_observed_at_utc"]}
        e = {"appid": "123", "accepted_at_utc": accepted.isoformat(),
             "source_path": "data/ai_inbox/deep_lite/results/batch_"+"1"*64+".json",
             "sale_inflight_acceptance": proof}
        later = {**b["items"][0], "dossier_content_sha256": "9"*64,
                 "dossier_compatibility_binding": {"contract": "changed"}}
        with patch.object(history, "_inflight_origin_proof", return_value=(original, issued)), \
             patch.object(history, "_acceptance_source", return_value=b), \
             patch.object(history, "_acceptance_source_digest", return_value=deep_lite.sha256(b)), \
             patch.object(history, "_committed_json", return_value={"sale_episode_policy": {"boundary_rule": "known_selected_end_v2"}}), \
             patch.object(history, "_historical_sale_context", return_value=None), \
             patch.object(history, "classify_sale_episode", return_value=episode):
            self.assertTrue(history._verify_inflight_acceptance("b"*40, e, original, item, later))
            bad = copy.deepcopy(b)
            bad["items"][0]["dossier_compatibility_binding"] = {"contract": "wrong"}
            with patch.object(history, "_acceptance_source", return_value=bad), \
                 patch.object(history, "_acceptance_source_digest", return_value=deep_lite.sha256(bad)):
                forged = copy.deepcopy(e)
                forged["sale_inflight_acceptance"]["accepted_against_source_work_sha256"] = deep_lite.sha256(bad)
                self.assertFalse(history._verify_inflight_acceptance("b"*40, forged, original, item, later))
            # The older accepted item was produced via backfill, not primary
            # PASS2. Reproduce both exact authorizations from the original
            # Dossier binding, not today's changed source.
            old_backfill = {**b, "items": []}
            backfill_entry = copy.deepcopy(e)
            backfill_entry["sale_inflight_acceptance"]["accepted_against_source_work_sha256"] = deep_lite.sha256(old_backfill)
            parent = "c"*40
            with patch.object(history, "_acceptance_source", return_value=old_backfill), \
                 patch.object(history, "_acceptance_source_digest", return_value=deep_lite.sha256(old_backfill)), \
                 patch.object(history, "_git", return_value=parent.encode()), \
                 patch.object(history, "_original_dossier_binding",
                              return_value=b["items"][0]["dossier_compatibility_binding"]) as historical:
                self.assertTrue(history._verify_inflight_acceptance("b"*40, backfill_entry, original, item, later))
                historical.assert_called_once_with(
                    parent, item["dossier_path"], item["dossier_content_sha256"],
                    item["appid"], item["title"], accepted.isoformat(),
                    historical=False, historical_ref=parent)
                historical.return_value = {"contract": "forged historical binding"}
                self.assertFalse(history._verify_inflight_acceptance("b"*40, backfill_entry, original, item, later))
                historical.side_effect = ValueError("unproved original Dossier")
                self.assertFalse(history._verify_inflight_acceptance("b"*40, backfill_entry, original, item, later))

    def test_historical_legacy_blob_replaced_deleted_and_symlink(self):
        import subprocess
        import tempfile
        from pathlib import Path
        from taste_steam_review_dossier_strict import historical_legacy_blob
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                return subprocess.check_output(["git", "-C", tmp, *args], stderr=subprocess.DEVNULL).decode().strip()
            git("init")
            git("config", "user.name", "test")
            git("config", "user.email", "test@example.com")
            path = root / "data/cache/taste_steam_review_dossiers/App_123.json"
            path.parent.mkdir(parents=True)
            original = b'{"appid":"123","title":"Example 123"}'
            path.write_bytes(original)
            git("add", ".")
            git("commit", "-m", "original")
            pin = git("rev-parse", "HEAD")
            path.write_bytes(b'{"changed":true}')
            git("add", ".")
            git("commit", "-m", "replace")
            self.assertEqual(historical_legacy_blob(root, pin, path.relative_to(root)), original)
            path.unlink()
            git("add", "-u")
            git("commit", "-m", "delete")
            self.assertEqual(historical_legacy_blob(root, pin, path.relative_to(root)), original)
            path.symlink_to("elsewhere.json")
            git("add", ".")
            git("commit", "-m", "unsafe symlink")
            with self.assertRaises(ValueError):
                historical_legacy_blob(root, git("rev-parse", "HEAD"), path.relative_to(root))
            with self.assertRaises(ValueError):
                historical_legacy_blob(root, "HEAD", path.relative_to(root))
            from dossier_v3_canonical import _read_only_git_scope
            with _read_only_git_scope():
                for _ in range(3):
                    self.assertEqual(historical_legacy_blob(root, pin, path.relative_to(root)), original)
                with self.assertRaises(ValueError):
                    historical_legacy_blob(root, git("rev-parse", "HEAD"), path.relative_to(root))
                with self.assertRaises(ValueError):
                    historical_legacy_blob(root, "0" * 40, path.relative_to(root))

    def test_late_reserved_history_after_canonical_prune(self):
        self.test_late_reserved_history_replays_exact_original_after_dossier_and_profile_change(retire=True)

    def test_late_reserved_history_replays_exact_original_after_dossier_and_profile_change(self, retire=False):
        import hashlib
        import os
        import subprocess
        import tempfile
        from pathlib import Path
        import progressive_pass2 as p2
        import deep_lite_reserved_batches as reserved
        import ingest_deep_lite
        a, b = self.source("a"), self.source("b")
        original_source = a["items"][0]
        original_bytes = b'{"appid":"123","title":"Example 123"}'
        original_source["dossier_path"] = "data/cache/taste_steam_review_dossiers/App_123.json"
        original_source["dossier_content_sha256"] = hashlib.sha256(original_bytes).hexdigest()
        original_source["authorization_id"] = p2.authorization_id(
            original_source, original_source["dossier_content_sha256"],
            original_source["dossier_compatibility_binding"],
            score_evidence_contract_value=p2.SCORE_EVIDENCE_CONTRACT)
        old = self.manual(a, "1")
        old.update(schema_version=1, mode="production_active", active=True)
        new = self.manual(b, "2")
        cfg = deep_lite.contract()
        cfg["refresh_policy"] = {"contract": "DEEP-LITE-REFRESH-POLICY-V1"}
        cfg.pop("queue_policy", None)  # exercise original pre-calendar contract
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = {**os.environ, "GIT_AUTHOR_DATE": "2026-12-01T01:00:00+00:00",
                   "GIT_COMMITTER_DATE": "2026-12-01T01:00:00+00:00"}
            def git(*args):
                return subprocess.check_output(["git", "-C", tmp, *args], env=env,
                                               stderr=subprocess.DEVNULL).decode().strip()
            git("init")
            git("config", "user.name", "test")
            git("config", "user.email", reserved.WRITER_EMAIL)
            d = root / original_source["dossier_path"]
            d.parent.mkdir(parents=True)
            d.write_bytes(original_bytes)
            git("add", ".")
            git("commit", "-m", "original Dossier")
            inbox = root / reserved.INBOX_PATH
            reserved.issue_ready_batches(old, git("rev-parse", "HEAD"), inbox)
            ready = next(inbox.glob("ready_*.work"))
            ready_bytes = ready.read_bytes()
            work = deep_lite.expand_work(deep_lite.load(ready))
            git("add", ".")
            git("commit", "-m", reserved.WRITER_MESSAGE)
            origin = git("rev-parse", "HEAD")
            d.write_bytes(b'{"changed":true}')
            git("add", ".")
            git("commit", "-m", "replace Dossier")
            if retire:
                archive = ready.with_name(ready.name.replace("ready_", "retired_", 1))
                ready.rename(archive)
                ready = archive
                git("add", ".")
                git("commit", "-m", reserved.WRITER_MESSAGE)
            path, batch = self.result(work)
            deep_lite.dump(root / path, batch)
            git("add", ".")
            git("commit", "-m", "submit original comparison")
            when = "2026-12-03T01:00:00+00:00"
            with patch.object(deep_lite, "ROOT", root), patch.object(history, "ROOT", root), \
                 patch.object(ingest_deep_lite, "ROOT", root), patch.object(deep_lite, "contract", return_value=cfg), \
                 patch.object(history, "_original_dossier_binding", return_value=original_source["dossier_compatibility_binding"]) as checked:
                self.assertEqual(ingest_deep_lite.committed_manual_work(path, batch, with_origin=True), (work, origin))
                baseline, _ = deep_lite.ingest_manual_batch(work, path, batch, starting_state=state(), accepted_at=when)
                saved, report = deep_lite.ingest_manual_batch(work, path, batch, starting_state=state(),
                    current_work=new, retired_origin=origin, accepted_at=when)
                self.assertEqual(len(report["accepted"]), 1, report)
                key = work["items"][0]["item_id"]
                entry = saved["entries"][key]
                self.assertEqual(entry["fit_points"], baseline["entries"][key]["fit_points"])
                self.assertEqual(entry["result_sha256"], baseline["entries"][key]["result_sha256"])
                marker = entry["reserved_history_acceptance"]
                self.assertEqual(marker["original_work_commit"], origin)
                self.assertEqual(marker["issued_at_utc"], "2026-12-01T01:00:00+00:00")
                self.assertEqual(checked.call_args.kwargs["historical_ref"], origin)
                self.assertEqual(ready.read_bytes(), ready_bytes)
                # Rejection of forged origin and a newer accepted assignment.
                rejected, failure = deep_lite.ingest_manual_batch(work, path, batch, starting_state=state(),
                    current_work=new, retired_origin="0"*40, accepted_at=when)
                self.assertFalse(rejected["entries"])
                self.assertTrue(failure["rejected"])
                newer_path, newer_batch = self.result(new)
                newer, _ = deep_lite.ingest_manual_batch(new, newer_path, newer_batch, starting_state=state(),
                                                        accepted_at=when)
                before = copy.deepcopy(newer)
                newer, failure = deep_lite.ingest_manual_batch(work, path, batch, starting_state=newer,
                    current_work=new, retired_origin=origin, accepted_at=when)
                self.assertEqual(newer, before)
                self.assertTrue(failure["rejected"])
                # Canonical acceptance deletes the result/ready transport but
                # the original proof must remain reproducible from Git.
                deep_lite.dump(root / history.STATE_PATH, saved)
                deep_lite.dump(root / history.REPORT_PATH, report)
                ready.unlink()
                (root / path).unlink()
                git("add", ".")
                git("commit", "-m", reserved.WRITER_MESSAGE)
                commit = git("rev-parse", "HEAD")
                self.assertTrue(history._verify_reserved_history(commit, entry, work, work["items"][0]))
                context = (commit, saved["entries"], {key: commit})
                proof = history.compatible_current_evidence(entry, deep_lite._lite_item(b["items"][0]), b,
                    context, sale_source=b["items"][0], historical_reuse=True)
                self.assertIsNotNone(proof)
                self.assertEqual(proof["accepted_item_id"], key)
                forged = copy.deepcopy(entry)
                forged["reserved_history_acceptance"]["issued_at_utc"] = when
                self.assertFalse(history._verify_reserved_history(commit, forged, work, work["items"][0]))
                # Ordinary and sale-inflight receipts without the retired marker
                # must still prove the canonical writer's issuance, not acceptance.
                normal = {k: v for k, v in entry.items() if k != "reserved_history_acceptance"}
                with patch.object(history, "_original_dossier_binding",
                                  return_value=original_source["dossier_compatibility_binding"]) as original_binding:
                    self.assertTrue(history._accepted_dossier_valid(commit, commit, normal, work, work["items"][0]))
                    self.assertEqual(original_binding.call_args.args[5], marker["issued_at_utc"])
                    sale = {**normal, "sale_inflight_acceptance": {
                        "original_work_commit": origin, "issued_at_utc": marker["issued_at_utc"]}}
                    self.assertTrue(history._accepted_dossier_valid(commit, commit, sale, work, work["items"][0]))
                    sale["sale_inflight_acceptance"]["issued_at_utc"] = when
                    self.assertFalse(history._accepted_dossier_valid(commit, commit, sale, work, work["items"][0]))
                    self.assertFalse(history._accepted_dossier_valid(commit, commit, forged, work, work["items"][0]))
                    with patch.object(history, "_accepted_reserved_origin", return_value=None):
                        self.assertFalse(history._accepted_dossier_valid(commit, commit, normal, work, work["items"][0]))

    def test_private_history_transition_establishes_observed_ordinary_baseline(self):
        a, b = self.source("a"), self.source("b")
        work = self.manual(a, "1")
        path, batch = self.result(work)
        saved, report = deep_lite.ingest_manual_batch(work, path, batch, starting_state=state(),
            accepted_at="2026-12-01T01:00:00+00:00")
        self.assertEqual(len(report["accepted"]), 1)
        prior = history.latest_definitive(saved)["123"]
        before = copy.deepcopy(saved)
        cfg = deep_lite.contract()
        cfg["refresh_policy"] = {"contract": "DEEP-LITE-REFRESH-POLICY-V1"}
        cfg.pop("queue_policy", None)  # exercise original pre-calendar contract
        first = self.observation(3, end="2026-12-03T12:00:00+00:00")
        second = self.observation(4, end="2026-12-10T12:00:00+00:00")
        def proof(e, item, source, context, *, sale_source=None, historical_reuse=False):
            return {"original_private_bundle": True, "accepted_item_id": e["item_id"]} if historical_reuse else None
        with patch.object(deep_lite, "contract", return_value=cfg), \
             patch.object(deep_lite, "exact_dossier", return_value={}), \
             patch.object(history, "current_reuse_context", return_value=object()), \
             patch.object(history, "compatible_current_evidence", side_effect=proof), \
             patch.object(deep_lite, "private_scope_appids", return_value={"123"}) as private:
            ctx = self.ctx(first)
            holds = {}
            matches = deep_lite._accepted_matches(b, b["items"], saved, ctx[2], cfg,
                holds=holds, sale_projection=(ctx, {}))
            selected = matches[b["items"][0]["work_id"]][1]
            self.assertNotIn("sale_episode_binding", selected)
            self.assertFalse(holds)
            private.return_value = set()
            matches = deep_lite._accepted_matches(b, b["items"], saved, ctx[2], cfg,
                holds=holds, sale_projection=(ctx, {}))
            selected = matches[b["items"][0]["work_id"]][1]
            binding = selected["sale_episode_binding"]
            self.assertTrue(binding["ordinary_baseline_from_observation"])
            self.assertEqual(binding["protected_since_observed_at_utc"], first["observed_at_utc"])
            self.assertEqual(binding["accepted_profile_semantic_sha256"], prior["profile_semantic_sha256"])
            self.assertEqual(selected["current_compatibility"]["sale_episode"]["relation"], "unknown")
            ctx = self.ctx(first, second, bindings={prior["item_id"]: binding})
            self.assertEqual(history.classify_sale_episode("123", history.prior_episode_anchor(prior, ctx), ctx)["relation"], "new")
            self.assertEqual(deep_lite._accepted_matches(b, b["items"], saved, ctx[2], cfg,
                holds=holds, sale_projection=(ctx, {})), {})
            # Reentry as private retains original irrespective of the new App episode.
            private.return_value = {"123"}
            matches = deep_lite._accepted_matches(b, b["items"], saved, ctx[2], cfg,
                holds=holds, sale_projection=(ctx, {}))
            self.assertEqual(matches[b["items"][0]["work_id"]][0], prior)
            self.assertNotIn("sale_episode_binding", matches[b["items"][0]["work_id"]][1])
            # Private selection cannot create an App sale binding, but it
            # must not erase the already proved ordinary observation from
            # the canonical manifest. Nor may a temporary scope exit.
            committed = {prior["item_id"]: binding}
            with patch.object(history, "_previous_episode_bindings", return_value=committed), \
                 patch.object(history, "sale_episode_context", return_value=ctx), \
                 patch.object(deep_lite, "_current_v3_backfill", return_value=[]), \
                 patch.object(deep_lite, "_baseline_anchors", return_value=self.anchors()):
                private_manifest = deep_lite.build_work(b, saved, ctx[2])
                self.assertEqual(private_manifest["items"], [])
                self.assertEqual(private_manifest["sale_episode_bindings"], committed)
                absent_manifest = deep_lite.build_work({**b, "items": []}, saved, ctx[2])
                self.assertEqual(absent_manifest["items"], [])
                self.assertEqual(absent_manifest["sale_episode_bindings"], committed)
                private.return_value = set()
                ordinary_manifest = deep_lite.build_work(b, saved, ctx[2])
                self.assertEqual(len(ordinary_manifest["items"]), 1)
                self.assertEqual(ordinary_manifest["sale_episode_bindings"], committed)
                committed[prior["item_id"]] = {**binding, "accepted_profile_semantic_sha256": "0"*64}
                self.assertEqual(history.carried_episode_bindings(saved, ctx[2]), {})
                committed[prior["item_id"]] = {**binding, "current_observed_at_utc": "2030-01-01T00:00:00+00:00"}
                self.assertEqual(history.carried_episode_bindings(saved, ctx[2]), {})
            self.assertEqual(saved, before)

    def test_unproved_history_cannot_issue_repeat_and_first_time_still_can(self):
        a, b = self.source("a"), self.source("b")
        work = self.manual(a, "1")
        path, batch = self.result(work)
        saved, _ = deep_lite.ingest_manual_batch(work, path, batch, starting_state=state(),
                                                accepted_at="2026-12-01T01:00:00+00:00")
        cfg = deep_lite.contract()
        cfg["refresh_policy"] = {"contract": "DEEP-LITE-REFRESH-POLICY-V1"}
        cfg.pop("queue_policy", None)  # exercise original pre-calendar contract
        now = deep_lite.utc("2026-12-05T01:00:00+00:00")
        with patch.object(deep_lite, "contract", return_value=cfg), \
             patch.object(deep_lite, "_current_v3_backfill", return_value=[]), \
             patch.object(deep_lite, "_baseline_anchors", return_value=self.anchors()), \
             patch.object(deep_lite, "exact_dossier", return_value={}), \
             patch.object(history, "current_reuse_context", return_value=None), \
             patch.object(history, "sale_episode_context", return_value=None), \
             patch.object(history, "compatible_current_evidence", return_value=None), \
             patch.object(history, "prior_episode_anchor", side_effect=lambda e, c: e["accepted_at_utc"]), \
             patch.object(history, "classify_sale_episode", return_value={"relation": "new"}):
            blocked = deep_lite.build_work(b, saved, now)
            self.assertEqual(blocked["items"], [])
            self.assertEqual(blocked["blocked"][0]["reason"], "historical_acceptance_unproved")
            self.assertEqual(len(deep_lite.build_work(b, state(), now)["items"]), 1)
            corrupt = copy.deepcopy(saved)
            next(iter(corrupt["entries"].values()))["result_sha256"] = "0" * 64
            self.assertEqual(deep_lite.build_work(b, corrupt, now)["items"], [])

    def test_transaction_reserved_issuance_retains_aged_sale_inflight(self):
        a, b = self.source("a"), self.source("b")
        work = self.manual(a, "1")
        path, batch = self.result(work)
        saved, _ = deep_lite.ingest_manual_batch(work, path, batch, starting_state=state(),
                                                accepted_at="2026-12-01T01:00:00+00:00")
        prior = next(iter(saved["entries"].values()))
        prior["source_manifest_id"] = work["manual_manifest_id"]
        prior["sale_inflight_acceptance"] = {"contract": "DEEP-LITE-SALE-INFLIGHT-V1"}
        b["items"][0]["historical_dossier_evidence"] = True
        issuance = {"contract": "DEEP-LITE-RESERVED-HISTORY-V1",
                    "original_manifest_id": work["manual_manifest_id"],
                    "original_semantic_generation_id": work["items"][0]["semantic_generation_id"],
                    "original_private_bundle": False}
        transient = {prior["item_id"]: {"receipt_marker": prior["sale_inflight_acceptance"],
                     "reserved_issuance": issuance, "accepted_entry": copy.deepcopy(prior)}}
        cfg = deep_lite.contract()
        cfg["refresh_policy"] = {"contract": "DEEP-LITE-REFRESH-POLICY-V1"}
        cfg.pop("queue_policy", None)  # exercise original pre-calendar contract
        now = deep_lite.utc("2026-12-05T01:00:00+00:00")
        with patch.object(deep_lite, "contract", return_value=cfg), \
             patch.object(deep_lite, "_current_v3_backfill", return_value=[]), \
             patch.object(deep_lite, "_baseline_anchors", return_value=self.anchors()), \
             patch.object(deep_lite, "exact_dossier", return_value={}), \
             patch.object(history, "current_reuse_context", return_value=None), \
             patch.object(history, "sale_episode_context", return_value=None), \
             patch.object(history, "compatible_current_evidence", return_value=None), \
             patch.object(history, "prior_episode_anchor", side_effect=lambda e, c: e["accepted_at_utc"]), \
             patch.object(history, "bind_current_episode", return_value=None), \
             patch.object(history, "classify_sale_episode", return_value={"relation": "same"}):
            good = deep_lite.build_work(b, saved, now, verified_inflight=transient)
            self.assertEqual(good["items"], [])
            self.assertFalse(good["blocked"])
            transient[prior["item_id"]]["accepted_entry"]["fit_points"] = 0
            bad = deep_lite.build_work(b, saved, now, verified_inflight=transient)
            self.assertEqual(bad["items"], [])
            self.assertEqual(bad["blocked"][0]["reason"], "historical_acceptance_unproved")

    def test_return_to_profile_on_new_sale_uses_distinct_immutable_id(self):
        a, b = self.source("a"), self.source("b")
        saved = state()
        for source, tag, when in ((a, "1", "2026-12-01T01:00:00+00:00"),
                                  (b, "2", "2026-12-03T01:00:00+00:00")):
            work = self.manual(source, tag)
            path, batch = self.result(work)
            saved, report = deep_lite.ingest_manual_batch(work, path, batch, starting_state=saved, accepted_at=when)
            self.assertEqual(len(report["accepted"]), 1)
        before = copy.deepcopy(saved)
        first = deep_lite.item_id(a["items"][0])
        last = history.latest_definitive(saved)["123"]["item_id"]
        cfg = deep_lite.contract()
        cfg["refresh_policy"] = {"contract": "DEEP-LITE-REFRESH-POLICY-V1"}
        cfg.pop("queue_policy", None)  # exercise original pre-calendar contract
        now = deep_lite.utc("2026-12-05T01:00:00+00:00")
        def proof(e, item, source, context, *, sale_source=None, historical_reuse=False):
            return {"original_private_bundle": False, "accepted_item_id": e["item_id"]} if historical_reuse else None
        with patch.object(deep_lite, "contract", return_value=cfg), \
             patch.object(deep_lite, "_current_v3_backfill", return_value=[]), \
             patch.object(deep_lite, "_baseline_anchors", return_value=self.anchors()), \
             patch.object(deep_lite, "exact_dossier", return_value={}), \
             patch.object(history, "current_reuse_context", return_value=object()), \
             patch.object(history, "compatible_current_evidence", side_effect=proof), \
             patch.object(history, "sale_episode_context", return_value=None), \
             patch.object(history, "prior_episode_anchor", side_effect=lambda e, c: e["accepted_at_utc"]), \
             patch.object(history, "bind_current_episode", return_value=None), \
             patch.object(history, "classify_sale_episode", return_value={"relation": "same"}) as sale:
            same = deep_lite.build_work(a, saved, now)
            self.assertEqual(same["items"], [])
            sale.return_value = {"relation": "unknown"}
            self.assertEqual(deep_lite.build_work(a, saved, now)["items"], [])
            sale.return_value = {"relation": "new"}
            # Same immutable history is retained, not reissued before its latest
            # definitive calendar anniversary. No timer for a never-analyzed game.
            live_policy = {"contract": "DEEP-LITE-QUEUE-POLICY-V1",
                "ordinary_repeat_minimum_calendar_months": 6, "calendar_timezone": "Europe/Samara",
                "group_order": ["top100_bundle", "standalone", "other_bundle"], "top100_limit": 100}
            cfg["queue_policy"] = live_policy
            with patch.object(deep_lite, "current_top100_bundle_members", return_value=(None, {})):
                self.assertEqual(deep_lite.build_work(a, saved, now)["items"], [])
                self.assertEqual(len(deep_lite.build_work(a, state(), now)["items"]), 1)
                # Only-insufficient history does not start the calendar interval.
                insufficient = entry("9", "insufficient")
                self.assertEqual(len(deep_lite.build_work(a, state(insufficient), now)["items"]), 1)
                selected = deep_lite._accepted_matches(a, a["items"], saved, now, cfg)
                pair = next(iter(selected.values()))
                self.assertEqual(pair[0]["item_id"], last)
                self.assertTrue(pair[1]["current_compatibility"]["repeat_deferred_by_calendar"])
                now = deep_lite.utc("2027-06-03T01:00:00Z")
                work = deep_lite.build_work(a, saved, now)
            self.assertEqual(len(work["items"]), 1)
            item = work["items"][0]
            self.assertEqual(item["refresh_after_item_id"], last)
            self.assertNotIn(item["item_id"], {first, last})
            self.assertEqual(item["item_id"], deep_lite.item_id(item))
            self.assertEqual(deep_lite.build_work(a, saved, now)["items"], work["items"])
            self.assertEqual(saved, before)
            path, batch = self.result(work)
            after, report = deep_lite.ingest_manual_batch(work, path, batch, starting_state=copy.deepcopy(saved),
                                                         accepted_at=now.isoformat())
            self.assertEqual(len(report["accepted"]), 1)
            self.assertEqual({k: after["entries"][k] for k in before["entries"]}, before["entries"])
            self.assertEqual(history.latest_definitive(after)["123"]["item_id"], item["item_id"])
            self.assertEqual(deep_lite.build_work(a, after, now)["items"], [])

    def test_frozen_bundle_refresh_policy_original_receipts(self):
        """Read-only baseline for #974: original authority, not new-policy success."""
        import shutil
        import subprocess
        import sys
        import tempfile
        from pathlib import Path

        pin = "bb50b89d99919312395537f8d11a89cbf53cabef"
        root = deep_lite.ROOT
        head = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
        if head != pin:
            with tempfile.TemporaryDirectory() as tmp:
                frozen = Path(tmp) / "frozen"
                subprocess.run(["git", "-C", str(root), "worktree", "add",
                                "--detach", str(frozen), pin], check=True)
                try:
                    rel = "scripts/test_deep_lite_last_accepted.py"
                    shutil.copyfile(root / rel, frozen / rel)
                    subprocess.run([sys.executable, rel,
                                    "SaleEpisode.test_frozen_bundle_refresh_policy_original_receipts"],
                                   cwd=frozen, check=True)
                finally:
                    subprocess.run(["git", "-C", str(root), "worktree", "remove",
                                    "--force", str(frozen)], check=True)
            return
        expected = set("""1143900 1146600 1151250 1154040 1164050 1172650
            1184760 1185780 1186040 1189230 1193590 1212020 1237490 1237510
            1251300 1269500 1281190 1282150 1283360 1285010 1294880 1306970
            1307690 1315610 1317020 1323900 1330560 1334730 1335940 1345280
            1345890 1347970 1362560 1373550 1375900 1376200 1377700 346500
            539720 562360 636150 684680 811320 878180""".split())
        for path, digest in ((deep_lite.WORK, "a63a2ca23ceb1080820438f321f2f1225d084a25"),
                             (deep_lite.STATE, "ea7170df00ed96d52bbf18e5bb740f729a3fad16"),
                             (deep_lite.SOURCE_WORK, "f6de93c3a70a701032ee904683b12b2609f94a34")):
            self.assertEqual(subprocess.check_output(
                ["git", "-C", str(root), "hash-object", str(path)], text=True).strip(), digest)
        saved = deep_lite.state()
        saved_copy = copy.deepcopy(saved)
        frozen_work = deep_lite.load(deep_lite.WORK)
        source = deep_lite.load(deep_lite.SOURCE_WORK)
        self.assertEqual({row["appid"] for row in frozen_work["blocked"]}, expected)
        self.assertEqual(len(frozen_work["blocked"]), 44)
        self.assertEqual(frozen_work["items"], [])
        self.assertTrue(expected <= set(frozen_work["bundle_analysis_scope"]["private_appids"]))
        self.assertTrue(expected <= set(source["analysis_bundle_only_appids"]))
        latest = history.latest_definitive(saved)
        receipts = history._accepted_receipts(pin, deep_lite.sha256(saved))
        self.assertTrue(expected <= set(latest))
        self.assertEqual(sum(latest[a]["fit_status"] == "fit" for a in expected), 37)
        receipt_counts = {}
        for appid in expected:
            entry = latest[appid]
            commit = receipts[entry["item_id"]]
            receipt_counts[commit] = receipt_counts.get(commit, 0) + 1
        self.assertEqual(receipt_counts, {
            "c54ae8620989b8529ae6471c8d6a34edabce9829": 36,
            "8f10a420b158d4d3ed066440a7f8fbaebf88950e": 3,
            "162fbcc3e7e85bb8e6b169798d53ced6fc1abbaa": 3,
            "7080877fd6b5b8d039b28fd2979ef2a33cedb795": 1,
            "0ba6ef1f987457e8dadf2ae4e7220131fc4bf67b": 1,
        })
        proven = history.accepted_publication_index(saved, appids=expected)
        self.assertEqual(set(proven), expected)
        for appid, entry in proven.items():
            self.assertEqual({k:v for k,v in entry.items() if k != "acceptance_commit"},
                             latest[appid])
        self.assertEqual(saved, saved_copy)
        print("FROZEN_44_ORIGINAL_RECEIPTS_OK", len(proven), flush=True)



    def test_frozen_refresh_policy_census(self):
        """Actual current status-bound snapshot, not an estimated queue reduction."""
        import json
        import shutil
        import subprocess
        import sys
        import tempfile
        from pathlib import Path
        import progressive_pass1
        import build_site_status
        from build_dossier_v3_manual_work import build_projection, MANIFEST
        from bundle_member_analysis import live_members

        pin = "3197cff4a8fd27e6061e4f25fe1cd5206e34ec88"
        root = deep_lite.ROOT
        actual = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
        if actual != pin:
            with tempfile.TemporaryDirectory() as tmp:
                frozen = Path(tmp) / "frozen"
                subprocess.run(["git", "-C", str(root), "worktree", "add",
                                "--detach", str(frozen), pin], check=True)
                try:
                    for rel in ("scripts/deep_lite.py", "scripts/deep_lite_last_accepted.py",
                                "scripts/taste_steam_review_dossier_strict.py", "scripts/dossier_lean_canonical_dual.py",
                                "scripts/build_dossier_v3_manual_work.py", "scripts/dossier_review_category.py", "scripts/site_v3_statistics.py",
                                "scripts/dossier_v3_canonical.py", "scripts/dossier_v3_batch_transport.py",
                                "scripts/test_deep_lite_last_accepted.py", "config/deep_lite_contract.json",
                                "config/dossier_v3_canonical_contract.json"):
                        shutil.copyfile(root / rel, frozen / rel)
                    # Deep Lite now calls the companion pure observation reader.
                    # Overlay only its exact performance edit on the old module,
                    # retaining the Dec13 pin's 18h policy and history reader.
                    from test_jan1_publication_replay import (
                        BEFORE, AFTER, CONTINUITY_PAIRS, patch_exact,
                        verify_live_members_fixture, verify_continuity_fixture,
                    )
                    bundle = frozen / "scripts/bundle_member_analysis.py"
                    old_bundle = bundle.read_text(encoding="utf-8")
                    patched_bundle = patch_exact(
                        old_bundle, [(BEFORE, AFTER), *CONTINUITY_PAIRS], winter=True)
                    verify_live_members_fixture(old_bundle, patched_bundle)
                    verify_continuity_fixture(old_bundle, patched_bundle)
                    bundle.write_text(patched_bundle, encoding="utf-8")
                    subprocess.run([sys.executable, "scripts/test_deep_lite_last_accepted.py",
                                    "SaleEpisode.test_frozen_refresh_policy_census"],
                                   cwd=frozen, check=True)
                finally:
                    subprocess.run(["git", "-C", str(root), "worktree", "remove",
                                    "--force", str(frozen)], check=True)
            return
        status = deep_lite.load(root / "data/production/site/current_status.json")
        when = deep_lite.utc(status["generated_at_utc"])
        self.assertEqual(when.isoformat(), "2026-12-13T13:11:48+00:00")
        saved = deep_lite.state()
        saved_copy = copy.deepcopy(saved)
        source = deep_lite.load(deep_lite.SOURCE_WORK)
        old_work = deep_lite.expand_work(deep_lite.load(deep_lite.WORK))
        old_dossier = deep_lite.load(root / "data/production/pre_ai/dossier_v3_manual_work.json")
        old_metrics = status["processing_status"]["deep_lite_game_statistics"]
        old_holds = {x["appid"] for x in old_work["blocked"]}
        self.assertEqual((len(old_holds), len(old_work["items"]), old_dossier["work_count"]), (44, 0, 351))
        self.assertEqual((old_metrics["total_current_scope"], old_metrics["completed_count"],
                          old_metrics["remaining_count"], old_metrics["sale_unknown_count"]),
                         (1138, 743, 395, 44))

        # Verify the exact original profile's existing owner rating anchors
        # without an external profile request; only semantic comparison is
        # mocked, all original evidence and receipt checks remain real.
        previous = deep_lite.expand_work(history._committed_json(
            "31030cb5a0d4e4da0dbed834cfce32d33fbd1be7",
            "data/production/pre_ai/deep_lite_work.json"))
        self.assertEqual(previous["semantic_bindings"], source["semantic_bindings"])
        baseline = [a for a in previous["items"][0]["reference_anchors"]
                    if a["source"] == "historical_owner_rating"]
        self.assertTrue(baseline)
        with patch.object(deep_lite, "_baseline_anchors", return_value=baseline):
            new_work = deep_lite.build_work(source, saved, when)
        new_holds = {x["appid"] for x in new_work["blocked"]
                     if x["reason"] == "sale_episode_unknown"}
        new_ready = {x["appid"] for x in new_work["items"]}
        self.assertFalse(old_holds & (new_holds | new_ready))
        generation = progressive_pass1.semantic_generation()
        matches = deep_lite.accepted_current_index(source, saved, when,
                                                    current_generation=generation)
        latest = history.latest_definitive(saved)
        selected = {i["appid"]: (e, i) for e, i in matches.values()
                    if i["appid"] in old_holds and history.exact_game_item(deep_lite._lite_item(i))}
        self.assertEqual(set(selected), old_holds)
        for appid, (entry, item) in selected.items():
            self.assertEqual(entry, latest[appid])
            self.assertEqual(entry, saved_copy["entries"][entry["item_id"]])
            self.assertEqual(item["current_compatibility"]["assessment_profile_status"], "retained_bundle_history")
            self.assertNotIn("sale_episode_binding", item)
        self.assertEqual(saved, saved_copy)

        eligible = [i for i in source["items"] if i["work_mode"] == "normal_first_pass"]
        extra = deep_lite._current_v3_backfill(source, {i["work_id"] for i in eligible}, when)
        live = live_members(source["analysis_bundle_members"], when)
        game = build_site_status._game_statistics(source, matches, new_work, True,
                                                  eligible + extra, None, live)
        self.assertEqual(game["total_current_scope"], old_metrics["total_current_scope"])
        self.assertEqual(game["completed_count"] + game["remaining_count"], game["total_current_scope"])
        if os.environ.get("GITHUB_HEAD_REF") == "fix/site-visual-history-scaling-regression-20261215-01":
            self.assertEqual((game["completed_count"], game["remaining_count"], len(new_holds)),
                             (787, 351, 0))

        dossier = build_projection(root, now=when)
        old_ids = {i["appid"] for i in old_dossier["ordered_items"]}
        new_ids = {i["appid"] for i in dossier["ordered_items"]}
        removed = old_ids - new_ids
        private = set(json.loads((root / MANIFEST).read_text())["bundle_only_analysis_appids"])
        self.assertFalse(new_ids - old_ids)
        self.assertEqual(len(removed & private), dossier["counts"].get("historical_bundle_reuse", 0))
        self.assertEqual(len(removed - private), dossier["counts"].get("historical_ordinary_reuse", 0))
        self.assertTrue(all(i["reason"] == "refresh_required" for i in old_dossier["ordered_items"]
                            if i["appid"] in removed))
        print("REFRESH_POLICY_ACTUAL_CENSUS", json.dumps({
            "pin": pin, "clock": when.isoformat(),
            "old_dossier_ready": len(old_ids), "new_dossier_ready": len(new_ids),
            "dossier_removed_appids": sorted(removed),
            "old_deep_remaining": old_metrics["remaining_count"],
            "new_deep_remaining": game["remaining_count"],
            "new_deep_completed": game["completed_count"],
            "old_deep_holds": len(old_holds), "new_deep_holds": len(new_holds),
            "new_deep_ready": len(new_ready), "reused_old_holds": len(selected),
        }, sort_keys=True), flush=True)


if __name__=="__main__":
    unittest.main()
