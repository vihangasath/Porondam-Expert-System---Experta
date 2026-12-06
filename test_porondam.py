"""Unit tests for the Traditional Sri Lankan Porondam Expert System."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from porondam_es import (
    WHY_EXPLANATIONS,
    main,
    run_porondam_analysis,
)


class TestPorondamExpertSystem(unittest.TestCase):
    """Verify forward chaining, uncertainty, missing info, and conflict resolution."""

    def test_scenario_a_good_match(self) -> None:
        report = run_porondam_analysis(
            boy_gana="Deva",
            girl_gana="Manusha",
            boy_nadi="Mula",
            girl_nadi="Antya",
            boy_rashi="Cancer",
            girl_rashi="Scorpio",
        )
        self.assertEqual(report.earned_score, 50)
        self.assertEqual(report.max_score, 60)
        self.assertAlmostEqual(report.certainty_percentage, 83.3333, places=2)
        self.assertIn("HIGHLY RECOMMENDED", report.verdict)
        self.assertFalse(report.conflict_applied)
        self.assertEqual(report.doshas, [])

    def test_scenario_b_missing_rashi_and_conflicts(self) -> None:
        report = run_porondam_analysis(
            boy_gana="Rakshasa",
            girl_gana="Deva",
            boy_nadi="Mula",
            girl_nadi="Mula",
        )
        self.assertEqual(report.earned_score, 10)
        self.assertEqual(report.max_score, 60)
        self.assertAlmostEqual(report.certainty_percentage, 16.6667, places=2)
        self.assertIn("NOT RECOMMENDED", report.verdict)
        self.assertTrue(any("Rashi Porondam Skipped" in e for e in report.explanations))
        self.assertEqual(len(report.doshas), 1)
        self.assertIn("Nadi Dosha", report.doshas[0])

    def test_partial_rashi_treated_as_incomplete(self) -> None:
        report = run_porondam_analysis(
            boy_gana="Deva",
            girl_gana="Deva",
            boy_nadi="Mula",
            girl_nadi="Madhya",
            boy_rashi="Cancer",
            girl_rashi="",
        )
        # 20 (Gana) + 20 (Nadi) + 10 (missing Rashi heuristic) = 50 / 60
        self.assertEqual(report.earned_score, 50)
        self.assertEqual(report.max_score, 60)
        self.assertAlmostEqual(report.certainty_percentage, 83.3333, places=2)
        self.assertTrue(any("Rashi Porondam Skipped" in e for e in report.explanations))

    def test_conflict_resolution_single_critical_dosha_caps_high_score(self) -> None:
        # Gana=20 + Nadi=0 (Dosha) + Rashi=20 + Rajju=20 => 60/80 = 75.0%
        # Without conflict resolution this would be HIGHLY RECOMMENDED;
        # Nadi Dosha conflict rule must cap it to CONDITIONAL MATCH.
        report = run_porondam_analysis(
            boy_gana="Deva",
            girl_gana="Deva",
            boy_nadi="Madhya",
            girl_nadi="Madhya",
            boy_rashi="Aries",
            girl_rashi="Leo",
            boy_rajju="Kantha",
            girl_rajju="Pada",
        )
        self.assertAlmostEqual(report.certainty_percentage, 75.0, places=2)
        self.assertTrue(report.conflict_applied)
        self.assertIn("CONDITIONAL MATCH", report.verdict)

    def test_conflict_resolution_multiple_critical_doshas_overrides_to_not_recommended(self) -> None:
        # Gana=20 + Nadi=0 (Dosha) + Rashi=20 + Rajju=0 (Dosha) => 40/80 = 50.0%
        # Multiple critical Doshas force NOT RECOMMENDED despite 50% score.
        report = run_porondam_analysis(
            boy_gana="Manusha",
            girl_gana="Manusha",
            boy_nadi="Antya",
            girl_nadi="Antya",
            boy_rashi="Taurus",
            girl_rashi="Virgo",
            boy_rajju="Shira",
            girl_rajju="Shira",
        )
        self.assertAlmostEqual(report.certainty_percentage, 50.0, places=2)
        self.assertTrue(report.conflict_applied)
        self.assertEqual(len(report.doshas), 2)
        self.assertIn("NOT RECOMMENDED", report.verdict)

    def test_nadi_mula_and_adi_normalized_as_equivalent(self) -> None:
        report = run_porondam_analysis(
            boy_gana="Deva",
            girl_gana="Deva",
            boy_nadi="Mula",
            girl_nadi="Adi",
            boy_rashi="Aries",
            girl_rashi="Leo",
        )
        self.assertEqual(len(report.doshas), 1)
        self.assertIn("Nadi Dosha", report.doshas[0])

    def test_missing_rashi_does_not_reach_full_marks(self) -> None:
        base = dict(boy_gana="Deva", girl_gana="Manusha",
                    boy_nadi="Mula", girl_nadi="Antya")
        missing = run_porondam_analysis(**base)
        matched = run_porondam_analysis(**base, boy_rashi="Aries", girl_rashi="Leo")
        self.assertAlmostEqual(missing.certainty_percentage, 66.6667, places=2)
        self.assertLess(missing.certainty_percentage, matched.certainty_percentage)

    def test_invalid_values_are_rejected(self) -> None:
        valid = dict(boy_gana="Deva", girl_gana="Deva",
                     boy_nadi="Mula", girl_nadi="Antya")
        bad_inputs = (
            {"boy_gana": "abc"},
            {"girl_nadi": ""},
            {"girl_gana": None},
            {"boy_rashi": "Xyz", "girl_rashi": "Leo"},
            {"boy_rajju": "Xyz"},
        )
        for bad in bad_inputs:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                run_porondam_analysis(**{**valid, **bad})

    def test_values_are_case_and_whitespace_insensitive(self) -> None:
        report = run_porondam_analysis(
            boy_gana=" deva ", girl_gana="DEVA",
            boy_nadi="mula", girl_nadi="antya",
        )
        self.assertEqual(report.earned_score, 50)

    def test_incomplete_rajju_is_reported_and_not_scored(self) -> None:
        for extra in ({}, {"boy_rajju": "Pada"}):
            with self.subTest(extra=extra):
                report = run_porondam_analysis(
                    boy_gana="Deva", girl_gana="Deva",
                    boy_nadi="Mula", girl_nadi="Antya", **extra,
                )
                self.assertEqual(report.max_score, 60)
                self.assertTrue(
                    any("Rajju Porondam Not Evaluated" in e for e in report.explanations)
                )

    def test_cli_exits_cleanly_when_input_ends_early(self) -> None:
        for error in (EOFError, KeyboardInterrupt):
            with self.subTest(error=error.__name__), \
                    patch("sys.argv", ["porondam_es.py"]), \
                    patch("builtins.input", side_effect=error), \
                    redirect_stdout(io.StringIO()) as out, \
                    self.assertRaises(SystemExit) as ctx:
                main()
            self.assertEqual(ctx.exception.code, 1)
            self.assertIn("No report generated", out.getvalue())

    def test_why_explanations_exist_for_all_inputs(self) -> None:
        for key in ("gana", "nadi", "rashi", "rajju", "birth_place", "birth_date", "birth_time", "nakshatra"):
            self.assertIn(key, WHY_EXPLANATIONS)
            self.assertTrue(len(WHY_EXPLANATIONS[key]) > 20)

    def test_birth_details_derive_full_analysis_and_mixed_fallback(self) -> None:
        report = run_porondam_analysis(
            boy_birth_date="1992-04-12",
            boy_birth_time="05:30",
            boy_birth_place="Colombo",
            girl_birth_date="1998-05-14",
            girl_birth_time="08:30",
            girl_birth_place="Kandy",
        )
        self.assertEqual(report.birth_profiles["boy"].nakshatra, "Ashlesha")
        self.assertEqual(report.birth_profiles["girl"].nakshatra, "Jyeshtha")
        self.assertEqual(report.max_score, 80)

        mixed = run_porondam_analysis(
            boy_birth_date="1992-04-12",
            boy_birth_time="05:30",
            boy_birth_place="Colombo",
            girl_gana="Deva",
            girl_nadi="Madhya",
            girl_rashi="Cancer",
            girl_rajju="Kantha",
        )
        self.assertIn("boy", mixed.birth_profiles)
        self.assertNotIn("girl", mixed.birth_profiles)
        self.assertEqual(mixed.facts["boy_gana"], "Rakshasa")
        self.assertEqual(mixed.facts["girl_gana"], "Deva")

    def test_cli_uses_birth_details_and_falls_back_when_date_unknown(self) -> None:
        answers = iter([
            "Colombo", "1992-04-12", "05:30",  # boy: full birth details -> no components asked
            "Kandy", "",                       # girl: place only, date unknown -> falls back
            "Deva", "Madhya", "Cancer", "Kantha",
        ])
        with patch("sys.argv", ["porondam_es.py"]), \
                patch("builtins.input", side_effect=lambda _prompt: next(answers)), \
                redirect_stdout(io.StringIO()) as out:
            main()
        output = out.getvalue()
        self.assertIn("Derived from birth chart", output)
        self.assertIn("asking the Porondam components instead", output)
        self.assertIn("Verdict:", output)


if __name__ == "__main__":
    unittest.main()
