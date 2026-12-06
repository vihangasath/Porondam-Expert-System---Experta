"""Tests for backward chaining, deduction, uncertainty and learning."""

import tempfile
import unittest
from collections import Counter
from pathlib import Path

from astrology import calculate_birth_profile, resolve_place
from consultation import UNKNOWN, consult, evidence_confidence, what_if
from knowledge import NAKSHATRAS, KnowledgeStore
from porondam_es import run_porondam_analysis
from web_ui import (
    apply_learning_action,
    render_consultation,
    render_knowledge,
    render_learning,
    render_page,
    render_qualities,
)

CORE = dict(boy_gana="Deva", girl_gana="Deva", boy_nadi="Mula", girl_nadi="Antya")


class TestConsultation(unittest.TestCase):
    def test_first_question_and_goal_chain(self) -> None:
        question = consult({}).question
        self.assertEqual(question.key, "boy_birth_place")
        self.assertIn("Gana", question.goal_chain[1])
        self.assertIn("birth place, date, and time", question.goal_chain[-1])

    def test_birth_details_derive_all_components_without_extra_questions(self) -> None:
        state = consult({
            "boy_birth_place": "Colombo",
            "boy_birth_date": "1992-04-12",
            "boy_birth_time": "05:30",
        })
        self.assertEqual(state.birth_profiles["boy"].nakshatra, "Ashlesha")
        self.assertEqual(state.birth_profiles["boy"].rashi, "Cancer")
        self.assertEqual(state.facts["boy_gana"], "Rakshasa")
        self.assertEqual(state.facts["boy_nadi"], "Antya")
        self.assertEqual(state.facts["boy_rashi"], "Cancer")
        self.assertEqual(state.facts["boy_rajju"], "Pada")
        self.assertEqual(state.sources["boy_rashi"], "deduced")
        # Boy is completely resolved; consultation moves straight to girl's birth place.
        self.assertEqual(state.question.key, "girl_birth_place")

    def test_place_known_but_date_unknown_falls_back_to_components(self) -> None:
        state = consult({
            "boy_birth_place": "Colombo",
            "boy_birth_date": UNKNOWN,
        })
        # Birth time is not asked once date is unknown; falls back to boy_gana.
        self.assertEqual(state.question.key, "boy_gana")

    def test_unknown_attribute_leads_to_nakshatra_then_deduction(self) -> None:
        state = consult({"boy_gana": UNKNOWN})
        self.assertEqual(state.question.key, "boy_nakshatra")
        state = consult({"boy_gana": UNKNOWN, "boy_nakshatra": "Ashwini"})
        self.assertEqual(state.facts["boy_gana"], "Deva")
        self.assertEqual(state.sources["boy_gana"], "deduced")
        # Nadi and Rajju follow from the star; girl starts with birth details.
        self.assertEqual(state.question.key, "girl_birth_place")

    def test_birth_confidence_propagates_to_derived_facts(self) -> None:
        state = consult(
            {
                "boy_birth_place": "Colombo",
                "boy_birth_date": "1992-04-12",
                "boy_birth_time": "05:30",
                "girl_birth_place": "Kandy",
                "girl_birth_date": "1998-05-14",
                "girl_birth_time": "08:30",
            },
            {"boy_birth_time": "0.5"},
        )
        self.assertTrue(state.finished)
        rows = evidence_confidence(state.facts, state.confidence)
        self.assertTrue(all(r["confidence"] == 0.5 for r in rows))

    def test_partner_question_skipped_when_porondam_cannot_be_evaluated(self) -> None:
        answers = {
            "boy_gana": "Deva", "girl_gana": "Deva",
            "boy_nadi": "Adi", "girl_nadi": "Antya",
            "boy_rashi": UNKNOWN,
        }
        self.assertEqual(consult(answers).question.key, "boy_rajju")

    def test_all_unknown_finishes_with_insufficient_information(self) -> None:
        answers = {}
        for _ in range(20):
            state = consult(answers)
            if state.finished:
                break
            answers[state.question.key] = UNKNOWN
        self.assertTrue(state.finished)
        report = run_porondam_analysis(**state.facts, allow_incomplete=True)
        self.assertIn("INSUFFICIENT", report.verdict)

    def test_contradiction_is_reported(self) -> None:
        state = consult({"boy_gana": "Rakshasa", "boy_nakshatra": "Ashwini"})
        self.assertEqual(state.facts["boy_gana"], "Rakshasa")
        self.assertEqual(len(state.warnings), 1)

    def test_invalid_answer_rejected(self) -> None:
        with self.assertRaises(ValueError):
            consult({"boy_gana": "<script>"})

    def test_confidence_uses_weakest_fact(self) -> None:
        state = consult(
            {"boy_gana": "Deva", "girl_gana": "Deva"}, {"boy_gana": "0.5", "girl_gana": "0.8"}
        )
        rows = evidence_confidence(state.facts, state.confidence)
        self.assertEqual(rows[0]["confidence"], 0.5)
        self.assertEqual(rows[1]["confidence"], 0.0)

    def test_nakshatra_table_is_balanced(self) -> None:
        self.assertEqual(len(NAKSHATRAS), 27)
        for column in (1, 2):
            counts = Counter(v[column] for v in NAKSHATRAS.values())
            self.assertEqual(sorted(counts.values()), [9, 9, 9])


class TestInference(unittest.TestCase):
    def test_unknown_nadi_prevents_unreserved_high_verdict(self) -> None:
        report = run_porondam_analysis(
            boy_gana="Deva", girl_gana="Deva", boy_rashi="Aries", girl_rashi="Leo",
            allow_incomplete=True,
        )
        self.assertTrue(report.verdict.startswith("PROVISIONAL"))

    def test_firing_log_and_working_memory_are_recorded(self) -> None:
        report = run_porondam_analysis(**CORE)
        self.assertEqual(report.firing_log[0]["rule"], "evaluate_gana")
        self.assertEqual(report.firing_log[-1]["rule"], "final_recommendation")
        self.assertTrue(any(f.startswith("MatchInput(") for f in report.working_memory))

    def test_what_if_covers_every_value(self) -> None:
        report = run_porondam_analysis(**CORE)
        scenarios = {s["porondam"]: s for s in what_if(report.facts)}
        self.assertEqual(scenarios["Rashi"]["total"], 144)
        self.assertEqual(scenarios["Rajju"]["total"], 25)

    def test_what_if_keeps_a_value_known_for_one_partner(self) -> None:
        page = render_page({**CORE, "boy_rajju": "Pada"})
        self.assertIn("Across all 5 possible values", page)


class TestLearning(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = KnowledgeStore(Path(folder.name) / "store.json")

    def test_added_rule_changes_inference_and_can_be_turned_off(self) -> None:
        rule = self.store.add_rule(
            "Same Deva", {"boy_gana": "Deva", "girl_gana": "Deva"}, "dosha", "Test reason"
        )
        report = run_porondam_analysis(**CORE, custom_rules=self.store.rules())
        self.assertIn("Same Deva Dosha", report.doshas[0])
        self.assertIn(rule["id"], [f["rule"] for f in report.firing_log])
        self.store.toggle_rule(rule["id"])
        self.assertEqual(
            run_porondam_analysis(**CORE, custom_rules=self.store.rules()).doshas, []
        )

    def test_score_adjustment_is_clamped(self) -> None:
        self.store.add_rule("Bonus", {"boy_gana": "Deva"}, "adjust", "Reason", 20)
        report = run_porondam_analysis(**CORE, custom_rules=self.store.rules())
        self.assertEqual(report.earned_score, report.max_score)

    def test_nadi_condition_treats_mula_as_adi(self) -> None:
        self.store.add_rule("Adi note", {"boy_nadi": "Adi"}, "advice", "Check it")
        report = run_porondam_analysis(**CORE, custom_rules=self.store.rules())
        self.assertEqual(report.advice, ["Adi note: Check it"])

    def test_invalid_rules_are_rejected(self) -> None:
        for bad in ({}, {"boy_gana": "Xyz"}, {"other": "Deva"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.store.add_rule("n", bad, "advice", "r")
        with self.assertRaises(ValueError):
            self.store.add_rule("n", {"boy_gana": "Deva"}, "adjust", "r", 99)

    def test_rule_induced_from_cases_after_approval(self) -> None:
        facts = dict(boy_gana="Rakshasa", girl_gana="Deva")
        for _ in range(2):
            self.store.add_case(facts, "HIGH")
        self.assertEqual(self.store.suggest_rules(), [])
        self.store.add_case(facts, "HIGH")
        suggestion = self.store.suggest_rules()[0]
        self.assertEqual(suggestion["points"], 10)
        self.assertEqual(self.store.rules(), [])
        apply_learning_action("/learn/approve", {"name": suggestion["name"]}, self.store)
        self.assertEqual(len(self.store.rules()), 1)
        self.assertEqual(self.store.suggest_rules(), [])

    def test_damaged_store_is_not_overwritten(self) -> None:
        self.store.path.write_text("not json", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.store.add_rule("n", {"boy_gana": "Deva"}, "advice", "r")
        self.assertEqual(self.store.path.read_text(encoding="utf-8"), "not json")

    def test_pages_render_and_escape_rule_text(self) -> None:
        apply_learning_action("/learn/rule", {
            "name": "<script>", "field0": "boy_gana", "value0": "gana:Deva",
            "effect": "advice", "note": "<b>x</b>",
        }, self.store)
        for page in (render_learning(self.store), render_knowledge(self.store)):
            self.assertNotIn("<script>", page)
            self.assertIn("&lt;script&gt;", page)
        self.assertIn("backward chaining", render_qualities())

    def test_mismatched_condition_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            apply_learning_action("/learn/rule", {
                "name": "n", "field0": "boy_gana", "value0": "nadi:Adi",
                "effect": "advice", "note": "r",
            }, self.store)

    def test_consultation_page_walks_forward_and_back(self) -> None:
        first = render_consultation(store=self.store)
        self.assertIn("Where was the boy born?", first)
        second = render_consultation(
            {"asked": "boy_birth_place", "action": "unknown"}, self.store
        )
        self.assertIn("What is the boy&#x27;s Gana?", second)
        third = render_consultation(
            {
                "order": "boy_birth_place",
                "a_boy_birth_place": "unknown",
                "asked": "boy_gana",
                "action": "unknown",
            },
            self.store,
        )
        self.assertIn("birth star", third)
        back = render_consultation(
            {"order": "boy_birth_place", "a_boy_birth_place": "unknown", "action": "back"},
            self.store,
        )
        self.assertIn("Where was the boy born?", back)


class TestAstrology(unittest.TestCase):
    def test_historical_sri_lanka_timezone_handled(self) -> None:
        # In 1998 Sri Lanka observed UTC+06:00; in 2020 it observed UTC+05:30.
        p1998 = calculate_birth_profile("1998-05-14", "08:30", "Kandy")
        self.assertEqual(p1998.utc_iso, "1998-05-14 02:30 UTC")
        p2020 = calculate_birth_profile("2020-05-14", "08:30", "Kandy")
        self.assertEqual(p2020.utc_iso, "2020-05-14 03:00 UTC")

    def test_custom_timezone_and_utc_offset_place_supported(self) -> None:
        self.assertEqual(resolve_place("Panadura, Asia/Colombo").timezone_name, "Asia/Colombo")
        self.assertEqual(resolve_place("Weligama, UTC+05:30").timezone_name, "UTC+05:30")

    def test_invalid_birth_inputs_rejected(self) -> None:
        with self.assertRaises(ValueError):
            calculate_birth_profile("1998-99-14", "08:30", "Colombo")
        with self.assertRaises(ValueError):
            calculate_birth_profile("1998-05-14", "25:99", "Colombo")
        with self.assertRaises(ValueError):
            calculate_birth_profile("1998-05-14", "08:30", "Atlantis")


if __name__ == "__main__":
    unittest.main()
