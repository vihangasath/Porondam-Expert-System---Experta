"""Unit tests for the Porondam web interface."""

import unittest

from web_ui import quick_script, render_page

VALID = {
    "boy_gana": "Deva",
    "girl_gana": "Manusha",
    "boy_nadi": "Mula",
    "girl_nadi": "Antya",
    "boy_rashi": "Cancer",
    "girl_rashi": "Scorpio",
}

VALID_BIRTH = {
    "boy_birth_date": "1992-04-12",
    "boy_birth_time": "05:30",
    "boy_birth_place": "Colombo",
    "girl_birth_date": "1998-05-14",
    "girl_birth_time": "08:30",
    "girl_birth_place": "Kandy",
}


class TestWebUi(unittest.TestCase):
    def test_empty_form_hides_components_and_has_no_result(self) -> None:
        page = render_page()
        for who in ("boy", "girl"):
            for attr in ("birth_date", "birth_time", "birth_place"):
                self.assertIn(f'name="{who}_{attr}"', page)
            self.assertIn(f'id="{who}_components" hidden', page)
            for key in ("gana", "nadi", "rashi", "rajju"):
                self.assertIn(f'name="{who}_{key}"', page)
        self.assertNotIn('id="result"', page)

    def test_birth_details_submission_computes_chart_without_manual_components(self) -> None:
        page = render_page(VALID_BIRTH)
        self.assertIn('id="result"', page)
        self.assertIn("Calculated birth chart details", page)
        self.assertIn("Ashlesha", page)
        self.assertIn("Jyeshtha", page)
        self.assertIn('id="boy_components" hidden', page)
        self.assertIn('id="girl_components" hidden', page)

    def test_place_without_date_or_time_reveals_components_for_that_person(self) -> None:
        page = render_page({
            "boy_birth_place": "Colombo",
            "girl_birth_date": "1998-05-14",
            "girl_birth_time": "08:30",
            "girl_birth_place": "Kandy",
        })
        self.assertIn('class="error"', page)
        self.assertIn('id="boy_components">', page)
        self.assertNotIn('id="boy_components" hidden', page)
        self.assertIn('id="girl_components" hidden', page)

    def test_submission_shows_result_and_keeps_selections(self) -> None:
        page = render_page(VALID)
        self.assertIn("HIGHLY RECOMMENDED", page)
        self.assertIn("Score: 50 / 60", page)
        self.assertIn('<option value="Scorpio" selected>', page)

    def test_invalid_input_shows_escaped_error(self) -> None:
        page = render_page({**VALID, "boy_gana": "<script>"})
        self.assertIn('class="error"', page)
        self.assertNotIn("<script>", page)
        self.assertNotIn('class="result"', page)

    def test_quick_script_contains_toggle_helpers(self) -> None:
        js = quick_script()
        self.assertIn("revealIfPlaceOnly", js)
        self.assertIn("fillFromNakshatra", js)


if __name__ == "__main__":
    unittest.main()
