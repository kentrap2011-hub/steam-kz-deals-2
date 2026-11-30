#!/usr/bin/env python3
"""Offline regression tests for inactive Dossier V3 one-pass intake."""
import json
from pathlib import Path
import tempfile
import unittest

import dossier_v3_isolated as v3


class IsolatedDossierV3Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="v3-isolated-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / v3.MARKER).write_text(v3.MARKER_VALUE, encoding="utf-8")
        (self.root / "incoming").mkdir()
        self.assignment = {
            "schema": v3.ASSIGNMENT_SCHEMA,
            "items": [{
                "appid": "499180",
                "title": "Braid, Anniversary Edition",
                "original_work_year": 2008,
                "target_edition_year": 2024,
                "identity_verified": True,
            }],
        }
        self.payload = {key: "" for key in json.loads(v3.SCHEMA_PATH.read_text(encoding="utf-8"))["required"]}
        self.payload.update({
            "title": "Braid, Anniversary Edition",
            "steam_appid": "499180",
            "original_work_year": 2008,
            "target_edition_year": 2024,
            "edition_scope": "Переиздание игры 2008 года, целевая версия 2024 года.",
            "game_concept": "Платформенная головоломка с обращением времени.",
            "gameplay_mechanics_and_feel": "Разные способы манипулирования временем.",
            "positives": "Некоторые игроки ценят необычную механику.",
            "negatives": "Некоторых утомляет повторное решение уже известных задач.",
            "progression_and_upgrades": "Постоянные характеристики персонажа не подтверждены.",
            "difficulty_and_accessibility": "Головоломки могут требовать нестандартного мышления.",
            "game_modes_and_coop": "Сетевой кооператив не установлен.",
            "structure_and_pacing": "Уровни тематически сгруппированы.",
            "length_variety_replay": "Время прохождения не установлено.",
            "technical_and_localization": "Нет оснований говорить о текущих массовых сбоях.",
            "conflicting_views": "Новичку интересно; знакомому с оригиналом часть знакома.",
            "additional_nuances_and_unknowns": "Точные бонусы издания требуют проверки.",
            "optional_source_links": "",
        })
        self.write_fixture()

    def write_fixture(self):
        (self.root / "assignment.json").write_text(
            json.dumps(self.assignment, ensure_ascii=False), encoding="utf-8"
        )
        (self.root / "incoming/App_499180.json").write_text(
            json.dumps(self.payload, ensure_ascii=False), encoding="utf-8"
        )

    def test_one_stage_ingest_and_lossless_deep_preview(self):
        self.payload["negatives"] += " | " + ("Очень подробное ограничение. " * 120)
        self.payload["gameplay_mechanics_and_feel"] += " Специфика." * 500
        self.write_fixture()
        receipt = v3.ingest_fixture(self.root, "499180")
        self.assertIn("not_canonical_Deep_ready", receipt["status"])
        preview = v3.deep_preview(self.root, "499180")
        self.assertTrue(preview["preview_only"])
        self.assertFalse(preview["normal_deep_eligible"])
        self.assertEqual(preview["raw_table"], self.payload)
        self.assertEqual(preview["source_table_sha256"], v3.sha256(self.payload))
        self.assertEqual(len(preview["negative_candidate_refs"]), 2)
        self.assertEqual(preview["negative_candidate_refs"][0]["kind"], "observation")
        self.assertEqual(preview["negative_candidate_refs"][1], {"kind": "conflict", "index": 0})
        self.assertTrue(any(row["statement"] == self.payload["negatives"] for row in preview["observations"]))
        self.assertEqual(preview["conflicts"][0]["statement"], self.payload["conflicting_views"])
        self.assertFalse(any("source_id" in row or "mention_count" in row for row in preview["observations"]))
        self.assertGreater(len(self.payload["negatives"]), 1200)

    def test_no_overwrite_repeated_ingest(self):
        v3.ingest_fixture(self.root, "499180")
        before = (self.root / "accepted/App_499180.json").read_bytes()
        with self.assertRaises(FileExistsError):
            v3.ingest_fixture(self.root, "499180")
        self.assertEqual(before, (self.root / "accepted/App_499180.json").read_bytes())

    def test_wrong_game_and_edition_fail_closed(self):
        for key, wrong in [
            ("steam_appid", "49520"),
            ("title", "Braid"),
            ("original_work_year", 2024),
            ("target_edition_year", 2008),
        ]:
            with self.subTest(key=key):
                original = self.payload[key]
                self.payload[key] = wrong
                self.write_fixture()
                with self.assertRaises(ValueError):
                    v3.ingest_fixture(self.root, "499180")
                self.assertFalse((self.root / "accepted/App_499180.json").exists())
                self.payload[key] = original

    def test_absent_or_extra_column_is_error(self):
        bad = dict(self.payload)
        bad.pop("progression_and_upgrades")
        with self.assertRaises(ValueError):
            v3.validate_table(bad)
        bad = dict(self.payload)
        bad["new_source_count"] = 40
        with self.assertRaises(ValueError):
            v3.validate_table(bad)

    def test_unresolved_identity_and_bool_year_rejected(self):
        self.payload["original_work_year"] = None
        self.write_fixture()
        with self.assertRaisesRegex(ValueError, "unresolved"):
            v3.ingest_fixture(self.root, "499180")
        self.payload["original_work_year"] = True
        with self.assertRaises(ValueError):
            v3.validate_table(self.payload)

    def test_unknown_optional_content_is_valid_and_not_forced(self):
        for field in ("positives", "negatives", "conflicting_views"):
            self.payload[field] = "не установлено"
        self.write_fixture()
        v3.ingest_fixture(self.root, "499180")
        preview = v3.deep_preview(self.root, "499180")
        self.assertEqual(preview["negative_candidate_refs"], [])
        self.assertEqual(preview["raw_table"]["negatives"], "не установлено")

    def test_receipt_digest_and_assignment_tamper_rejected(self):
        v3.ingest_fixture(self.root, "499180")
        accepted = self.root / "accepted/App_499180.json"
        doc = json.loads(accepted.read_text(encoding="utf-8"))
        doc["negatives"] = "Изменено после приёма."
        accepted.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "receipt/assignment/digest"):
            v3.deep_preview(self.root, "499180")

    def test_incoming_candidate_tamper_rejected_after_ingest(self):
        v3.ingest_fixture(self.root, "499180")
        self.payload["negatives"] = "Подменено в исходной заявке после записи."
        self.write_fixture()
        with self.assertRaisesRegex(ValueError, "receipt/assignment/digest"):
            v3.deep_preview(self.root, "499180")

    def test_symlink_cannot_escape_fixture(self):
        outside = self.root.parent / (self.root.name + "-outside.json")
        outside.write_text("{}", encoding="utf-8")
        self.addCleanup(outside.unlink, missing_ok=True)
        candidate = self.root / "incoming/App_499180.json"
        candidate.unlink()
        candidate.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "escapes"):
            v3.ingest_fixture(self.root, "499180")

    def test_assignment_tamper_rejected(self):
        v3.ingest_fixture(self.root, "499180")
        self.assignment["items"][0]["identity_verified"] = False
        self.write_fixture()
        with self.assertRaises(ValueError):
            v3.deep_preview(self.root, "499180")

    def test_unverified_fixture_identity_cannot_pass(self):
        self.assignment["items"][0]["identity_verified"] = False
        self.write_fixture()
        with self.assertRaisesRegex(ValueError, "not verified"):
            v3.ingest_fixture(self.root, "499180")

    def test_exact_fixture_marker_and_repo_guard(self):
        with self.assertRaisesRegex(ValueError, "overlap"):
            v3._fixture(v3.ROOT)
        (self.root / v3.MARKER).write_text("I authorise production", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "invalid isolated fixture"):
            v3.ingest_fixture(self.root, "499180")

    def test_duplicate_assignment_rejected(self):
        self.assignment["items"].append(dict(self.assignment["items"][0]))
        self.write_fixture()
        with self.assertRaisesRegex(ValueError, "duplicate AppID"):
            v3.ingest_fixture(self.root, "499180")

    def test_source_links_not_required_as_proof(self):
        self.payload["optional_source_links"] = ""
        self.write_fixture()
        preview = None
        v3.ingest_fixture(self.root, "499180")
        preview = v3.deep_preview(self.root, "499180")
        self.assertEqual(preview["raw_table"]["optional_source_links"], "")
        self.assertNotIn("web_evidence_contract_binding", preview)


if __name__ == "__main__":
    unittest.main()
