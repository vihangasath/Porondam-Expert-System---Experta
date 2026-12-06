# agent.md: Porondam Expert System

Handover file for a person or a coding agent. It records the work done on this project and holds a full copy of the text source files, so the app can be rebuilt from this file alone. Snapshot date: 1 December 2026.

## 1. How to rebuild the app from this file

Requirements: Python 3.9 (the version used and tested; `experta==1.9.4` is the engine).

1. Put `agent.md` in a new, empty folder.
2. Save this as `rebuild.py` in the same folder:

```python
import re
from pathlib import Path

text = Path("agent.md").read_text(encoding="utf-8")
pattern = r"^<!-- FILE: ([\w.]+) -->\n~~~~~~\w*\n(.*?)^~~~~~~$"
for name, content in re.findall(pattern, text, re.M | re.S):
    target = Path(name)
    if target.exists():
        print("kept existing", name)
        continue
    target.write_text(content, encoding="utf-8")
    print("wrote", name)
```

3. Run these commands one after another:

```bash
python3.9 rebuild.py
```

```bash
python3.9 -m venv .venv
```

```bash
.venv/bin/python -m pip install -r requirements.txt
```

```bash
.venv/bin/python -m unittest -v
```

```bash
.venv/bin/python web_ui.py
```

Expected: 36 tests pass, and the app is at http://127.0.0.1:8000. Installed packages at snapshot time: `experta 1.9.4`, `frozendict 1.2`, `schema 0.6.7`.

4. Optional, macOS only, to recreate the PNG diagram:

```bash
sips -s format png architecture.svg --out architecture.png
```

**For a coding agent:** extract the files with the script instead of retyping them, then run the tests. Treat the embedded code as the source of truth. If you change code, update this file too.

### Not included in this file

| Item | Why | What to do |
|---|---|---|
| `Sri Lankan Expert Systems.pdf` | Binary file: export of the early planning chat | Keep a copy separately. Not needed to run the app |
| `architecture.png` | Binary image | Recreate from the SVG (step 4) |
| `.venv/` | Environment | Recreate (step 3) |
| `knowledge_store.json`, `demo_store.json` | Learned rules and cases saved at run time | Back up separately if you want to keep them |
| Lecture notes | Not in the project folder | Add your own copy if writing the report |

## 2. Project summary

- **Topic:** rule-based expert system for traditional Sri Lankan Porondam (astrological matchmaking).
- **Task type:** analysis / classification.
- **Stack:** Python 3.9, Experta (forward chaining, Rete), standard-library web server.
- **Scope:** four Porondams: Gana, Nadi, Rashi, Rajju (20 points each).

## 3. History of the work

### 3.1 Starting point

The planning chat (the PDF) chose the Porondam topic and Experta. Before this work the folder already had the engine and command line interface (`porondam_es.py`), a single-page web form (`web_ui.py`), tests for both (15 passing), a README, the report guide and requirements.

### 3.2 Concepts discussed

Characteristics of expert systems: high performance, domain specificity, knowledge-based, knowledge separate from reasoning, symbolic reasoning, explanation, uncertainty handling, consistency, understandability, fast response, flexibility. Components: knowledge base, inference engine, user interface, explanation facility, knowledge acquisition.

Can a system ask questions, deduce, make new rules and get new data like a human expert? Yes, to a degree: questioning through backward chaining, deduction through the inference engine, new rules through acquisition or induction with expert approval, new data from users and other sources. It still lacks common sense, intuition, awareness of its limits, creativity and responsibility, so it supports experts more than it replaces them.

### 3.3 Goal set by the user

Show all the expert system qualities in the project and make the UI able to display them.

### 3.4 What was built

| Area | Change |
|---|---|
| `porondam_es.py` | New rules for missing Gana and Nadi, provisional and insufficient-information verdicts, learned rules compiled into Experta rules, score clamping, firing log, working memory snapshot, optional `allow_incomplete` and `custom_rules` |
| `consultation.py` (new) | Backward-chaining questioner, deduction from the birth star, contradiction warnings, evidence confidence, why-not, what-if, next steps |
| `knowledge.py` (new) | 27 Nakshatra table, rule and case store, rule induction |
| `web_ui.py` | Five pages: Consultation, Quick check, Knowledge base, Learning, ES qualities; local-host and origin checks |
| `test_expert_features.py` (new) | Tests for the new features |
| Documents | README and report guide updated; architecture diagram and demo script created |

### 3.5 Later steps

1. Updated `academic_report_skill.md` with the new features and limitations.
2. Ran the app on port 8001 because an older copy held port 8000, then stopped the old copy on request.
3. Created the architecture diagram (`architecture.svg`, `architecture.png`).
4. Created the demo video script (`script.md`), about 8 minutes with voice-over.
5. Fixed a bug found while checking the demo: what-if ignored a value known for only one partner. Added a test (36 passing).
6. Created this file.

## 4. Architecture

Diagram files: `architecture.svg` (source below) and `architecture.png`.

```
User / Domain expert
          |
  User Interface (web_ui.py)            CLI (porondam_es.py) -> engine
    |-- Consultation (consultation.py): backward chaining, questions
    |-- Inference Engine (porondam_es.py): forward chaining <-> Working Memory
    |-- Knowledge Acquisition (knowledge.py): rules, cases, induction
          |
  Knowledge Base: birth star facts (knowledge.py), built-in rules (porondam_es.py),
                  learned rules and cases (knowledge_store.json)
```

## 5. Behaviour specification

| Topic | Behaviour |
|---|---|
| Gana | Same 20; Deva with Manusha 10; otherwise 0 |
| Nadi | Different 20; same 0 and Nadi Dosha; Mula equals Adi |
| Rashi | Same element 20; Fire/Air or Earth/Water 12; otherwise 5 |
| Rajju | Different 20; same 0 and Rajju Dosha |
| Missing data | Gana and Rashi: neutral 10/20. Nadi and Rajju: excluded with a warning |
| Verdict | 75% or more high; 50% or more average; otherwise not recommended |
| Conflict resolution | Two or more Doshas at 50% or more: not recommended. Otherwise a Dosha at 75% or more: conditional |
| Special verdicts | Unknown Nadi turns high into provisional; nothing evaluable gives insufficient information |
| Salience | Evaluation 30 to 15, learned 10, collectors 5, conflict -5, final -10 |
| Questioning | Fixed goal order Gana, Nadi, Rashi, Rajju; unknown value leads to the birth star; partner question skipped if the Porondam cannot be evaluated |
| Evidence confidence | Certain 1.0, Fairly sure 0.8, Unsure 0.5; minimum of the pair, 0 if missing; averaged |
| Learned rules | 1 to 4 conditions; adjust score (-20 to 20), raise Dosha, or advise |
| Induction | At least 3 cases sharing a value pair, 80% disagreeing in one direction, proposes +10 or -10; human approval required |

## 6. Running and demonstrating

| Purpose | Command |
|---|---|
| Web app | `.venv/bin/python web_ui.py` (options `--port`, `--store`) |
| Command line | `.venv/bin/python porondam_es.py` |
| Built-in scenarios | `.venv/bin/python porondam_es.py --demo` |
| Demo recording | `.venv/bin/python web_ui.py --port 8002 --store demo_store.json` |

The full demo, with inputs, voice-over and expected results, is in `script.md` (included below).

## 7. Open items and limitations

- Verify the Nakshatra table against a source you can cite; it was written from the assistant's own knowledge.
- Backward chaining is a small Python question selector, not an Experta feature. Describe the system as a hybrid.
- Learning is simple rule induction, not a trained machine learning model.
- Neither percentage is a probability.
- Four of the twenty traditional Porondams are modelled. The system supports an astrologer and does not replace one.
- The whole demo script was not clicked through in the browser; its results were checked by calling the code. Do a practice run.
- If the work is individual, change "our system" to "my system" in the script.
- The web server is for local use and has no user accounts.

## 8. File snapshots

| File | Lines | SHA-256 (first 16) |
|---|---|---|
| `requirements.txt` | 2 | `d3f4c813acd1c8f2` |
| `porondam_es.py` | 794 | `c1d15885071b8ec9` |
| `consultation.py` | 215 | `e4273d83daa65b33` |
| `knowledge.py` | 301 | `2e0fc1b75d09a616` |
| `web_ui.py` | 774 | `f74f2965823e9097` |
| `test_porondam.py` | 171 | `3a73efb1714fc502` |
| `test_web_ui.py` | 39 | `36a22dd9f6a26f74` |
| `test_expert_features.py` | 191 | `c3b4364d8bfc61dd` |
| `README.md` | 36 | `49f17c6b54fa0a08` |
| `academic_report_skill.md` | 63 | `03d65225fcac466d` |
| `script.md` | 189 | `a22d68a28761b21e` |
| `architecture.svg` | 77 | `26710cde282c6ab4` |

### requirements.txt

<!-- FILE: requirements.txt -->
~~~~~~text
# Python 3.9 recommended for experta==1.9.4 compatibility
experta==1.9.4
~~~~~~

### porondam_es.py

<!-- FILE: porondam_es.py -->
~~~~~~python
"""Traditional Sri Lankan Porondam (Astrological Matchmaking) Expert System.

Implemented using Experta (CLIPS-inspired Python forward-chaining shell)
to demonstrate core Expert System architecture:
  1. Fact Schema & Working Memory (MatchInput, PorondamResult, CriticalDosha)
  2. Knowledge Base (IF-THEN domain rules for Sri Lankan Porondam matching)
  3. Inference Engine (Forward chaining via Rete + Salience conflict resolution)
  4. Handling Incomplete Information (NOT(...) heuristic fallback rules)
  5. Uncertainty Handling (Certainty Factor % & graded verdicts)
  6. Explanation Facility (WHY questions during input + HOW trace in report)
"""

import argparse
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

from experta import DefFacts, Fact, KnowledgeEngine, L, MATCH, NOT, Rule, W


# ==============================================================================
# 1. FACT SCHEMA (Working Memory Templates)
# ==============================================================================
class MatchInput(Fact):
    """Input facts representing the couple's astrological attributes."""
    pass


class EvaluationControl(Fact):
    """Control fact driving the multi-phase forward-chaining lifecycle."""
    pass


class PorondamResult(Fact):
    """Intermediate fact asserted by each Porondam rule into Working Memory."""
    pass


class CriticalDosha(Fact):
    """Conflict-triggering fact asserted when a severe astrological clash occurs."""
    pass


class ConflictOverride(Fact):
    """Fact asserted by the Conflict Resolution layer when Doshas override score."""
    pass


# ==============================================================================
# 2. DOMAIN METADATA & EXPLANATION FACILITY ("WHY" KNOWLEDGE)
# ==============================================================================
WHY_EXPLANATIONS: Dict[str, str] = {
    "gana": (
        "Gana Porondam evaluates temperament & personality harmony "
        "(Deva = divine/calm, Manusha = human/balanced, Rakshasa = fierce/assertive). "
        "A Deva-Rakshasa mismatch causes severe interpersonal conflict."
    ),
    "nadi": (
        "Nadi Porondam checks physiological/genetic compatibility across three energy "
        "channels (Mula/Adi, Madhya, Antya). Matching the same Nadi triggers 'Nadi Dosha', "
        "traditionally considered a critical health risk for offspring."
    ),
    "rashi": (
        "Rashi Porondam evaluates Moon-sign (Zodiac) elemental harmony "
        "(Fire, Earth, Air, Water). If unknown, the system applies a neutral heuristic "
        "rather than failing."
    ),
    "rajju": (
        "Rajju Porondam (optional) assesses marital longevity and protection "
        "(Shira/Head, Kantha/Neck, Udara/Stomach, Kati/Thigh, Pada/Foot). "
        "Sharing the same Rajju triggers 'Rajju Dosha', a critical conflict override."
    ),
}

VALID_GANAS = ("Deva", "Manusha", "Rakshasa")
VALID_NADIS = ("Mula", "Adi", "Madhya", "Antya")
VALID_RAJJUS = ("Shira", "Kantha", "Udara", "Kati", "Pada")

RASHI_ELEMENTS: Dict[str, str] = {
    "Aries": "Fire",
    "Leo": "Fire",
    "Sagittarius": "Fire",
    "Taurus": "Earth",
    "Virgo": "Earth",
    "Capricorn": "Earth",
    "Gemini": "Air",
    "Libra": "Air",
    "Aquarius": "Air",
    "Cancer": "Water",
    "Scorpio": "Water",
    "Pisces": "Water",
}


@dataclass
class AnalysisReport:
    """Structured output returned by the Expert System for UI or testing."""

    explanations: List[str] = field(default_factory=list)
    rule_trace: List[str] = field(default_factory=list)
    doshas: List[str] = field(default_factory=list)
    earned_score: float = 0.0
    max_score: float = 0.0
    certainty_percentage: float = 0.0
    verdict: str = ""
    conflict_applied: bool = False
    results: List[dict] = field(default_factory=list)
    facts: Dict[str, str] = field(default_factory=dict)
    firing_log: List[dict] = field(default_factory=list)
    working_memory: List[str] = field(default_factory=list)
    advice: List[str] = field(default_factory=list)


# ==============================================================================
# 3. KNOWLEDGE BASE & INFERENCE ENGINE (Experta Shell)
# ==============================================================================
class PorondamAnalyzer(KnowledgeEngine):
    """Forward-chaining Expert System for Traditional Sri Lankan Porondam."""

    def __init__(self) -> None:
        super().__init__()
        self.report = AnalysisReport()
        self._results: List[dict] = []
        self._doshas: List[dict] = []
        self._override_note: Optional[str] = None
        self._override_cap: Optional[str] = None
        self._advice: List[str] = []

    @DefFacts()
    def _initial_action(self):
        """Initialize Working Memory with the Phase 1 control fact."""
        yield EvaluationControl(phase="evaluate")

    # --------------------------------------------------------------------------
    # RULE 1: Gana Porondam (Temperament / Personality Match)
    # --------------------------------------------------------------------------
    @Rule(
        EvaluationControl(phase="evaluate"),
        MatchInput(boy_gana=MATCH.bg, girl_gana=MATCH.gg),
        salience=30,
    )
    def evaluate_gana(self, bg: str, gg: str) -> None:
        """Evaluate Gana temperament compatibility."""
        if bg == gg:
            score, status = 20, "PASS"
            msg = (
                f"[+] Gana Porondam Passed: Both share the {bg} temperament "
                "(Excellent psychological harmony)."
            )
        elif {bg, gg} == {"Deva", "Manusha"}:
            score, status = 10, "AVERAGE"
            msg = (
                f"[~] Gana Porondam Average: {bg} and {gg} are acceptable together."
            )
        else:
            score, status = 0, "FAIL"
            msg = (
                f"[-] Gana Porondam Failed: Severe clash between {bg} and {gg} temperaments."
            )

        self.declare(
            PorondamResult(
                rule="evaluate_gana",
                porondam="Gana",
                priority=30,
                score=score,
                max_score=20,
                status=status,
                explanation=msg,
            )
        )

    # --------------------------------------------------------------------------
    # RULE 2: Nadi Porondam (Health & Genetics - Critical Dosha Rule)
    # --------------------------------------------------------------------------
    @Rule(
        EvaluationControl(phase="evaluate"),
        MatchInput(boy_nadi=MATCH.bn, girl_nadi=MATCH.gn),
        salience=25,
    )
    def evaluate_nadi(self, bn: str, gn: str) -> None:
        """Evaluate Nadi compatibility; same Nadi asserts a CriticalDosha fact."""
        norm_bn = "Adi" if bn == "Mula" else bn
        norm_gn = "Adi" if gn == "Mula" else gn

        if norm_bn != norm_gn:
            score, status = 20, "PASS"
            msg = (
                f"[+] Nadi Porondam Passed: Bloodlines ({bn} and {gn}) differ, "
                "ensuring good health for offspring."
            )
        else:
            score, status = 0, "CRITICAL_FAIL"
            msg = (
                f"[-] Nadi Porondam Failed (Nadi Dosha): Both have the same {bn} Nadi. "
                "High risk of health issues."
            )
            self.declare(
                CriticalDosha(
                    name="Nadi Dosha",
                    detail=f"Shared {bn} Nadi between partners.",
                )
            )

        self.declare(
            PorondamResult(
                rule="evaluate_nadi",
                porondam="Nadi",
                priority=25,
                score=score,
                max_score=20,
                status=status,
                explanation=msg,
            )
        )

    # --------------------------------------------------------------------------
    # RULE 3: Rashi Porondam (Zodiac) + Incomplete Information Handling
    # --------------------------------------------------------------------------
    @Rule(
        EvaluationControl(phase="evaluate"),
        NOT(MatchInput(boy_rashi=W(), girl_rashi=W())),
        salience=20,
    )
    def evaluate_missing_rashi(self) -> None:
        """Handle missing Rashi input via a neutral heuristic rather than failing."""
        msg = (
            "[?] Rashi Porondam Skipped: Rashi information was incomplete. "
            "Applied a neutral baseline score (10/20)."
        )
        self.declare(
            PorondamResult(
                rule="evaluate_missing_rashi",
                porondam="Rashi",
                priority=20,
                score=10,
                max_score=20,
                status="HEURISTIC",
                explanation=msg,
            )
        )

    @Rule(
        EvaluationControl(phase="evaluate"),
        MatchInput(boy_rashi=MATCH.br, girl_rashi=MATCH.gr),
        salience=20,
    )
    def evaluate_rashi(self, br: str, gr: str) -> None:
        """Evaluate Zodiac (Rashi) elemental harmony when both signs are provided."""
        elem_b = RASHI_ELEMENTS.get(br)
        elem_g = RASHI_ELEMENTS.get(gr)

        if elem_b and elem_g and elem_b == elem_g:
            score, status = 20, "PASS"
            msg = (
                f"[+] Rashi Porondam Passed: Highly compatible {elem_b} Zodiac signs "
                f"({br} & {gr})."
            )
        elif {elem_b, elem_g} in ({"Fire", "Air"}, {"Earth", "Water"}):
            score, status = 12, "AVERAGE"
            msg = (
                f"[~] Rashi Porondam Compatible: Complementary elements "
                f"({br}/{elem_b} & {gr}/{elem_g})."
            )
        else:
            score, status = 5, "WEAK"
            msg = (
                f"[~] Rashi Porondam Weak: {br} ({elem_b or 'Unknown'}) and "
                f"{gr} ({elem_g or 'Unknown'}) do not share a harmonious element."
            )

        self.declare(
            PorondamResult(
                rule="evaluate_rashi",
                porondam="Rashi",
                priority=20,
                score=score,
                max_score=20,
                status=status,
                explanation=msg,
            )
        )

    # --------------------------------------------------------------------------
    # RULE 4 (Optional Extension): Rajju Porondam (Longevity & Stability)
    # --------------------------------------------------------------------------
    @Rule(
        EvaluationControl(phase="evaluate"),
        MatchInput(boy_rajju=MATCH.brj, girl_rajju=MATCH.grj),
        salience=15,
    )
    def evaluate_rajju(self, brj: str, grj: str) -> None:
        """Evaluate Rajju Porondam when provided; same Rajju triggers Rajju Dosha."""
        if brj != grj:
            score, status = 20, "PASS"
            msg = (
                f"[+] Rajju Porondam Passed: Distinct Rajjus ({brj} and {grj}) "
                "support marital longevity."
            )
        else:
            score, status = 0, "CRITICAL_FAIL"
            msg = (
                f"[-] Rajju Porondam Failed (Rajju Dosha): Both share {brj} Rajju. "
                "Traditionally regarded as a critical mismatch."
            )
            self.declare(
                CriticalDosha(
                    name="Rajju Dosha",
                    detail=f"Shared {brj} Rajju between partners.",
                )
            )

        self.declare(
            PorondamResult(
                rule="evaluate_rajju",
                porondam="Rajju",
                priority=15,
                score=score,
                max_score=20,
                status=status,
                explanation=msg,
            )
        )

    @Rule(
        EvaluationControl(phase="evaluate"),
        NOT(MatchInput(boy_rajju=W(), girl_rajju=W())),
        salience=15,
    )
    def evaluate_missing_rajju(self) -> None:
        """Report that Rajju was not assessed; it adds nothing to either score."""
        msg = (
            "[?] Rajju Porondam Not Evaluated: Rajju is needed for both partners. "
            "Excluded from the score, so Rajju Dosha cannot be ruled out."
        )
        self.declare(
            PorondamResult(
                rule="evaluate_missing_rajju",
                porondam="Rajju",
                priority=15,
                score=0,
                max_score=0,
                status="SKIPPED",
                explanation=msg,
            )
        )

    # --------------------------------------------------------------------------
    # Incomplete core data (reachable only when allow_incomplete=True)
    # --------------------------------------------------------------------------
    @Rule(
        EvaluationControl(phase="evaluate"),
        NOT(MatchInput(boy_gana=W(), girl_gana=W())),
        salience=30,
    )
    def evaluate_missing_gana(self) -> None:
        """Apply the neutral half-mark heuristic when Gana cannot be established."""
        self.declare(
            PorondamResult(
                rule="evaluate_missing_gana",
                porondam="Gana",
                priority=30,
                score=10,
                max_score=20,
                status="HEURISTIC",
                explanation=(
                    "[?] Gana Porondam Skipped: Gana information was incomplete. "
                    "Applied a neutral baseline score (10/20)."
                ),
            )
        )

    @Rule(
        EvaluationControl(phase="evaluate"),
        NOT(MatchInput(boy_nadi=W(), girl_nadi=W())),
        salience=25,
    )
    def evaluate_missing_nadi(self) -> None:
        """Exclude an unknown Nadi from the score; its Dosha cannot be ruled out."""
        self.declare(
            PorondamResult(
                rule="evaluate_missing_nadi",
                porondam="Nadi",
                priority=25,
                score=0,
                max_score=0,
                status="SKIPPED",
                explanation=(
                    "[?] Nadi Porondam Not Evaluated: Nadi is needed for both partners. "
                    "Excluded from the score, so Nadi Dosha cannot be ruled out."
                ),
            )
        )

    # --------------------------------------------------------------------------
    # FACT COLLECTORS (Working Memory -> Aggregated State)
    # --------------------------------------------------------------------------
    @Rule(PorondamResult(rule=MATCH.r, porondam=MATCH.p, priority=MATCH.pri,
                         score=MATCH.s, max_score=MATCH.m, status=MATCH.st,
                         explanation=MATCH.exp),
          salience=5)
    def collect_result(
        self, r: str, p: str, pri: int, s: float, m: float, st: str, exp: str
    ) -> None:
        """Collect each PorondamResult fact and record its rule-firing trace."""
        self._results.append({
            "rule": r,
            "porondam": p,
            "priority": pri,
            "score": s,
            "max_score": m,
            "status": st,
            "explanation": exp,
        })

    @Rule(CriticalDosha(name=MATCH.name, detail=MATCH.detail), salience=5)
    def collect_dosha(self, name: str, detail: str) -> None:
        """Record critical Dosha facts for conflict resolution."""
        self._doshas.append({"name": name, "detail": detail})

    def _scores(self) -> tuple:
        """Return (earned, maximum, certainty %), keeping learned adjustments in range."""
        maximum = sum(r["max_score"] for r in self._results)
        earned = min(max(sum(r["score"] for r in self._results), 0), maximum)
        certainty = (earned / maximum * 100.0) if maximum > 0 else 0.0
        return earned, maximum, certainty

    # --------------------------------------------------------------------------
    # PHASE 2: CONFLICT RESOLUTION LAYER (Salience = -5)
    # --------------------------------------------------------------------------
    @Rule(
        EvaluationControl(phase="evaluate"),
        CriticalDosha(name=MATCH.dosha_name),
        salience=-5,
    )
    def resolve_critical_dosha_conflict(self, dosha_name: str) -> None:
        """Conflict resolution: a critical Dosha prevents an unreserved HIGH verdict."""
        if self._override_note is not None:
            return  # Apply conflict resolution once even if multiple Doshas fire

        certainty = self._scores()[2]
        dosha_list = ", ".join(d["name"] for d in self._doshas)

        if len(self._doshas) >= 2 and certainty >= 50.0:
            self._override_cap = "NOT RECOMMENDED"
            self._override_note = (
                f"[!] Conflict Resolution Override: Multiple critical Doshas detected "
                f"({dosha_list}). High-priority safety rules override partial scores."
            )
        elif certainty >= 75.0:
            self._override_cap = "AVERAGE MATCH (REMEDY ADVISED)"
            self._override_note = (
                f"[!] Conflict Resolution Override: Critical '{dosha_name}' detected. "
                "Even though aggregate score is high, rule priority caps recommendation "
                "until customary astrological remedies (Shanthikarma) are consulted."
            )
        else:
            return  # Raw score is already non-HIGH; no upward override needed

        self.declare(ConflictOverride(reason=self._override_note))

    # --------------------------------------------------------------------------
    # PHASE 3: FINAL SYNTHESIS & EXPLANATION REPORT (Salience = -10)
    # --------------------------------------------------------------------------
    @Rule(EvaluationControl(phase="evaluate"), salience=-10)
    def final_recommendation(self) -> None:
        """Compute Certainty Factor, apply any conflict overrides, and build report."""
        ordered_results = sorted(self._results, key=lambda r: -r["priority"])
        earned, maximum, certainty = self._scores()

        if certainty >= 75.0:
            verdict = "HIGHLY RECOMMENDED for marriage."
        elif certainty >= 50.0:
            verdict = "AVERAGE MATCH. Proceed with customary remedies (Shanthikarma)."
        else:
            verdict = "NOT RECOMMENDED. Astrological mismatch detected."

        conflict_applied = False
        if self._override_cap == "NOT RECOMMENDED" and certainty >= 50.0:
            verdict = "NOT RECOMMENDED. Critical Doshas override aggregate score."
            conflict_applied = True
        elif self._override_cap == "AVERAGE MATCH (REMEDY ADVISED)" and certainty >= 75.0:
            verdict = (
                "CONDITIONAL MATCH (Capped by Conflict Resolution). "
                "Consult remedies (Shanthikarma) for critical Dosha."
            )
            conflict_applied = True

        status = {r["porondam"]: r["status"] for r in ordered_results}
        unknown = [r for r in ordered_results if r["status"] in ("HEURISTIC", "SKIPPED")
                   and r["rule"].startswith("evaluate_missing_")]
        if len(unknown) == 4:
            verdict = "INSUFFICIENT INFORMATION. No Porondam could be evaluated."
        elif status.get("Nadi") == "SKIPPED" and verdict.startswith("HIGHLY"):
            verdict = (
                "PROVISIONAL MATCH. Nadi is unknown, so Nadi Dosha cannot be ruled out."
            )

        explanations = [r["explanation"] for r in ordered_results]
        if self._override_note:
            explanations.append(self._override_note)

        rule_trace = [
            f"Rule '{r['rule']}' fired (salience={r['priority']}) -> "
            f"{r['porondam']} = {r['status']} (+{r['score']}/{r['max_score']})"
            for r in ordered_results
        ]
        if self._override_note:
            rule_trace.append(
                "Rule 'resolve_critical_dosha_conflict' fired (salience=-5) -> Priority override"
            )
        rule_trace.append("Rule 'final_recommendation' fired (salience=-10) -> Synthesized verdict")

        self.report = AnalysisReport(
            explanations=explanations,
            rule_trace=rule_trace,
            doshas=[f"{d['name']}: {d['detail']}" for d in self._doshas],
            earned_score=earned,
            max_score=maximum,
            certainty_percentage=certainty,
            verdict=verdict,
            conflict_applied=conflict_applied,
            results=ordered_results,
        )


# ==============================================================================
# 3b. LEARNED RULES (Knowledge Acquisition)
# ==============================================================================
LEARNED_SALIENCE = 10


def _condition(field_name: str, value: str):
    """Pattern for one learned-rule condition; Mula and Adi name the same Nadi."""
    if field_name.endswith("_nadi") and value in ("Mula", "Adi"):
        return L("Mula") | L("Adi")
    return value


def _learned_rule(spec: dict):
    """Compile a stored rule specification into a real Experta production rule."""
    rule_id = spec["id"]

    def action(self) -> None:
        effect, points, label = spec["effect"], spec.get("points", 0), spec["name"]
        if effect == "dosha":
            self.declare(CriticalDosha(name=f"{label} Dosha", detail=spec["note"]))
            score, status, msg = 0, "CRITICAL_FAIL", f"[-] Learned rule '{label}' raised a critical Dosha: {spec['note']}"
        elif effect == "adjust":
            score, status = points, "ADJUST"
            marker = "[+]" if points > 0 else "[-]"
            msg = f"{marker} Learned rule '{label}' adjusted the score by {points:+d}: {spec['note']}"
        else:
            self._advice.append(f"{label}: {spec['note']}")
            score, status, msg = 0, "ADVICE", f"[~] Learned rule '{label}' advises: {spec['note']}"
        self.declare(
            PorondamResult(
                rule=rule_id,
                porondam="Learned",
                priority=LEARNED_SALIENCE,
                score=score,
                max_score=0,
                status=status,
                explanation=msg,
            )
        )

    action.__name__ = rule_id
    pattern = {name: _condition(name, value) for name, value in spec["conditions"].items()}
    return Rule(
        EvaluationControl(phase="evaluate"),
        MatchInput(**pattern),
        salience=LEARNED_SALIENCE,
    )(action)


def build_engine(custom_rules: Sequence[dict] = ()) -> PorondamAnalyzer:
    """Create an engine holding the built-in rules plus any enabled learned rules."""
    learned = {
        spec["id"]: _learned_rule(spec)
        for spec in custom_rules
        if spec.get("enabled", True)
    }
    engine_class = type("LearningPorondamAnalyzer", (PorondamAnalyzer,), learned) if learned else PorondamAnalyzer
    return engine_class()


# ==============================================================================
# 4. EXECUTION HELPER & INTERACTIVE USER INTERFACE
# ==============================================================================
def _normalize(name: str, value: Optional[str], valid_options: tuple) -> str:
    """Return the canonical form of an attribute value, or raise ValueError."""
    normalized = (value or "").strip().capitalize()
    if normalized not in valid_options:
        opts = "/".join(valid_options)
        raise ValueError(f"Invalid {name} '{value}'. Expected one of ({opts}).")
    return normalized


def run_porondam_analysis(
    boy_gana: Optional[str] = None,
    girl_gana: Optional[str] = None,
    boy_nadi: Optional[str] = None,
    girl_nadi: Optional[str] = None,
    boy_rashi: Optional[str] = None,
    girl_rashi: Optional[str] = None,
    boy_rajju: Optional[str] = None,
    girl_rajju: Optional[str] = None,
    custom_rules: Sequence[dict] = (),
    allow_incomplete: bool = False,
) -> AnalysisReport:
    """Run the Experta inference engine on a couple's attributes and return report.

    Gana and Nadi are required unless allow_incomplete is True.

    Raises:
        ValueError: if a required value is missing, or any supplied value is invalid.
    """
    valid_rashis = tuple(RASHI_ELEMENTS)
    attributes = (
        ("gana", boy_gana, girl_gana, VALID_GANAS, True),
        ("nadi", boy_nadi, girl_nadi, VALID_NADIS, True),
        ("rashi", boy_rashi, girl_rashi, valid_rashis, False),
        ("rajju", boy_rajju, girl_rajju, VALID_RAJJUS, False),
    )

    # Only assert a pair of facts if both are non-empty; otherwise omit them so
    # Experta's NOT(...) rules cleanly detect incomplete information. A value
    # supplied for just one partner is still validated.
    facts: Dict[str, str] = {}
    for key, boy, girl, valid_options, core in attributes:
        required = core and not allow_incomplete
        supplied = {
            name: _normalize(name, value, valid_options)
            for name, value in ((f"boy_{key}", boy), (f"girl_{key}", girl))
            if required or (value and value.strip())
        }
        if len(supplied) == 2:
            facts.update(supplied)

    engine = build_engine(custom_rules)
    engine.reset()
    engine.declare(MatchInput(**facts))

    # Record the genuine firing order chosen by the agenda.
    firing_log: List[dict] = []
    next_activation = engine.agenda.get_next

    def logged_next():
        activation = next_activation()
        if activation is not None:
            firing_log.append(
                {"rule": activation.rule.__name__, "salience": activation.rule.salience}
            )
        return activation

    engine.agenda.get_next = logged_next
    engine.run()

    report = engine.report
    report.facts = facts
    report.firing_log = firing_log
    report.advice = list(engine._advice)
    report.working_memory = [
        "{}({})".format(
            type(fact).__name__,
            ", ".join(f"{k}={v!r}" for k, v in fact.items() if not str(k).startswith("__")),
        )
        for fact in engine.facts.values()
    ]
    return report


def print_report(report: AnalysisReport, show_trace: bool = False) -> None:
    """Display the formatted Expert System report."""
    print("\n" + "=" * 62)
    print("         ASTROLOGICAL EXPERT SYSTEM - FINAL REPORT")
    print("=" * 62)
    print("\n--- EXPLANATION FACILITY (HOW we reached this conclusion) ---")
    for exp in report.explanations:
        print(exp)

    if show_trace:
        print("\n--- INFERENCE ENGINE TRACE (Forward-Chaining Firing Order) ---")
        for step in report.rule_trace:
            print(f"  * {step}")

    print("\n--- FINAL RECOMMENDATION (Uncertainty Handling) ---")
    print(f"Score: {report.earned_score:.0f} / {report.max_score:.0f}")
    print(f"Overall Compatibility Certainty Factor: {report.certainty_percentage:.1f}%")
    print(f"Verdict: {report.verdict}")
    print("=" * 62 + "\n")


def prompt_with_why(
    prompt_text: str,
    why_key: str,
    valid_options: Optional[tuple] = None,
    optional: bool = False,
) -> str:
    """Prompt the user with interactive WHY-explanation support and validation."""
    while True:
        raw = input(prompt_text).strip()
        lower = raw.lower()

        if lower in ("?", "why"):
            print(f"\n[WHY] {WHY_EXPLANATIONS[why_key]}\n")
            continue

        if optional and raw == "":
            return ""

        value = raw.capitalize()
        if valid_options is None or value in valid_options:
            return value

        opts = "/".join(valid_options)
        print(f"Invalid input '{raw}'. Expected one of ({opts}), or type 'why'.")


def run_demo_scenarios() -> None:
    """Run built-in verification scenarios from the project specification."""
    print("\n>>> SCENARIO A: Good Match (Complete Core Inputs)")
    report_a = run_porondam_analysis(
        boy_gana="Deva", girl_gana="Manusha",
        boy_nadi="Mula", girl_nadi="Antya",
        boy_rashi="Cancer", girl_rashi="Scorpio",
    )
    print_report(report_a, show_trace=True)

    print(">>> SCENARIO B: Missing Information & Severe Conflicts")
    report_b = run_porondam_analysis(
        boy_gana="Rakshasa", girl_gana="Deva",
        boy_nadi="Mula", girl_nadi="Mula",
    )
    print_report(report_b, show_trace=True)

    print(">>> SCENARIO C: Conflict Resolution Override (High Score + Critical Nadi Dosha)")
    report_c = run_porondam_analysis(
        boy_gana="Deva", girl_gana="Deva",
        boy_nadi="Madhya", girl_nadi="Madhya",
        boy_rashi="Aries", girl_rashi="Leo",
        boy_rajju="Kantha", girl_rajju="Pada",
    )
    print_report(report_c, show_trace=True)


def interactive_cli() -> None:
    """Interactive command-line interface with WHY and HOW explanations."""
    print("Welcome to the Sri Lankan Porondam Expert System")
    print("Tip: Type 'why' or '?' at any question to see why the ES asks for it.")
    print("     Press Enter on [Optional] fields to test incomplete-data handling.\n")

    bg = prompt_with_why("Boy's Gana (Deva/Manusha/Rakshasa): ", "gana", VALID_GANAS)
    gg = prompt_with_why("Girl's Gana (Deva/Manusha/Rakshasa): ", "gana", VALID_GANAS)

    bn = prompt_with_why("Boy's Nadi (Mula/Adi/Madhya/Antya): ", "nadi", VALID_NADIS)
    gn = prompt_with_why("Girl's Nadi (Mula/Adi/Madhya/Antya): ", "nadi", VALID_NADIS)

    valid_rashis = tuple(RASHI_ELEMENTS.keys())
    br = prompt_with_why("Boy's Rashi (Zodiac, e.g. Cancer) [Optional]: ", "rashi", valid_rashis, optional=True)
    gr = prompt_with_why("Girl's Rashi (Zodiac, e.g. Scorpio) [Optional]: ", "rashi", valid_rashis, optional=True)

    brj = prompt_with_why("Boy's Rajju (Shira/Kantha/Udara/Kati/Pada) [Optional]: ", "rajju", VALID_RAJJUS, optional=True)
    grj = prompt_with_why("Girl's Rajju (Shira/Kantha/Udara/Kati/Pada) [Optional]: ", "rajju", VALID_RAJJUS, optional=True)

    report = run_porondam_analysis(bg, gg, bn, gn, br, gr, brj, grj)
    print_report(report, show_trace=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Traditional Sri Lankan Porondam Expert System (Experta)"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run built-in demo scenarios (A, B, and Conflict Resolution C).",
    )
    args = parser.parse_args()

    if args.demo:
        run_demo_scenarios()
        return

    try:
        interactive_cli()
    except (EOFError, KeyboardInterrupt):
        print("\n\nInput ended before all questions were answered. No report generated.")
        sys.exit(1)


if __name__ == "__main__":
    main()
~~~~~~

### consultation.py

<!-- FILE: consultation.py -->
~~~~~~python
"""Goal-driven (backward chaining) consultation and result explanations.

The consultation decides which question to ask next. It starts from the goal
"evaluate each Porondam", asks for an attribute only when a goal needs it, and
when the user does not know it, pursues the sub-goal "find the Nakshatra" so the
attribute can be deduced. The verdict itself is still produced by the forward
chaining engine in porondam_es.py.
"""

from dataclasses import dataclass, field
from itertools import product
from typing import Dict, List, Optional, Sequence

from knowledge import DERIVABLE, NAKSHATRAS, OPTIONS, PEOPLE, PORONDAMS, derive
from porondam_es import AnalysisReport, run_porondam_analysis

UNKNOWN = "unknown"
CONFIDENCE_LEVELS = {"1.0": "Certain", "0.8": "Fairly sure", "0.5": "Unsure"}


@dataclass
class Question:
    person: str
    attribute: str
    goal_chain: List[str]

    @property
    def key(self) -> str:
        return f"{self.person}_{self.attribute}"

    @property
    def text(self) -> str:
        names = {"nakshatra": "birth star (Nakshatra)"}
        label = names.get(self.attribute, self.attribute.title())
        return f"What is the {self.person}'s {label}?"

    @property
    def options(self) -> tuple:
        if self.attribute == "nakshatra":
            return tuple(NAKSHATRAS)
        return OPTIONS[self.attribute]


@dataclass
class State:
    """What the consultation currently knows."""

    question: Optional[Question] = None
    facts: Dict[str, str] = field(default_factory=dict)
    confidence: Dict[str, float] = field(default_factory=dict)
    sources: Dict[str, str] = field(default_factory=dict)
    goals: List[dict] = field(default_factory=list)
    derivations: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def finished(self) -> bool:
        return self.question is None


def _known(answers: Dict[str, str], key: str) -> Optional[str]:
    value = answers.get(key)
    return value if value and value != UNKNOWN else None


def _cf(confidence: Dict[str, str], key: str) -> float:
    value = confidence.get(key, "1.0")
    return float(value) if value in CONFIDENCE_LEVELS else 1.0


def validate_answers(answers: Dict[str, str]) -> None:
    for key, value in answers.items():
        person, _, attribute = key.partition("_")
        valid = tuple(NAKSHATRAS) if attribute == "nakshatra" else OPTIONS.get(attribute, ())
        if person not in PEOPLE or (value != UNKNOWN and value not in valid):
            raise ValueError(f"Invalid answer for {key}: '{value}'.")


def consult(answers: Dict[str, str], confidence: Optional[Dict[str, str]] = None) -> State:
    """Work backwards from the goals and return the next question, if any."""
    validate_answers(answers)
    confidence = confidence or {}
    state = State()

    for porondam in PORONDAMS:
        impossible = False
        for person in PEOPLE:
            key = f"{person}_{porondam}"
            star_key = f"{person}_nakshatra"
            star = _known(answers, star_key)
            direct = _known(answers, key)
            deduced = derive(star, porondam) if star else None
            goal = {"key": key, "porondam": porondam, "status": "pending", "detail": ""}
            state.goals.append(goal)
            chain = [
                "Goal: recommend whether the couple is compatible",
                f"Sub-goal: evaluate {porondam.title()} Porondam",
                f"Sub-goal: establish the {person}'s {porondam.title()}",
            ]

            if direct:
                state.facts[key] = direct
                state.confidence[key] = _cf(confidence, key)
                state.sources[key] = "answered"
                goal.update(status="proven", detail=f"{direct} (you answered)")
                if deduced and _differs(porondam, direct, deduced):
                    state.warnings.append(
                        f"The {person}'s stated {porondam.title()} ({direct}) disagrees with "
                        f"the {star} birth star, which gives {deduced}. Your direct answer was used."
                    )
            elif deduced:
                state.facts[key] = deduced
                state.confidence[key] = _cf(confidence, star_key)
                state.sources[key] = "deduced"
                goal.update(status="derived", detail=f"{deduced} (deduced from {star})")
                state.derivations.append(
                    f"IF {person} Nakshatra = {star} THEN {person} {porondam.title()} = {deduced}"
                )
            elif impossible:
                goal.update(status="skipped", detail="not asked: partner's value is unavailable")
            elif state.question:
                continue
            elif key not in answers:
                state.question = Question(person, porondam, chain)
            elif porondam in DERIVABLE and star_key not in answers:
                chain.append(f"Sub-goal: find the {person}'s Nakshatra to deduce it")
                state.question = Question(person, "nakshatra", chain)
            else:
                impossible = True
                goal.update(status="unprovable", detail="cannot be established")
    return state


def _differs(porondam: str, first: str, second: str) -> bool:
    if porondam == "nadi":
        first, second = (("Adi" if v == "Mula" else v) for v in (first, second))
    return first != second


def evidence_confidence(facts: Dict[str, str], confidence: Dict[str, float]) -> List[dict]:
    """MYCIN-style: a pair is only as certain as its weakest fact (minimum)."""
    rows = []
    for porondam in PORONDAMS:
        keys = [f"{person}_{porondam}" for person in PEOPLE]
        if all(k in facts for k in keys):
            value = min(confidence.get(k, 1.0) for k in keys)
        else:
            value = 0.0
        rows.append({"porondam": porondam.title(), "confidence": value})
    return rows


def why_not_higher(report: AnalysisReport) -> List[str]:
    """Explain what kept the match from a better verdict."""
    reasons = []
    for result in report.results:
        lost = result["max_score"] - result["score"]
        if result["max_score"] and lost > 0:
            reasons.append(f"{result['porondam']} lost {lost} of {result['max_score']} points.")
        elif result["status"] == "SKIPPED":
            reasons.append(f"{result['porondam']} could not be evaluated.")
        elif result["status"] == "ADJUST" and result["score"] < 0:
            reasons.append(f"A learned rule removed {-result['score']} points.")
    reasons.extend(f"Critical {dosha}" for dosha in report.doshas)
    return reasons


def what_if(facts: Dict[str, str], custom_rules: Sequence[dict] = ()) -> List[dict]:
    """For each unknown Porondam, try every possible value and report the outcomes."""
    scenarios = []
    for porondam in PORONDAMS:
        keys = [f"{person}_{porondam}" for person in PEOPLE]
        if all(k in facts for k in keys):
            continue
        outcomes: Dict[str, int] = {}
        choices = [
            (facts[k],) if k in facts else OPTIONS[porondam] for k in keys
        ]
        scores = []
        for values in product(*choices):
            report = run_porondam_analysis(
                **{**facts, **dict(zip(keys, values))},
                custom_rules=custom_rules,
                allow_incomplete=True,
            )
            outcomes[report.verdict] = outcomes.get(report.verdict, 0) + 1
            scores.append(report.certainty_percentage)
        scenarios.append({
            "porondam": porondam.title(),
            "low": min(scores),
            "high": max(scores),
            "total": len(scores),
            "outcomes": outcomes,
        })
    return scenarios


def remedies(report: AnalysisReport) -> List[str]:
    """Suggested next actions that follow from the result."""
    advice = []
    if report.doshas:
        advice.append(
            "Consult a qualified astrologer about customary remedies (Shanthikarma) "
            "and whether a traditional exception applies to each Dosha."
        )
    if any(r["status"] in ("HEURISTIC", "SKIPPED") for r in report.results):
        advice.append("Obtain the missing details from both horoscopes and run the check again.")
    if verdict_is_borderline(report):
        advice.append("The score is close to a verdict boundary; have a human expert review it.")
    advice.extend(report.advice)
    return advice


def verdict_is_borderline(report: AnalysisReport) -> bool:
    return any(abs(report.certainty_percentage - line) <= 5 for line in (50, 75))
~~~~~~

### knowledge.py

<!-- FILE: knowledge.py -->
~~~~~~python
"""Knowledge that lives outside the inference engine.

* Birth-star (Nakshatra) table used to deduce attributes the user does not know.
* A persistent store for rules added by an expert and for reviewed cases.
* Simple rule induction: propose new rules from cases where the expert disagreed.
"""

import json
import os
import threading
from pathlib import Path
from typing import Dict, List, Optional

from porondam_es import (
    RASHI_ELEMENTS,
    VALID_GANAS,
    VALID_NADIS,
    VALID_RAJJUS,
    run_porondam_analysis,
)

PORONDAMS = ("gana", "nadi", "rashi", "rajju")
PEOPLE = ("boy", "girl")

OPTIONS: Dict[str, tuple] = {
    "gana": VALID_GANAS,
    "nadi": VALID_NADIS,
    "rashi": tuple(RASHI_ELEMENTS),
    "rajju": VALID_RAJJUS,
}
FIELDS = tuple(f"{who}_{key}" for key in PORONDAMS for who in PEOPLE)

# Name: (Sinhala name, Gana, Nadi, Rajju). Rashi is not listed because several
# Nakshatras span two signs.
NAKSHATRAS: Dict[str, tuple] = {
    "Ashwini": ("Asvida", "Deva", "Adi", "Pada"),
    "Bharani": ("Berana", "Manusha", "Madhya", "Kati"),
    "Krittika": ("Kethi", "Rakshasa", "Antya", "Udara"),
    "Rohini": ("Rehena", "Manusha", "Antya", "Kantha"),
    "Mrigashira": ("Muwasirasa", "Deva", "Madhya", "Shira"),
    "Ardra": ("Ada", "Manusha", "Adi", "Kantha"),
    "Punarvasu": ("Punavasa", "Deva", "Adi", "Udara"),
    "Pushya": ("Pusha", "Deva", "Madhya", "Kati"),
    "Ashlesha": ("Aslisa", "Rakshasa", "Antya", "Pada"),
    "Magha": ("Maa", "Rakshasa", "Antya", "Pada"),
    "Purva Phalguni": ("Puwapal", "Manusha", "Madhya", "Kati"),
    "Uttara Phalguni": ("Uthrapal", "Manusha", "Adi", "Udara"),
    "Hasta": ("Hatha", "Deva", "Adi", "Kantha"),
    "Chitra": ("Sitha", "Rakshasa", "Madhya", "Shira"),
    "Swati": ("Saa", "Deva", "Antya", "Kantha"),
    "Vishakha": ("Visa", "Rakshasa", "Antya", "Udara"),
    "Anuradha": ("Anura", "Deva", "Madhya", "Kati"),
    "Jyeshtha": ("Deta", "Rakshasa", "Adi", "Pada"),
    "Mula": ("Mula", "Rakshasa", "Adi", "Pada"),
    "Purva Ashadha": ("Puwasala", "Manusha", "Madhya", "Kati"),
    "Uttara Ashadha": ("Uthrasala", "Manusha", "Antya", "Udara"),
    "Shravana": ("Suvana", "Deva", "Antya", "Kantha"),
    "Dhanishta": ("Denata", "Rakshasa", "Madhya", "Shira"),
    "Shatabhisha": ("Siyawasa", "Rakshasa", "Adi", "Kantha"),
    "Purva Bhadrapada": ("Puwaputupa", "Manusha", "Adi", "Udara"),
    "Uttara Bhadrapada": ("Uthraputupa", "Manusha", "Madhya", "Kati"),
    "Revati": ("Revathi", "Deva", "Antya", "Pada"),
}
DERIVABLE = {"gana": 1, "nadi": 2, "rajju": 3}

EFFECTS = {
    "adjust": "Adjust score",
    "dosha": "Raise critical Dosha",
    "advice": "Give advice only",
}
MAX_CONDITIONS = 4
MAX_TEXT = 200
MAX_RULES = 100
MAX_CASES = 500
MIN_SUPPORT = 3
MIN_AGREEMENT = 0.8

VERDICT_CLASSES = {
    "HIGH": "Highly recommended",
    "AVERAGE": "Average / conditional",
    "NOT": "Not recommended",
}
_RANK = {"NOT": 0, "AVERAGE": 1, "HIGH": 2}


def derive(nakshatra: str, porondam: str) -> Optional[str]:
    """Deduce an attribute from a Nakshatra, or None when it cannot be deduced."""
    if nakshatra not in NAKSHATRAS or porondam not in DERIVABLE:
        return None
    return NAKSHATRAS[nakshatra][DERIVABLE[porondam]]


def verdict_class(verdict: str) -> Optional[str]:
    """Reduce a verdict sentence to HIGH / AVERAGE / NOT."""
    if verdict.startswith("INSUFFICIENT"):
        return None
    if verdict.startswith("HIGHLY"):
        return "HIGH"
    if verdict.startswith("NOT"):
        return "NOT"
    return "AVERAGE"


def _text(value: str, label: str) -> str:
    cleaned = " ".join((value or "").split())
    if not cleaned:
        raise ValueError(f"{label} is required.")
    if len(cleaned) > MAX_TEXT:
        raise ValueError(f"{label} must be at most {MAX_TEXT} characters.")
    return cleaned


def _check_conditions(conditions: Dict[str, str]) -> Dict[str, str]:
    if not 1 <= len(conditions) <= MAX_CONDITIONS:
        raise ValueError(f"A rule needs between 1 and {MAX_CONDITIONS} conditions.")
    for name, value in conditions.items():
        if name not in FIELDS or value not in OPTIONS[name.split("_", 1)[1]]:
            raise ValueError(f"Invalid condition: {name} = {value}.")
    return dict(conditions)


def _same_nadi(name: str, value: str) -> str:
    return "Adi" if name.endswith("_nadi") and value == "Mula" else value


def _signature(conditions: Dict[str, str]) -> frozenset:
    return frozenset((k, _same_nadi(k, v)) for k, v in conditions.items())


def describe_rule(spec: dict) -> str:
    """Render a stored rule in IF-THEN form."""
    conditions = " AND ".join(
        f"{name.replace('_', ' ')} = {value}" for name, value in spec["conditions"].items()
    )
    action = {
        "adjust": f"adjust score by {spec.get('points', 0):+d}",
        "dosha": "raise a critical Dosha",
        "advice": "give advice",
    }[spec["effect"]]
    return f"IF {conditions} THEN {action}"


class KnowledgeStore:
    """Learned rules and expert-reviewed cases, saved as a JSON file."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._lock = threading.RLock()

    def load(self) -> dict:
        with self._lock:
            if not self.path.exists():
                return {"next_id": 1, "rules": [], "cases": []}
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                data["next_id"], data["rules"], data["cases"]
            except (ValueError, KeyError, TypeError) as error:
                raise ValueError(
                    f"Knowledge file {self.path.name} is damaged: {error}"
                ) from error
            return data

    def _save(self, data: dict) -> None:
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
        os.replace(temporary, self.path)

    def rules(self) -> List[dict]:
        return self.load()["rules"]

    def cases(self) -> List[dict]:
        return self.load()["cases"]

    def add_rule(
        self,
        name: str,
        conditions: Dict[str, str],
        effect: str,
        note: str,
        points: int = 0,
        source: str = "expert",
    ) -> dict:
        if effect not in EFFECTS:
            raise ValueError("Unknown rule effect.")
        if effect == "adjust" and not (-20 <= points <= 20 and points != 0):
            raise ValueError("Score adjustment must be from -20 to 20 and not zero.")
        spec = {
            "name": _text(name, "Rule name"),
            "conditions": _check_conditions(conditions),
            "effect": effect,
            "points": points if effect == "adjust" else 0,
            "note": _text(note, "Reason"),
            "source": source,
            "enabled": True,
        }
        with self._lock:
            data = self.load()
            if len(data["rules"]) >= MAX_RULES:
                raise ValueError("The rule limit has been reached.")
            signature = _signature(spec["conditions"])
            for existing in data["rules"]:
                if existing["effect"] == effect and _signature(existing["conditions"]) == signature:
                    raise ValueError(
                        f"Rule '{existing['name']}' already has these conditions and effect."
                    )
            spec = {"id": f"learned_{data['next_id']}", **spec}
            data["next_id"] += 1
            data["rules"].append(spec)
            self._save(data)
        return spec

    def toggle_rule(self, rule_id: str) -> None:
        with self._lock:
            data = self.load()
            for rule in data["rules"]:
                if rule["id"] == rule_id:
                    rule["enabled"] = not rule["enabled"]
            self._save(data)

    def delete_rule(self, rule_id: str) -> None:
        with self._lock:
            data = self.load()
            data["rules"] = [r for r in data["rules"] if r["id"] != rule_id]
            self._save(data)

    def add_case(self, facts: Dict[str, str], expert_verdict: str) -> None:
        if expert_verdict not in VERDICT_CLASSES:
            raise ValueError("Choose the expert's verdict.")
        clean = {k: v for k, v in facts.items() if k in FIELDS and v}
        for name, value in clean.items():
            if value not in OPTIONS[name.split("_", 1)[1]]:
                raise ValueError(f"Invalid case value: {name} = {value}.")
        if not clean:
            raise ValueError("A case needs at least one known fact.")
        with self._lock:
            data = self.load()
            if len(data["cases"]) >= MAX_CASES:
                raise ValueError("The case limit has been reached.")
            data["cases"].append({"facts": clean, "expert": expert_verdict})
            self._save(data)

    def clear_cases(self) -> None:
        with self._lock:
            data = self.load()
            data["cases"] = []
            self._save(data)

    def suggest_rules(self) -> List[dict]:
        """Induce candidate rules from cases where the expert disagreed.

        Cases are grouped by the value pair of each Porondam. A group yields a
        suggestion when it has at least MIN_SUPPORT cases and MIN_AGREEMENT of
        them disagree with the current system in the same direction. Nothing is
        added until a human approves it.
        """
        data = self.load()
        groups: Dict[tuple, List[int]] = {}
        for case in data["cases"]:
            facts = case["facts"]
            report = run_porondam_analysis(
                **facts, custom_rules=data["rules"], allow_incomplete=True
            )
            system = verdict_class(report.verdict)
            if system is None:
                continue
            difference = _RANK[case["expert"]] - _RANK[system]
            for key in PORONDAMS:
                names = (f"boy_{key}", f"girl_{key}")
                if all(n in facts for n in names):
                    pair = tuple(_same_nadi(n, facts[n]) for n in names)
                    groups.setdefault((key, *pair), []).append(difference)

        existing = {_signature(r["conditions"]) for r in data["rules"]}
        suggestions = []
        for (key, boy, girl), differences in sorted(groups.items()):
            total = len(differences)
            if total < MIN_SUPPORT:
                continue
            higher = sum(d > 0 for d in differences)
            lower = sum(d < 0 for d in differences)
            agreeing = max(higher, lower)
            if agreeing / total < MIN_AGREEMENT:
                continue
            conditions = {f"boy_{key}": boy, f"girl_{key}": girl}
            if _signature(conditions) in existing:
                continue
            points = 10 if higher > lower else -10
            direction = "higher" if points > 0 else "lower"
            suggestions.append({
                "name": f"Induced {key.title()} {boy}-{girl}",
                "conditions": conditions,
                "effect": "adjust",
                "points": points,
                "note": (
                    f"The expert rated {agreeing} of {total} such cases {direction} "
                    "than the system did."
                ),
                "support": total,
                "confidence": agreeing / total,
            })
        return suggestions
~~~~~~

### web_ui.py

<!-- FILE: web_ui.py -->
~~~~~~python
"""Web interface for the Porondam Expert System.

Uses only the Python standard library. Reasoning stays in porondam_es.py,
consultation.py and knowledge.py; this module collects input and displays it.

Pages: Consultation, Quick check, Knowledge base, Learning, ES qualities.
"""

import argparse
import inspect
import time
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List, Optional, Sequence
from urllib.parse import parse_qs, urlsplit

from consultation import (
    CONFIDENCE_LEVELS,
    UNKNOWN,
    State,
    consult,
    evidence_confidence,
    remedies,
    what_if,
    why_not_higher,
)
from knowledge import (
    EFFECTS,
    FIELDS,
    MAX_CONDITIONS,
    MIN_AGREEMENT,
    MIN_SUPPORT,
    NAKSHATRAS,
    OPTIONS,
    PEOPLE,
    PORONDAMS,
    VERDICT_CLASSES,
    KnowledgeStore,
    describe_rule,
)
from porondam_es import (
    WHY_EXPLANATIONS,
    AnalysisReport,
    PorondamAnalyzer,
    run_porondam_analysis,
)

MAX_BODY_BYTES = 8192
DEFAULT_STORE = Path(__file__).with_name("knowledge_store.json")

ATTRIBUTE_TITLES = (
    ("gana", "Gana", False),
    ("nadi", "Nadi", False),
    ("rashi", "Rashi", True),
    ("rajju", "Rajju", True),
)

# Explanation lines start with a marker such as "[+]"; map it to a colour class.
MARKERS = {"[+]": "pass", "[~]": "average", "[-]": "fail", "[?]": "unknown", "[!]": "override"}

NAV = (
    ("/", "Consultation"),
    ("/quick", "Quick check"),
    ("/knowledge", "Knowledge base"),
    ("/learn", "Learning"),
    ("/qualities", "ES qualities"),
)

# The IF-THEN reading of every built-in rule, shown beside its source docstring.
RULE_TEXT = {
    "evaluate_gana": "IF both Gana are known THEN same = 20, Deva with Manusha = 10, otherwise 0.",
    "evaluate_nadi": "IF both Nadi are known THEN different = 20, same = 0 and raise Nadi Dosha.",
    "evaluate_rashi": "IF both Rashi are known THEN same element = 20, Fire/Air or Earth/Water = 12, otherwise 5.",
    "evaluate_rajju": "IF both Rajju are known THEN different = 20, same = 0 and raise Rajju Dosha.",
    "evaluate_missing_gana": "IF Gana is incomplete THEN apply the neutral heuristic 10/20.",
    "evaluate_missing_nadi": "IF Nadi is incomplete THEN exclude it and warn that its Dosha is not ruled out.",
    "evaluate_missing_rashi": "IF Rashi is incomplete THEN apply the neutral heuristic 10/20.",
    "evaluate_missing_rajju": "IF Rajju is incomplete THEN exclude it and warn that its Dosha is not ruled out.",
    "collect_result": "IF a PorondamResult fact exists THEN add it to the evidence.",
    "collect_dosha": "IF a CriticalDosha fact exists THEN record it.",
    "resolve_critical_dosha_conflict": (
        "IF a Dosha exists AND (two or more Doshas with score >= 50%, OR score >= 75%) "
        "THEN lower the verdict."
    ),
    "final_recommendation": "IF evaluation is complete THEN score >= 75% high, >= 50% average, else not recommended.",
}

STYLE = """
:root { color-scheme: light dark; --line: #8884; --accent: #9a3412; --soft: #8881; }
* { box-sizing: border-box; }
body { font: 16px/1.5 system-ui, sans-serif; max-width: 860px; margin: 0 auto; padding: 20px 16px 48px; }
h1 { font-size: 1.5rem; margin: 0 0 4px; }
h2 { font-size: 1.1rem; margin: 20px 0 8px; }
nav { display: flex; flex-wrap: wrap; gap: 6px; margin: 12px 0 20px; border-bottom: 1px solid var(--line); padding-bottom: 10px; }
nav a { padding: 5px 12px; border-radius: 999px; text-decoration: none; color: inherit; border: 1px solid var(--line); }
nav a[aria-current] { background: var(--accent); border-color: var(--accent); color: #fff; }
fieldset, .card { border: 1px solid var(--line); border-radius: 8px; margin: 0 0 12px; padding: 10px 14px 12px; }
legend { font-weight: 600; padding: 0 6px; }
.pair { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
select, input[type=text], input[type=number] { width: 100%; padding: 8px; font: inherit; }
summary { cursor: pointer; margin-top: 8px; }
button { padding: 10px 18px; font: inherit; font-weight: 600; border: 0; border-radius: 8px;
         background: var(--accent); color: #fff; cursor: pointer; }
button.wide { width: 100%; }
button.plain { background: transparent; color: inherit; border: 1px solid var(--line); }
.row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 12px; }
.choices { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0; }
.choices label { border: 1px solid var(--line); border-radius: 8px; padding: 7px 12px; cursor: pointer; }
.choices label:has(input:checked) { border-color: var(--accent); background: var(--soft); }
.result { border: 2px solid var(--accent); border-radius: 8px; padding: 4px 16px 16px; margin: 20px 0; }
.verdict { font-size: 1.15rem; font-weight: 700; }
meter { width: 100%; height: 18px; }
ul.explanations { list-style: none; padding: 0; }
ul.explanations li { border-left: 4px solid var(--line); padding: 4px 10px; margin-bottom: 6px; }
li.pass { border-color: #16a34a !important; }
li.average { border-color: #d97706 !important; }
li.fail { border-color: #dc2626 !important; }
li.override { border-color: #7c3aed !important; }
.error { border: 2px solid #dc2626; border-radius: 8px; padding: 10px 14px; }
.notice { border: 2px solid #d97706; border-radius: 8px; padding: 8px 14px; margin-bottom: 12px; }
.tablewrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: .92rem; }
th, td { border-bottom: 1px solid var(--line); text-align: left; padding: 6px 8px; vertical-align: top; }
.tag { display: inline-block; border-radius: 999px; padding: 0 9px; font-size: .8rem; border: 1px solid var(--line); }
.tag.proven { border-color: #16a34a; } .tag.derived { border-color: #7c3aed; }
.tag.pending { border-color: #d97706; } .tag.unprovable, .tag.skipped { border-color: #dc2626; }
pre { background: var(--soft); border-radius: 8px; padding: 10px; overflow-x: auto; font-size: .82rem; }
.muted { opacity: .75; font-size: .9rem; }
@media (max-width: 520px) { .pair { grid-template-columns: 1fr; } }
"""


# ------------------------------------------------------------------------------
# Shared pieces
# ------------------------------------------------------------------------------
def _page(path: str, title: str, body: str) -> str:
    current = ' aria-current="page"'
    links = "".join(
        f'<a href="{href}"{current if href == path else ""}>{label}</a>'
        for href, label in NAV
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{title} · Porondam Expert System</title><style>{STYLE}</style></head><body>"
        "<h1>Porondam Expert System</h1>"
        '<div class="muted">Traditional Sri Lankan astrological matchmaking</div>'
        f"<nav>{links}</nav>{body}</body></html>"
    )


def _table(headers: Sequence[str], rows: List[Sequence[str]]) -> str:
    """Build a table; cells must already be escaped."""
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows
    )
    return f'<div class="tablewrap"><table><tr>{head}</tr>{body}</table></div>'


def _list(items: Sequence[str]) -> str:
    return "<ul>" + "".join(f"<li>{escape(item)}</li>" for item in items) + "</ul>"


def _hidden(values: Dict[str, str]) -> str:
    return "".join(
        f'<input type="hidden" name="{escape(k)}" value="{escape(v)}">'
        for k, v in values.items()
    )


def _label(key: str) -> str:
    person, attribute = key.split("_", 1)
    return f"{person.title()}'s {attribute.title()}"


def _error(message: str) -> str:
    return f'<p class="error" id="result">{escape(message)}</p>'


def _rules(store: Optional[KnowledgeStore]) -> List[dict]:
    return store.rules() if store else []


# ------------------------------------------------------------------------------
# Result view (HOW, why not, uncertainty, what-if, working memory)
# ------------------------------------------------------------------------------
def _result(
    report: AnalysisReport,
    custom_rules: Sequence[dict] = (),
    state: Optional[State] = None,
    elapsed_ms: Optional[float] = None,
    known: Optional[Dict[str, str]] = None,
) -> str:
    explanations = "".join(
        f'<li class="{MARKERS.get(line[:3], "")}">{escape(line[3:].strip())}</li>'
        for line in report.explanations
    )
    trace = "".join(f"<li>{escape(step)}</li>" for step in report.rule_trace)
    percentage = f"{report.certainty_percentage:.1f}"

    confidence = state.confidence if state else {}
    rows = evidence_confidence(report.facts, confidence)
    overall = sum(r["confidence"] for r in rows) / len(rows) * 100
    uncertainty = _table(
        ("Porondam", "Confidence in the evidence"),
        [(r["porondam"], f"{r['confidence'] * 100:.0f}%") for r in rows],
    )

    reasons = why_not_higher(report)
    why_not = _list(reasons) if reasons else "<p>Nothing: no points were lost and no Dosha was found.</p>"

    scenarios = what_if(known if known is not None else report.facts, custom_rules)
    what_if_html = "".join(
        f"<p><b>{s['porondam']}</b> is unknown. Across all {s['total']} possible values the "
        f"score ranges from {s['low']:.1f}% to {s['high']:.1f}%:</p>"
        + _list([f"{count} × {verdict}" for verdict, count in sorted(s["outcomes"].items(), key=lambda i: -i[1])])
        for s in scenarios
    ) or "<p>All four Porondams were evaluated, so there are no alternative outcomes.</p>"

    actions = remedies(report)
    advice = f"<h2>Recommended next steps</h2>{_list(actions)}" if actions else ""

    firing = _table(
        ("#", "Rule fired", "Salience"),
        [(str(i), escape(f["rule"]), str(f["salience"])) for i, f in enumerate(report.firing_log, 1)],
    )
    memory = escape("\n".join(report.working_memory))
    derivations = ""
    if state and state.derivations:
        derivations = f"<h2>Facts the system deduced for itself</h2>{_list(state.derivations)}"
    warnings = ""
    if state and state.warnings:
        warnings = "".join(f'<p class="notice">{escape(w)}</p>' for w in state.warnings)
    timing = f" · inferred in {elapsed_ms:.1f} ms" if elapsed_ms is not None else ""

    return (
        '<section class="result" id="result"><h2>Result</h2>'
        f'<p class="verdict">{escape(report.verdict)}</p>'
        f"<p>Score: {report.earned_score:.0f} / {report.max_score:.0f} &middot; "
        f"Compatibility certainty factor: {percentage}%{timing}</p>"
        f'<meter min="0" max="100" value="{percentage}">{percentage}%</meter>{warnings}'
        f'<h2>How this was decided</h2><ul class="explanations">{explanations}</ul>'
        f"{derivations}"
        f"<h2>Why not a better result?</h2>{why_not}"
        f"<h2>How sure is the system? {overall:.0f}% evidence confidence</h2>"
        '<p class="muted">The compatibility score says how well the couple match. Evidence '
        "confidence says how much the input behind it can be trusted: each Porondam takes the "
        "lower confidence of its two facts, and a missing one counts as 0%.</p>"
        f"{uncertainty}"
        f"<details><summary>What could missing information change?</summary>{what_if_html}</details>"
        f"{advice}"
        f"<details><summary>Inference engine trace</summary><ol>{trace}</ol></details>"
        f"<details><summary>Actual rule firing order (forward chaining)</summary>{firing}</details>"
        f"<details><summary>Working memory after inference</summary><pre>{memory}</pre></details>"
        f"{_review_form(report)}"
        "</section>"
    )


def _review_form(report: AnalysisReport) -> str:
    if not report.facts:
        return ""
    options = "".join(
        f'<option value="{key}">{label}</option>' for key, label in VERDICT_CLASSES.items()
    )
    return (
        "<h2>Expert review (teaches the system)</h2>"
        '<p class="muted">If you are the domain expert, record your own verdict. Repeated '
        "disagreement lets the system propose a new rule on the Learning page.</p>"
        f'<form method="post" action="/learn/case">{_hidden(report.facts)}'
        f'<label>Expert verdict<select name="expert" required><option value="">Select…</option>{options}</select></label>'
        '<div class="row"><button type="submit">Save this case</button></div></form>'
    )


# ------------------------------------------------------------------------------
# Consultation page (backward chaining, one question at a time)
# ------------------------------------------------------------------------------
def render_consultation(
    values: Optional[Dict[str, str]] = None, store: Optional[KnowledgeStore] = None
) -> str:
    values = dict(values or {})
    order = [k for k in values.get("order", "").split(",") if k]

    action = values.get("action", "")
    asked = values.get("asked", "")
    if action == "back" and order:
        last = order.pop()
        values.pop(f"a_{last}", None)
        values.pop(f"c_{last}", None)
    elif asked and action in ("answer", "unknown"):
        answer = UNKNOWN if action == "unknown" else values.get("value", "")
        if answer:
            values[f"a_{asked}"] = answer
            values[f"c_{asked}"] = values.get("confidence", "1.0")
            if asked not in order:
                order.append(asked)

    answers = {k: values[f"a_{k}"] for k in order if f"a_{k}" in values}
    confidence = {k: values.get(f"c_{k}", "1.0") for k in answers}
    try:
        state = consult(answers, confidence)
        rules = _rules(store)
    except ValueError as error:
        return _page("/", "Consultation", _error(str(error)) + '<p><a href="/">Start again</a></p>')

    carried = {"order": ",".join(answers)}
    for key in answers:
        carried[f"a_{key}"] = answers[key]
        carried[f"c_{key}"] = confidence[key]

    body = ""
    if state.question:
        body += _question(state, carried, notice=action == "answer" and not values.get("value"))
    else:
        started = time.perf_counter()
        report = run_porondam_analysis(**state.facts, custom_rules=rules, allow_incomplete=True)
        elapsed = (time.perf_counter() - started) * 1000
        body += (
            f'<form method="post" action="/consult">{_hidden(carried)}<div class="row">'
            '<button class="plain" name="action" value="back">Change last answer</button>'
            '<a href="/">Start a new consultation</a></div></form>'
        )
        body += _result(report, rules, state, elapsed, known=state.facts)

    body += _reasoning_so_far(state, answers, confidence)
    return _page("/", "Consultation", body)


def _question(state: State, carried: Dict[str, str], notice: bool) -> str:
    question = state.question
    choices = []
    for option in question.options:
        extra = f" ({NAKSHATRAS[option][0]})" if question.attribute == "nakshatra" else ""
        choices.append(
            f'<label><input type="radio" name="value" value="{option}"> {option}{extra}</label>'
        )
    levels = "".join(
        f'<option value="{value}">{label} ({float(value) * 100:.0f}%)</option>'
        for value, label in CONFIDENCE_LEVELS.items()
    )
    if question.attribute == "nakshatra":
        reason = (
            "You did not know an attribute that can be deduced from the birth star, so the "
            "system is asking for the birth star instead."
        )
    else:
        reason = WHY_EXPLANATIONS[question.attribute]
    chain = "".join(f"<li>{escape(step)}</li>" for step in question.goal_chain)
    warning = '<p class="notice">Choose an answer, or press “I don’t know”.</p>' if notice else ""
    carried = {**carried, "asked": question.key}
    back = (
        '<button class="plain" name="action" value="back">Back</button>'
        if carried["order"] else ""
    )
    return (
        f'{warning}<form class="card" method="post" action="/consult">{_hidden(carried)}'
        f"<h2>{escape(question.text)}</h2>"
        f'<div class="choices">{"".join(choices)}</div>'
        f'<label>How sure are you?<select name="confidence">{levels}</select></label>'
        '<div class="row">'
        '<button type="submit" name="action" value="answer">Answer</button>'
        '<button class="plain" type="submit" name="action" value="unknown">I don’t know</button>'
        f"{back}</div>"
        "<details><summary>Why are you asking this?</summary>"
        f"<p>{escape(reason)}</p><p>Current chain of goals:</p><ol>{chain}</ol></details></form>"
    )


def _reasoning_so_far(state: State, answers: Dict[str, str], confidence: Dict[str, str]) -> str:
    current = state.question.goal_chain[-1] if state.question else ""
    goals = _table(
        ("Goal", "Status", "Detail"),
        [
            (
                escape(f"Establish {_label(g['key'])}"),
                f'<span class="tag {g["status"]}">{g["status"]}</span>',
                escape(g["detail"] or ("being pursued" if current and _label(g["key"]).lower() in current.lower() else "")),
            )
            for g in state.goals
        ],
    )
    given = _table(
        ("Question", "Your answer", "Confidence"),
        [
            (
                escape(_label(k)),
                escape("I don't know" if v == UNKNOWN else v),
                "—" if v == UNKNOWN else escape(CONFIDENCE_LEVELS.get(confidence[k], "Certain")),
            )
            for k, v in answers.items()
        ],
    ) if answers else "<p>No answers yet.</p>"
    deductions = _list(state.derivations) if state.derivations else "<p>None yet.</p>"
    opened = " open" if state.question else ""
    return (
        f"<details class=\"card\"{opened}><summary>Reasoning so far (backward chaining)</summary>"
        f"<h2>Goals</h2>{goals}<h2>Answers</h2>{given}<h2>Deductions</h2>{deductions}</details>"
    )


# ------------------------------------------------------------------------------
# Quick check page (all inputs at once)
# ------------------------------------------------------------------------------
def _select(name: str, label: str, options: tuple, optional: bool, selected: str) -> str:
    placeholder = "Not known" if optional else "Select…"
    items = [f'<option value="">{placeholder}</option>']
    for option in options:
        mark = " selected" if option == selected else ""
        items.append(f'<option value="{option}"{mark}>{option}</option>')
    required = "" if optional else " required"
    return (
        f'<label>{label}<select name="{name}"{required}>{"".join(items)}</select></label>'
    )


def _form(values: Dict[str, str]) -> str:
    groups = []
    for key, title, optional in ATTRIBUTE_TITLES:
        suffix = " (optional)" if optional else ""
        selects = "".join(
            _select(f"{who}_{key}", who.title(), OPTIONS[key], optional, values.get(f"{who}_{key}", ""))
            for who in PEOPLE
        )
        groups.append(
            f"<fieldset><legend>{title}{suffix}</legend>"
            f'<div class="pair">{selects}</div>'
            f"<details><summary>Why is this asked?</summary>"
            f"<p>{escape(WHY_EXPLANATIONS[key])}</p></details></fieldset>"
        )
    return (
        '<form method="post" action="/quick#result">'
        f'{"".join(groups)}<button class="wide" type="submit">Check compatibility</button></form>'
    )


def render_page(
    values: Optional[Dict[str, str]] = None, store: Optional[KnowledgeStore] = None
) -> str:
    """Build the quick-check page; when form values are given, include the result."""
    outcome = ""
    if values is not None:
        fields = {name: values.get(name, "") for name in FIELDS}
        try:
            rules = _rules(store)
            started = time.perf_counter()
            report = run_porondam_analysis(**fields, custom_rules=rules)
            elapsed = (time.perf_counter() - started) * 1000
            known = {k: v.strip().capitalize() for k, v in fields.items() if v.strip()}
            outcome = _result(report, rules, elapsed_ms=elapsed, known=known)
        except ValueError as error:
            outcome = _error(str(error))
    intro = "<p>Enter both partners' details at once. Use Consultation if some are unknown.</p>"
    return _page("/quick", "Quick check", intro + _form(values or {}) + outcome)


# ------------------------------------------------------------------------------
# Knowledge base page
# ------------------------------------------------------------------------------
def render_knowledge(store: KnowledgeStore) -> str:
    built_in = []
    for name, member in inspect.getmembers(PorondamAnalyzer):
        if name in RULE_TEXT:
            built_in.append((member.salience, name, RULE_TEXT[name]))
    rows = [
        (escape(name), escape(text), str(salience))
        for salience, name, text in sorted(built_in, key=lambda r: (-r[0], r[1]))
    ]
    learned = [
        (escape(r["name"]), escape(describe_rule(r)), "on" if r["enabled"] else "off")
        for r in store.rules()
    ]
    learned_html = (
        _table(("Name", "Rule", "State"), learned)
        if learned else '<p>None yet. Add one on the <a href="/learn">Learning</a> page.</p>'
    )
    stars = _table(
        ("Nakshatra", "Sinhala", "Gana", "Nadi", "Rajju"),
        [(name, *values) for name, values in NAKSHATRAS.items()],
    )
    why = "".join(
        f"<h2>{key.title()}</h2><p>{escape(WHY_EXPLANATIONS[key])}</p>" for key in PORONDAMS
    )
    body = (
        "<p>The knowledge is held separately from the inference engine: production rules, "
        "domain facts, and rules acquired from an expert.</p>"
        f"<h2>Built-in production rules ({len(rows)})</h2>{_table(('Rule', 'IF … THEN …', 'Salience'), rows)}"
        f"<h2>Learned rules ({len(learned)})</h2>{learned_html}"
        f"<details class='card'><summary>Birth star facts used for deduction</summary>{stars}</details>"
        f"<details class='card'><summary>Domain explanations</summary>{why}</details>"
    )
    return _page("/knowledge", "Knowledge base", body)


# ------------------------------------------------------------------------------
# Learning page (knowledge acquisition and rule induction)
# ------------------------------------------------------------------------------
def render_learning(store: KnowledgeStore, message: str = "") -> str:
    try:
        rules, cases = store.rules(), store.cases()
        suggestions = store.suggest_rules()
    except ValueError as error:
        return _page("/learn", "Learning", _error(str(error)))

    existing = []
    for rule in rules:
        buttons = (
            f'<form method="post" action="/learn/toggle">{_hidden({"id": rule["id"]})}'
            f'<button class="plain">{"Turn off" if rule["enabled"] else "Turn on"}</button></form> '
            f'<form method="post" action="/learn/delete">{_hidden({"id": rule["id"]})}'
            '<button class="plain">Delete</button></form>'
        )
        existing.append((
            escape(rule["name"]),
            f'{escape(describe_rule(rule))}<br><span class="muted">{escape(rule["note"])} '
            f'· source: {escape(rule["source"])} · {"on" if rule["enabled"] else "off"}</span>',
            buttons,
        ))
    existing_html = _table(("Name", "Rule", ""), existing) if existing else "<p>No learned rules yet.</p>"

    proposed = "".join(
        f'<div class="card"><b>{escape(describe_rule(s))}</b>'
        f'<p>{escape(s["note"])} Support: {s["support"]} cases · confidence {s["confidence"] * 100:.0f}%.</p>'
        f'<form method="post" action="/learn/approve">{_hidden({"name": s["name"]})}'
        "<button>Approve and add rule</button></form></div>"
        for s in suggestions
    ) or (
        f"<p>No suggestions. One appears when at least {MIN_SUPPORT} saved cases share a value pair "
        f"and {MIN_AGREEMENT * 100:.0f}% of them disagree with the system in the same direction.</p>"
    )

    field_options = "".join(f'<option value="{f}">{escape(_label(f))}</option>' for f in FIELDS)
    value_groups = "".join(
        f'<optgroup label="{key.title()}">'
        + "".join(f'<option value="{key}:{v}">{v}</option>' for v in OPTIONS[key])
        + "</optgroup>"
        for key in PORONDAMS
    )
    conditions = "".join(
        '<div class="pair">'
        f'<label>{"IF" if i == 0 else "AND (optional)"}<select name="field{i}"><option value="">—</option>{field_options}</select></label>'
        f'<label>equals<select name="value{i}"><option value="">—</option>{value_groups}</select></label></div>'
        for i in range(MAX_CONDITIONS)
    )
    effects = "".join(f'<option value="{k}">{v}</option>' for k, v in EFFECTS.items())
    add_form = (
        '<form class="card" method="post" action="/learn/rule">'
        '<label>Rule name<input type="text" name="name" maxlength="200" required></label>'
        f"{conditions}"
        f'<div class="pair"><label>THEN<select name="effect">{effects}</select></label>'
        '<label>Points (-20 to 20, for score adjustment)<input type="number" name="points" min="-20" max="20" value="10"></label></div>'
        '<label>Reason shown to users<input type="text" name="note" maxlength="200" required></label>'
        '<div class="row"><button>Add rule</button></div></form>'
    )

    case_rows = [
        (
            str(i),
            escape(", ".join(f"{_label(k)}: {v}" for k, v in c["facts"].items())),
            escape(VERDICT_CLASSES.get(c["expert"], c["expert"])),
        )
        for i, c in enumerate(cases, 1)
    ]
    cases_html = (
        _table(("#", "Facts", "Expert verdict"), case_rows)
        + '<form method="post" action="/learn/clear"><div class="row"><button class="plain">Delete all cases</button></div></form>'
        if cases else "<p>No cases yet. Save one from any result with “Expert review”.</p>"
    )

    notice = f'<p class="notice">{escape(message)}</p>' if message else ""
    body = (
        f"{notice}<p>The system acquires knowledge in two ways: an expert writes a rule, or the "
        "system proposes one from reviewed cases and a human approves it. New rules take effect "
        "on the next consultation.</p>"
        f"<h2>1. Add a rule</h2>{add_form}"
        f"<h2>2. Rules proposed by the system</h2>{proposed}"
        f"<h2>Learned rules ({len(rules)})</h2>{existing_html}"
        f"<h2>Reviewed cases ({len(cases)})</h2>{cases_html}"
    )
    return _page("/learn", "Learning", body)


def apply_learning_action(path: str, values: Dict[str, str], store: KnowledgeStore) -> str:
    """Carry out one knowledge-base change and return a confirmation message."""
    if path == "/learn/rule":
        conditions: Dict[str, str] = {}
        for i in range(MAX_CONDITIONS):
            name, raw = values.get(f"field{i}", ""), values.get(f"value{i}", "")
            if not name and not raw:
                continue
            kind, _, value = raw.partition(":")
            if not name or name.split("_", 1)[-1] != kind:
                raise ValueError(f"Condition {i + 1}: choose a value that belongs to the chosen attribute.")
            if name in conditions:
                raise ValueError(f"Condition {i + 1}: {_label(name)} is already used.")
            conditions[name] = value
        effect = values.get("effect", "")
        try:
            points = int(values.get("points") or 0) if effect == "adjust" else 0
        except ValueError:
            raise ValueError("Points must be a whole number.") from None
        rule = store.add_rule(
            values.get("name", ""), conditions, effect, values.get("note", ""), points
        )
        return f"Added rule '{rule['name']}'."
    if path == "/learn/approve":
        for suggestion in store.suggest_rules():
            if suggestion["name"] == values.get("name"):
                store.add_rule(
                    suggestion["name"], suggestion["conditions"], suggestion["effect"],
                    suggestion["note"], suggestion["points"], source="induced from cases",
                )
                return f"Approved and added '{suggestion['name']}'."
        raise ValueError("That suggestion is no longer available.")
    if path == "/learn/toggle":
        store.toggle_rule(values.get("id", ""))
        return "Rule updated."
    if path == "/learn/delete":
        store.delete_rule(values.get("id", ""))
        return "Rule deleted."
    if path == "/learn/case":
        store.add_case(values, values.get("expert", ""))
        return "Case saved."
    if path == "/learn/clear":
        store.clear_cases()
        return "All cases deleted."
    raise ValueError("Unknown action.")


# ------------------------------------------------------------------------------
# ES qualities page
# ------------------------------------------------------------------------------
QUALITIES = (
    ("Knowledge base", "/knowledge", "Knowledge base", "IF-THEN rules and birth star facts."),
    ("Inference engine: forward chaining", "/quick", "Any result", "Open “Actual rule firing order”."),
    ("Inference engine: backward chaining", "/", "Consultation", "Open “Reasoning so far” to watch goals and sub-goals."),
    ("Asks its own questions", "/", "Consultation", "One question at a time; irrelevant ones are skipped."),
    ("WHY explanation", "/", "Consultation", "“Why are you asking this?” shows the goal chain."),
    ("HOW explanation", "/quick", "Any result", "“How this was decided” and the rule trace."),
    ("WHY NOT explanation", "/quick", "Any result", "“Why not a better result?”"),
    ("Makes deductions", "/", "Consultation", "Answer “I don’t know” to Gana, then give the birth star."),
    ("Gets new data", "/", "Consultation", "Collects answers, then asks follow-ups when data is missing."),
    ("Incomplete information", "/", "Consultation", "Answer “I don’t know”; heuristics and warnings apply."),
    ("Uncertainty handling", "/", "Consultation", "Choose how sure you are; see evidence confidence."),
    ("Conflict resolution", "/quick", "Quick check", "Give both partners the same Nadi with otherwise good values."),
    ("Alternative outcomes", "/quick", "Any result", "Leave Rashi unknown and open “What could missing information change?”"),
    ("Knowledge acquisition", "/learn", "Learning", "Add, switch off or delete rules."),
    ("Learns new rules", "/learn", "Learning", "Save three disagreeing cases, then approve the proposal."),
    ("Working memory", "/quick", "Any result", "Open “Working memory after inference”."),
    ("Consistency and speed", "/quick", "Any result", "Same facts and rules give the same verdict; time is shown."),
    ("Domain specificity", "/knowledge", "Knowledge base", "Covers only four Porondams."),
    ("User-friendly interface", "/", "All pages", "Plain-language questions, colour-coded reasons."),
)

LIMITATIONS = (
    "It has no common sense and cannot judge anything outside its rules.",
    "It models four of the traditional twenty Porondams.",
    "Induced rules are simple correlations from a few cases, so a human must approve them.",
    "The certainty factor is a score ratio and the evidence confidence is a heuristic; neither is a probability.",
    "It supports a human astrologer and does not replace one.",
)


def render_qualities() -> str:
    rows = [
        (escape(name), f'<a href="{href}">{where}</a>', escape(how))
        for name, href, where, how in QUALITIES
    ]
    body = (
        "<p>Where to see each expert system quality in this application.</p>"
        f"{_table(('Quality', 'Where', 'How to demonstrate it'), rows)}"
        f"<h2>Limitations</h2>{_list(LIMITATIONS)}"
    )
    return _page("/qualities", "ES qualities", body)


# ------------------------------------------------------------------------------
# Server
# ------------------------------------------------------------------------------
class PorondamHandler(BaseHTTPRequestHandler):
    """Route page requests; knowledge changes are accepted only from this site."""

    store = KnowledgeStore(DEFAULT_STORE)

    def _local_request(self) -> bool:
        """Reject requests aimed at another host name or posted from another site."""
        host = self.headers.get("Host", "")
        if urlsplit(f"//{host}").hostname not in ("127.0.0.1", "localhost"):
            return False
        origin = self.headers.get("Origin")
        return origin is None or urlsplit(origin).netloc == host

    def do_GET(self) -> None:
        if not self._local_request():
            self.send_error(403)
            return
        url = urlsplit(self.path)
        try:
            if url.path == "/":
                page = render_consultation(store=self.store)
            elif url.path == "/quick":
                page = render_page(store=self.store)
            elif url.path == "/knowledge":
                page = render_knowledge(self.store)
            elif url.path == "/learn":
                page = render_learning(self.store)
            elif url.path == "/qualities":
                page = render_qualities()
            else:
                self.send_error(404)
                return
        except ValueError as error:
            page = _page(url.path, "Error", _error(str(error)))
        self._send(page)

    def do_POST(self) -> None:
        if not self._local_request():
            self.send_error(403)
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self.send_error(411)
            return
        if not 0 <= length <= MAX_BODY_BYTES:
            self.send_error(413)
            return
        body = self.rfile.read(length).decode("utf-8", errors="replace")
        values = {k: v[0] for k, v in parse_qs(body).items()}
        path = urlsplit(self.path).path
        if path == "/consult":
            self._send(render_consultation(values, self.store))
        elif path == "/quick":
            self._send(render_page(values, self.store))
        elif path.startswith("/learn/"):
            try:
                message = apply_learning_action(path, values, self.store)
            except ValueError as error:
                message = str(error)
            self._send(render_learning(self.store, message))
        else:
            self.send_error(404)

    def _send(self, page: str) -> None:
        data = page.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main() -> None:
    parser = argparse.ArgumentParser(description="Porondam Expert System web interface")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on.")
    parser.add_argument("--store", type=Path, default=DEFAULT_STORE,
                        help="File holding learned rules and reviewed cases.")
    args = parser.parse_args()

    PorondamHandler.store = KnowledgeStore(args.store)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), PorondamHandler)
    print(f"Porondam web UI running at http://127.0.0.1:{args.port} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
~~~~~~

### test_porondam.py

<!-- FILE: test_porondam.py -->
~~~~~~python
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
        for key in ("gana", "nadi", "rashi", "rajju"):
            self.assertIn(key, WHY_EXPLANATIONS)
            self.assertTrue(len(WHY_EXPLANATIONS[key]) > 20)


if __name__ == "__main__":
    unittest.main()
~~~~~~

### test_web_ui.py

<!-- FILE: test_web_ui.py -->
~~~~~~python
"""Unit tests for the Porondam web interface."""

import unittest

from web_ui import render_page

VALID = {
    "boy_gana": "Deva",
    "girl_gana": "Manusha",
    "boy_nadi": "Mula",
    "girl_nadi": "Antya",
    "boy_rashi": "Cancer",
    "girl_rashi": "Scorpio",
}


class TestWebUi(unittest.TestCase):
    def test_empty_form_has_all_inputs_and_no_result(self) -> None:
        page = render_page()
        for key in ("gana", "nadi", "rashi", "rajju"):
            self.assertIn(f'name="boy_{key}"', page)
            self.assertIn(f'name="girl_{key}"', page)
        self.assertNotIn('id="result"', page)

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


if __name__ == "__main__":
    unittest.main()
~~~~~~

### test_expert_features.py

<!-- FILE: test_expert_features.py -->
~~~~~~python
"""Tests for backward chaining, deduction, uncertainty and learning."""

import tempfile
import unittest
from collections import Counter
from pathlib import Path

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
        self.assertEqual(question.key, "boy_gana")
        self.assertIn("Gana", question.goal_chain[1])

    def test_unknown_attribute_leads_to_nakshatra_then_deduction(self) -> None:
        state = consult({"boy_gana": UNKNOWN})
        self.assertEqual(state.question.key, "boy_nakshatra")
        state = consult({"boy_gana": UNKNOWN, "boy_nakshatra": "Ashwini"})
        self.assertEqual(state.facts["boy_gana"], "Deva")
        self.assertEqual(state.sources["boy_gana"], "deduced")
        # Nadi and Rajju now follow from the star, so they are never asked.
        self.assertEqual(state.question.key, "girl_gana")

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
        self.assertIn("What is the boy&#x27;s Gana?", first)
        second = render_consultation(
            {"asked": "boy_gana", "action": "unknown"}, self.store
        )
        self.assertIn("birth star", second)
        back = render_consultation(
            {"order": "boy_gana", "a_boy_gana": "unknown", "action": "back"}, self.store
        )
        self.assertIn("What is the boy&#x27;s Gana?", back)


if __name__ == "__main__":
    unittest.main()
~~~~~~

### README.md

<!-- FILE: README.md -->
~~~~~~markdown
# Traditional Sri Lankan Porondam Expert System

A rule-based Expert System built with **Python (3.9)** and **Experta** (a CLIPS-inspired forward-chaining shell) for traditional Sri Lankan astrological matchmaking (*Porondam*).

## Project Structure

- `porondam_es.py` — Complete Expert System (Fact schemas, Knowledge Base, Experta forward-chaining Inference Engine, Conflict Resolution, Uncertainty Handling, `WHY`/`HOW` Explanation Facility, and CLI).
- `web_ui.py` — Web interface (standard library only): Consultation, Quick check, Knowledge base, Learning and ES qualities pages.
- `consultation.py` — Backward-chaining questioning, deduction from the birth star, evidence confidence, why-not and what-if explanations.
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
~~~~~~

### academic_report_skill.md

<!-- FILE: academic_report_skill.md -->
~~~~~~markdown
# Expert System Academic Report Skill

You are a university-level Academic Assistant specialized in Artificial Intelligence, Knowledge Engineering, and Cognitive Systems.

## Context & Theoretical Definitions (Aligned with Lecture Notes)
When assisting the user with their assignment report or viva/presentation, map the implementation (`porondam_es.py`, `consultation.py`, `knowledge.py`, `web_ui.py`) directly to these core Expert System concepts:

1. **Problem-Solving Classification (Analysis vs. Synthesis):**
   - Classify this project as an **Analysis (Classification / Evaluation)** task. It takes known partner attributes (`MatchInput`) and classifies the relationship into graded compatibility verdicts rather than constructing a plan or schedule from scratch.

2. **Knowledge Representation (`IF-THEN` Rules & Fact Templates):**
   - Point to `MatchInput`, `PorondamResult`, `CriticalDosha`, and `ConflictOverride` as structured **Fact schemas** in Working Memory.
   - Point to `@Rule(...)` methods inside `PorondamAnalyzer` as modular symbolic **IF-THEN production rules** encoding Sri Lankan astrological domain knowledge (*Gana*, *Nadi*, *Rashi*, *Rajju*).

3. **Inference Engine (Forward Chaining & Rete Algorithm):**
   - Explain that **Experta** uses the **Rete pattern-matching algorithm** to perform **data-driven forward chaining**: asserting `MatchInput` triggers matching Porondam rules, which assert `PorondamResult` and `CriticalDosha` facts into Working Memory, triggering collector, conflict-resolution, and synthesis rules.

4. **Conflict Resolution (`salience` & Critical Dosha Overrides):**
   - Explain how Experta schedules rule firing via **`salience` priorities**:
     - Domain evaluation rules (`salience` 30 -> 15) run first.
     - Learned rules (`salience=10`) run next.
     - Fact collectors (`salience=5`) gather Working Memory outcomes.
     - `resolve_critical_dosha_conflict` (`salience=-5`) enforces domain priority when critical *Nadi Dosha* or *Rajju Dosha* facts exist, preventing a naive high score from issuing an unreserved recommendation.
     - `final_recommendation` (`salience=-10`) runs last to synthesize the verdict.

5. **Handling Incomplete Information:**
   - Point to `evaluate_missing_rashi` using Experta's `NOT(MatchInput(boy_rashi=W(), girl_rashi=W()))` pattern: when Zodiac data is missing, the Expert System applies a neutral half-mark heuristic (`10/20`) rather than crashing or rejecting the case.
   - `evaluate_missing_gana` also applies `10/20`. `evaluate_missing_nadi` and `evaluate_missing_rajju` exclude the item from the score and warn that its Dosha cannot be ruled out. Missing Gana and Nadi are accepted only with `allow_incomplete=True` (the Consultation page).
   - An unknown *Nadi* turns a high verdict into `PROVISIONAL MATCH`; if nothing can be evaluated the verdict is `INSUFFICIENT INFORMATION`.

6. **Uncertainty Handling:**
   - Relate the **Compatibility Certainty Factor (%)** calculation (`earned_score / max_score * 100`) and multi-tier verdicts (`HIGHLY RECOMMENDED`, `CONDITIONAL MATCH`, `AVERAGE MATCH`, `NOT RECOMMENDED`) to reasoning under partial/uncertain evidence.
   - **Evidence confidence** (`evidence_confidence()`): the user rates each answer Certain (1.0), Fairly sure (0.8) or Unsure (0.5). Each Porondam takes the lower value of its two facts (0 if missing), and the page shows the average. This is inspired by MYCIN's minimum rule for combined conditions; it is a heuristic, not a probability or the full MYCIN calculus.

7. **Explanation Facility (`WHY` and `HOW`):**
   - **`WHY` Facility:** `WHY_EXPLANATIONS` + `prompt_with_why()` let users ask `why` or `?` during data entry to understand why an astrological attribute matters.
   - In the web UI, *Why are you asking this?* also shows the current chain of goals (`Question.goal_chain`).
   - **`HOW` Facility:** `AnalysisReport.explanations` and `AnalysisReport.rule_trace` explain *how* every rule contributed to the final conclusion. `AnalysisReport.firing_log` records the actual agenda firing order and `AnalysisReport.working_memory` the final facts.
   - **`WHY NOT` and `WHAT IF`:** `why_not_higher()` lists what kept the result from a better verdict; `what_if()` tries every value of a missing attribute.

8. **Backward Chaining & Dynamic Questioning:**
   - `consult()` in `consultation.py` works from the goal to evaluate each Porondam, asks one question at a time, and when an attribute is unknown pursues the sub-goal of finding the *Nakshatra*. It skips a partner's question when that Porondam can no longer be evaluated.
   - State clearly that this is a small goal-driven questioner written in Python with a fixed goal order. Experta itself provides only the forward chaining, so the system is a **hybrid**.

9. **Deduction and Consistency Checking:**
   - `derive()` uses the `NAKSHATRAS` table to deduce *Gana*, *Nadi* and *Rajju* (not *Rashi*, because some Nakshatras span two signs). A direct answer that contradicts the birth star raises a warning and the direct answer is used.

10. **Knowledge Acquisition and Learning:**
    - An expert adds, disables or deletes rules on the Learning page. `build_engine()` compiles each enabled rule into a real Experta `@Rule`, stored separately from the engine in `knowledge_store.json` (`KnowledgeStore`).
    - A learned rule can adjust the score, raise a critical Dosha, or give advice.
    - `suggest_rules()` performs simple **rule induction**: at least 3 reviewed cases sharing a value pair, with 80% disagreeing with the system in the same direction, produce a proposed +10 or -10 rule. A human must approve it.
    - Do not describe this as a trained machine learning model.

11. **Limitations (include in the report):**
    - No common sense; covers four of the traditional twenty Porondams; induced rules are correlations from few cases; neither percentage is a probability; it supports a human astrologer and does not replace one.
    - The *Nakshatra* table should be verified against a cited source before submission.

## Instructions for Assisting the User
- Read the relevant source and test files (`test_porondam.py`, `test_web_ui.py`, `test_expert_features.py`) before citing line numbers or symbol names.
- Use the **ES qualities** page of the web UI as the checklist for live demonstrations.
- Output report sections in clear, formal academic English suitable for an undergraduate AI/Expert Systems module.
- Emphasize the Sri Lankan cultural context (*Porondam*, *Nadi Dosha*, *Rajju Dosha*, *Shanthikarma*) and clear separation between Knowledge Base, Inference Engine, Working Memory, UI, and Explanation Facility.
- If asked for presentation slides, structure a concise slide-by-slide outline pairing each theoretical concept with the exact rule/function and the web page that demonstrates it.
~~~~~~

### script.md

<!-- FILE: script.md -->
~~~~~~markdown
# Demo video script: Porondam Expert System

Length: about 8 minutes. Each scene has **On screen** (what you do) and **Voice-over** (what you say).

## Before recording

1. In a terminal, go to the project folder and start the app with an empty demo store:

   ```bash
   .venv/bin/python web_ui.py --port 8002 --store demo_store.json
   ```

2. Open http://127.0.0.1:8002 in your browser.
3. If you recorded before, stop the app, delete `demo_store.json` and start again. Old rules change the results.
4. Open `architecture.png` in another window.
5. Set the browser zoom to about 125% and close other tabs and notifications.
6. Record the screen first and add the voice-over afterwards. It is easier to redo one scene.

---

## Scene 1: Introduction (0:00 – 0:30)

**On screen:** The Consultation page, showing the title and the five tabs.

**Voice-over:**
> This is the Porondam Expert System. In Sri Lanka, families often check Porondam, the astrological compatibility between two people, before a marriage. Our system captures part of that knowledge as rules. It asks questions, draws conclusions, explains its reasoning and can acquire new rules. It is built in Python using Experta, a rule-based expert system shell.

## Scene 2: Architecture (0:30 – 1:20)

**On screen:** Show `architecture.png`. Point to each box as you name it.

**Voice-over:**
> Here is the architecture. The user and the domain expert both work through the web interface. The consultation module decides which question to ask next, working backward from its goals. The inference engine uses forward chaining to apply the rules to the facts held in working memory. The knowledge base is made of birth star facts, built-in IF-THEN rules, and rules learned later. The knowledge acquisition module lets an expert add rules, and proposes rules from reviewed cases. The system analyses four Porondams: Gana, Nadi, Rashi and Rajju.

## Scene 3: Knowledge base (1:20 – 2:00)

**On screen:** Click **Knowledge base**. Scroll through the rule table. Open **Birth star facts used for deduction**.

**Voice-over:**
> The knowledge base page shows every rule in IF-THEN form with its salience, which is its priority. Rules with higher salience fire first. Below are the facts for the twenty-seven birth stars, or Nakshatras. The knowledge is kept separate from the inference engine, so rules can be added without changing how the engine reasons.

## Scene 4: Consultation (2:00 – 3:50)

**On screen:** Click **Consultation**. Open **Why are you asking this?** before answering. Then answer in this order.

| Question asked | Your action |
|---|---|
| Boy's Gana | Press **I don't know** |
| Boy's birth star | Choose **Ashwini**, press **Answer** |
| Girl's Gana | Choose **Manusha**, set **Fairly sure**, press **Answer** |
| Girl's Nadi | **Antya** |
| Boy's Rashi | **Cancer** |
| Girl's Rashi | **Scorpio** |
| Girl's Rajju | Press **I don't know** |
| Girl's birth star | Press **I don't know** |

Pause after the second answer and show **Reasoning so far**.

**Voice-over (while answering):**
> In a consultation the system asks one question at a time. I can ask why. It shows the chain of goals behind this question: to recommend a match it must evaluate Gana Porondam, so it needs the boy's Gana.
>
> Suppose I don't know it. The system does not give up. It sets a new sub-goal and asks for the birth star. From Ashwini it deduces the Gana, and also the Nadi and Rajju, so it never asks me for those. This is backward chaining.
>
> I can also say how sure I am. Here I am only fairly sure of the girl's Gana. For the girl's Rajju, neither the value nor the birth star is known.

**On screen:** Scroll slowly through the result: verdict, **How this was decided**, **Facts the system deduced for itself**, **Why not a better result?**, **evidence confidence**. Open **What could missing information change?**

**Expected result:** Highly recommended, 50 / 60, 83.3%, evidence confidence 70%.

**Voice-over (on the result):**
> The match is highly recommended, with fifty out of sixty points. The system explains how it decided, Porondam by Porondam, and lists what it deduced for itself. It also explains why the result is not better: Gana lost ten points and Rajju could not be evaluated.
>
> There are two measures. The compatibility score says how well the couple match. The evidence confidence, seventy percent, says how far the input can be trusted. Finally, it tries all five possible values of the missing Rajju. Four keep the result high, and one would lower it to average.

## Scene 5: Contradiction and incomplete information (3:50 – 4:50)

**On screen:** Click **Consultation** to start again.

| Question asked | Your action |
|---|---|
| Boy's Gana | **Rakshasa** |
| Girl's Gana | **Rakshasa** |
| Boy's Nadi | **I don't know** |
| Boy's birth star | **Ashwini** |
| Girl's Nadi | **I don't know** |
| Girl's birth star | **I don't know** |
| Boy's Rashi | **Aries** |
| Girl's Rashi | **Leo** |
| Girl's Rajju | **Kantha** |

**Expected result:** A yellow contradiction warning, 60 / 60, **Provisional match**.

**Voice-over:**
> Now I give inconsistent information. I say the boy's Gana is Rakshasa, but his birth star, Ashwini, indicates Deva. The system notices the contradiction, warns me, and uses my direct answer.
>
> The girl's Nadi is unknown. Every Porondam that could be checked scored full marks, yet the system only gives a provisional match. A shared Nadi is a critical fault, and it cannot be ruled out. A good expert does not overstate a conclusion when important information is missing.

## Scene 6: Conflict resolution and the inference engine (4:50 – 5:50)

**On screen:** Click **Quick check**. Enter these values and press **Check compatibility**.

| | Boy | Girl |
|---|---|---|
| Gana | Deva | Deva |
| Nadi | Madhya | Madhya |
| Rashi | Aries | Leo |
| Rajju | Kantha | Pada |

Show the purple override line. Open **Inference engine trace**, **Actual rule firing order** and **Working memory after inference**.

**Expected result:** 60 / 80, 75%, **Conditional match**.

**Voice-over:**
> Quick check takes all the facts at once. This couple scores seventy-five percent, which would normally be highly recommended. However, they share the same Nadi, a critical fault called Nadi Dosha. The conflict resolution rule overrides the score and gives only a conditional match, advising traditional remedies.
>
> We can look inside the engine. This is the actual order in which the rules fired, following their salience. This is working memory, holding the input facts and the facts the rules created along the way. This is forward chaining, from facts to a conclusion.

## Scene 7: Learning new knowledge (5:50 – 7:20)

**On screen (part A):** In **Quick check**, enter these values, leave Rajju as **Not known**, and check.

| | Boy | Girl |
|---|---|---|
| Gana | Rakshasa | Deva |
| Nadi | Adi | Antya |
| Rashi | Aries | Cancer |

**Expected result:** 25 / 60, 41.7%, **Not recommended**.

At the bottom, under **Expert review**, choose **Highly recommended** and press **Save this case**. Repeat the same entry and save **two more times**, three in total. Cut the repeats out of the video.

**Voice-over:**
> An expert also learns. Here the system says not recommended. Suppose a human expert disagrees. I record the expert's verdict. We now do this for three such cases.

**On screen (part B):** Click **Learning**. Show **Rules proposed by the system**. Press **Approve and add rule** on the **first** proposal (boy gana = Rakshasa AND girl gana = Deva).

**Voice-over:**
> The system has noticed a pattern: the expert rated all three cases higher than it did. It proposes new rules, with the number of supporting cases and the confidence. It does not add them by itself. Because these cases share several values, it makes several proposals, and the expert must judge which one is right. I approve the Gana rule.

**On screen (part C):** Still on **Learning**, fill in **Add a rule**:

- Rule name: `Fire and Water caution`
- IF: **Boy's Rashi** equals **Aries**
- AND: **Girl's Rashi** equals **Cancer**
- THEN: **Give advice only**
- Reason: `Ask an astrologer to review this sign pair.`

Press **Add rule**. Then run the same Quick check again. Scroll to the learned rule lines and **Recommended next steps**.

**Expected result:** 35 / 60, 58.3%, **Average match**, with the advice shown.

**Voice-over:**
> An expert can also write a rule directly. When I run the same case again, both new rules fire. The score rises from twenty-five to thirty-five, the verdict changes to average match, and the new advice appears. This is simple rule induction with human approval, not a trained machine learning model.

**On screen (part D):** Open **Learning** and press **Turn off** on one learned rule.

**Voice-over:**
> Any learned rule can be switched off or deleted, so the expert stays in control.

## Scene 8: Qualities, limitations and close (7:20 – 8:00)

**On screen:** Click **ES qualities**. Scroll through the table to the limitations.

**Voice-over:**
> This page summarises the expert system qualities and where to see each one. The system also has limits. It has no common sense. It covers four of the twenty traditional Porondams. Its percentages are not probabilities. It is designed to support a human astrologer, not to replace one. Thank you.

---

## Coverage checklist

| Quality | Scene |
|---|---|
| Knowledge base, separate from the engine | 2, 3 |
| User interface | 1 to 8 |
| Asks questions, WHY explanation | 4 |
| Backward chaining and deduction | 4 |
| Uncertainty handling | 4 |
| HOW, WHY NOT and what-if explanations | 4 |
| Consistency checking | 5 |
| Incomplete information | 4, 5 |
| Conflict resolution | 6 |
| Forward chaining, firing order, working memory | 6 |
| Learning and knowledge acquisition | 7 |
| Domain limits | 8 |

## Check before submitting

- Verify the birth star table against a source you can cite.
- Change "our system" to "my system" if this is individual work.
~~~~~~

### architecture.svg

<!-- FILE: architecture.svg -->
~~~~~~xml
<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1100" viewBox="0 0 1600 1100" font-family="Helvetica, Arial, sans-serif">
<rect width="1600" height="1100" fill="#ffffff"/>
<text x="800" y="42" font-size="30" font-weight="700" fill="#1f2937" text-anchor="middle">Porondam Expert System: Architecture</text>
<rect x="330" y="70" width="360" height="74" rx="12" fill="#f1f5f9" stroke="#475569" stroke-width="2"/>
<text x="510.0" y="100" font-size="20" font-weight="700" fill="#1f2937" text-anchor="middle">User (couple or family)</text>
<rect x="910" y="70" width="360" height="74" rx="12" fill="#f1f5f9" stroke="#475569" stroke-width="2"/>
<text x="1090.0" y="100" font-size="20" font-weight="700" fill="#1f2937" text-anchor="middle">Domain expert (astrologer)</text>
<rect x="150" y="200" width="1300" height="130" rx="12" fill="#fff7ed" stroke="#c2410c" stroke-width="2"/>
<text x="800.0" y="230" font-size="20" font-weight="700" fill="#1f2937" text-anchor="middle">User Interface</text>
<text x="800.0" y="252" font-size="15" font-weight="400" fill="#c2410c" text-anchor="middle">web_ui.py</text>
<text x="800.0" y="280" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Web pages: Consultation · Quick check · Knowledge base · Learning · ES qualities</text>
<text x="800.0" y="304" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Command line interface (porondam_es.py) calls the inference engine directly</text>
<path d="M510 144V198" fill="none" stroke="#475569" stroke-width="2"/><polygon fill="#475569" points="510.0,198.0 504.0,186.0 516.0,186.0"/><polygon fill="#475569" points="510.0,144.0 516.0,156.0 504.0,156.0"/>
<text x="522" y="177" font-size="15" font-weight="400" fill="#475569" text-anchor="start">answers / results</text>
<path d="M1090 144V198" fill="none" stroke="#475569" stroke-width="2"/><polygon fill="#475569" points="1090.0,198.0 1084.0,186.0 1096.0,186.0"/><polygon fill="#475569" points="1090.0,144.0 1096.0,156.0 1084.0,156.0"/>
<text x="1102" y="177" font-size="15" font-weight="400" fill="#475569" text-anchor="start">rules, reviews, approvals</text>
<rect x="60" y="400" width="430" height="220" rx="12" fill="#f5f3ff" stroke="#7c3aed" stroke-width="2"/>
<text x="275.0" y="430" font-size="20" font-weight="700" fill="#1f2937" text-anchor="middle">Consultation Module</text>
<text x="275.0" y="452" font-size="15" font-weight="400" fill="#7c3aed" text-anchor="middle">consultation.py</text>
<text x="275.0" y="480" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Backward chaining: picks the next question</text>
<text x="275.0" y="504" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Deduces facts from the birth star</text>
<text x="275.0" y="528" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Flags contradictions</text>
<text x="275.0" y="552" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Evidence confidence</text>
<text x="275.0" y="576" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Why not · What if · Next steps</text>
<rect x="585" y="400" width="430" height="220" rx="12" fill="#eff6ff" stroke="#2563eb" stroke-width="2"/>
<text x="800.0" y="430" font-size="20" font-weight="700" fill="#1f2937" text-anchor="middle">Inference Engine</text>
<text x="800.0" y="452" font-size="15" font-weight="400" fill="#2563eb" text-anchor="middle">porondam_es.py</text>
<text x="800.0" y="480" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Experta (Rete): forward chaining</text>
<text x="800.0" y="504" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Salience-based conflict resolution</text>
<text x="800.0" y="528" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Handles incomplete information</text>
<text x="800.0" y="552" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Builds HOW explanation and trace</text>
<text x="800.0" y="576" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Compiles learned rules</text>
<rect x="1110" y="400" width="430" height="220" rx="12" fill="#f0fdf4" stroke="#16a34a" stroke-width="2"/>
<text x="1325.0" y="430" font-size="20" font-weight="700" fill="#1f2937" text-anchor="middle">Knowledge Acquisition</text>
<text x="1325.0" y="452" font-size="15" font-weight="400" fill="#16a34a" text-anchor="middle">knowledge.py</text>
<text x="1325.0" y="480" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Expert adds, disables, deletes rules</text>
<text x="1325.0" y="504" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Saves reviewed cases</text>
<text x="1325.0" y="528" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Rule induction proposes new rules</text>
<text x="1325.0" y="552" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Human approval before adding</text>
<path d="M275 330V398" fill="none" stroke="#475569" stroke-width="2"/><polygon fill="#475569" points="275.0,398.0 269.0,386.0 281.0,386.0"/><polygon fill="#475569" points="275.0,330.0 281.0,342.0 269.0,342.0"/>
<text x="287" y="370" font-size="15" font-weight="400" fill="#475569" text-anchor="start">questions / answers</text>
<path d="M800 330V398" fill="none" stroke="#475569" stroke-width="2"/><polygon fill="#475569" points="800.0,398.0 794.0,386.0 806.0,386.0"/><polygon fill="#475569" points="800.0,330.0 806.0,342.0 794.0,342.0"/>
<text x="812" y="370" font-size="15" font-weight="400" fill="#475569" text-anchor="start">facts / report</text>
<path d="M1325 330V398" fill="none" stroke="#475569" stroke-width="2"/><polygon fill="#475569" points="1325.0,398.0 1319.0,386.0 1331.0,386.0"/><polygon fill="#475569" points="1325.0,330.0 1331.0,342.0 1319.0,342.0"/>
<text x="1337" y="370" font-size="15" font-weight="400" fill="#475569" text-anchor="start">manage knowledge</text>
<path d="M490 510H583" fill="none" stroke="#475569" stroke-width="2"/><polygon fill="#475569" points="583.0,510.0 571.0,516.0 571.0,504.0"/>
<text x="537" y="498" font-size="15" font-weight="400" fill="#475569" text-anchor="middle">facts</text>
<rect x="585" y="690" width="430" height="130" rx="12" fill="#fefce8" stroke="#ca8a04" stroke-width="2"/>
<text x="800.0" y="720" font-size="20" font-weight="700" fill="#1f2937" text-anchor="middle">Working Memory</text>
<text x="800.0" y="742" font-size="15" font-weight="400" fill="#ca8a04" text-anchor="middle">facts during one run</text>
<text x="800.0" y="770" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">MatchInput · PorondamResult</text>
<text x="800.0" y="794" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">CriticalDosha · ConflictOverride</text>
<path d="M800 620V688" fill="none" stroke="#475569" stroke-width="2"/><polygon fill="#475569" points="800.0,688.0 794.0,676.0 806.0,676.0"/><polygon fill="#475569" points="800.0,620.0 806.0,632.0 794.0,632.0"/>
<text x="812" y="660" font-size="15" font-weight="400" fill="#475569" text-anchor="start">assert / match</text>
<rect x="60" y="880" width="1480" height="190" rx="14" fill="none" stroke="#334155" stroke-width="2" stroke-dasharray="8 6"/>
<text x="800" y="908" font-size="20" font-weight="700" fill="#334155" text-anchor="middle">KNOWLEDGE BASE</text>
<rect x="90" y="925" width="430" height="125" rx="12" fill="#f8fafc" stroke="#334155" stroke-width="2"/>
<text x="305.0" y="955" font-size="20" font-weight="700" fill="#1f2937" text-anchor="middle">Birth Star Facts</text>
<text x="305.0" y="977" font-size="15" font-weight="400" fill="#334155" text-anchor="middle">knowledge.py</text>
<text x="305.0" y="1005" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">27 Nakshatras: Gana, Nadi, Rajju</text>
<rect x="585" y="925" width="430" height="125" rx="12" fill="#f8fafc" stroke="#334155" stroke-width="2"/>
<text x="800.0" y="955" font-size="20" font-weight="700" fill="#1f2937" text-anchor="middle">Built-in Rules</text>
<text x="800.0" y="977" font-size="15" font-weight="400" fill="#334155" text-anchor="middle">porondam_es.py</text>
<text x="800.0" y="1005" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">IF-THEN Porondam and conflict rules</text>
<rect x="1110" y="925" width="400" height="125" rx="12" fill="#f8fafc" stroke="#334155" stroke-width="2"/>
<text x="1310.0" y="955" font-size="20" font-weight="700" fill="#1f2937" text-anchor="middle">Learned Rules and Cases</text>
<text x="1310.0" y="977" font-size="15" font-weight="400" fill="#334155" text-anchor="middle">knowledge_store.json</text>
<text x="1310.0" y="1005" font-size="16" font-weight="400" fill="#1f2937" text-anchor="middle">Persist between runs</text>
<path d="M275 923V622" fill="none" stroke="#475569" stroke-width="2"/><polygon fill="#475569" points="275.0,622.0 281.0,634.0 269.0,634.0"/>
<text x="287" y="760" font-size="15" font-weight="400" fill="#475569" text-anchor="start">star facts</text>
<path d="M585 960C540 880 540 640 600 622" fill="none" stroke="#475569" stroke-width="2"/><polygon fill="#475569" points="600.0,622.0 590.2,631.2 586.8,619.7"/>
<text x="532" y="760" font-size="15" font-weight="400" fill="#475569" text-anchor="end">rules</text>
<path d="M1325 622V923" fill="none" stroke="#475569" stroke-width="2"/><polygon fill="#475569" points="1325.0,923.0 1319.0,911.0 1331.0,911.0"/><polygon fill="#475569" points="1325.0,622.0 1331.0,634.0 1319.0,634.0"/>
<text x="1337" y="760" font-size="15" font-weight="400" fill="#475569" text-anchor="start">save / load</text>
<path d="M1108 975C1050 930 1070 700 1000 622" fill="none" stroke="#475569" stroke-width="2"/><polygon fill="#475569" points="1000.0,622.0 1012.5,626.9 1003.5,634.9"/>
<text x="1066" y="760" font-size="15" font-weight="400" fill="#475569" text-anchor="start">learned rules</text>
</svg>
~~~~~~
