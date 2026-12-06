# Traditional Sri Lankan Porondam Expert System

A rule-based Expert System built with **Python (3.9)** and **Experta** (a CLIPS-inspired forward-chaining shell) for traditional Sri Lankan astrological matchmaking (*Porondam*).

## Demo Video

- Watch the walkthrough on YouTube: [Porondam Expert System Demo](https://youtu.be/rszBUNU0A3M) (https://youtu.be/rszBUNU0A3M)

## Project Structure

- `astrology.py` — Pure-Python sidereal Moon and birth-place calculation (Lahiri ayanamsha + `zoneinfo`) deriving Nakshatra, Pada, Rashi, Gana, Nadi, and Rajju from birth date, time, and place.
- `porondam_es.py` — Complete Expert System (Fact schemas, Knowledge Base, Experta forward-chaining Inference Engine, Conflict Resolution, Uncertainty Handling, `WHY`/`HOW` Explanation Facility, and CLI).
- `web_ui.py` — Web interface (standard library only): Consultation, Quick check, Knowledge base, Learning and ES qualities pages.
- `consultation.py` — Backward-chaining questioning starting with birth date/time/place and falling back to components and birth star when date/time is unknown, plus evidence confidence, why-not and what-if explanations.
- `knowledge.py` — Birth star (Nakshatra) table, learned-rule and case store (`knowledge_store.json`, created on first save), and rule induction. Verify the table against your course or astrology source before relying on it.
- `test_expert_features.py` — Tests for questioning, deduction, uncertainty and learning.
- `test_porondam.py` — Automated `unittest` suite covering Good Match, Missing Information, Partial Input, and Conflict Resolution override cases.
- `test_web_ui.py` — Tests for the web interface.
- `academic_report_skill.md` — Academic guide mapping the code to Expert Systems lecture concepts.
- `requirements.txt` — Python dependency specification (`experta==1.9.4`).
- `architecture.svg` / `architecture.png` — Architecture diagram.
- `script.md` — Demo video script with voice-over.
- `agent.md` — Project history and full source snapshot for rebuilding the app.

## Quick Start

Activate the virtual environment and run either the demo scenarios, interactive mode, or tests:

```bash
# Run built-in demo scenarios (A, B, and Conflict Resolution C)
.venv/bin/python porondam_es.py --demo

# Run interactive CLI (type 'why' or '?' at any prompt for WHY explanations)
.venv/bin/python porondam_es.py

# Run the web UI, then open http://127.0.0.1:8000
.venv/bin/python web_ui.py

# Run automated unit tests
.venv/bin/python -m unittest -v
```
