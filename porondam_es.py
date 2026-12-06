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

from astrology import BIRTH_PLACES, BirthProfile, calculate_birth_profile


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
    "birth_place": (
        "Birth place sets the local timezone (including historical Sri Lanka offset changes) "
        "needed to convert local birth time to Universal Time for the Moon chart."
    ),
    "birth_date": (
        "The Moon travels roughly 13.2 degrees per day across the 27 Nakshatras and 12 Rashis, "
        "so the birth date is needed to compute Nakshatra, Rashi, Gana, Nadi, and Rajju automatically."
    ),
    "birth_time": (
        "Exact birth time pinpoints the Moon's sidereal position so the system can derive "
        "Nakshatra, Rashi, Gana, Nadi, and Rajju without asking for all the other components."
    ),
    "nakshatra": (
        "When full birth date and time are unknown, the birth star (Nakshatra) allows the "
        "system to deduce Gana, Nadi, and Rajju directly."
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
    birth_profiles: Dict[str, BirthProfile] = field(default_factory=dict)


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
    boy_birth_date: Optional[str] = None,
    boy_birth_time: Optional[str] = None,
    boy_birth_place: Optional[str] = None,
    girl_birth_date: Optional[str] = None,
    girl_birth_time: Optional[str] = None,
    girl_birth_place: Optional[str] = None,
) -> AnalysisReport:
    """Run the Experta inference engine on a couple's attributes and return report.

    Each partner's attributes can come either from complete birth details
    (date + time + place) or from direct Porondam components. Gana and Nadi
    are required unless allow_incomplete is True.

    Raises:
        ValueError: if a required value is missing, or any supplied value is invalid.
    """
    birth_profiles: Dict[str, BirthProfile] = {}
    derived: Dict[str, str] = {}
    birth_inputs = {
        "boy": (boy_birth_date, boy_birth_time, boy_birth_place),
        "girl": (girl_birth_date, girl_birth_time, girl_birth_place),
    }
    for who, (b_date, b_time, b_place) in birth_inputs.items():
        if b_date and b_date.strip() and b_time and b_time.strip() and b_place and b_place.strip():
            profile = calculate_birth_profile(b_date, b_time, b_place)
            birth_profiles[who] = profile
            derived[f"{who}_gana"] = profile.gana
            derived[f"{who}_nadi"] = profile.nadi
            derived[f"{who}_rashi"] = profile.rashi
            derived[f"{who}_rajju"] = profile.rajju

    boy_gana = boy_gana if (boy_gana and boy_gana.strip()) else derived.get("boy_gana")
    girl_gana = girl_gana if (girl_gana and girl_gana.strip()) else derived.get("girl_gana")
    boy_nadi = boy_nadi if (boy_nadi and boy_nadi.strip()) else derived.get("boy_nadi")
    girl_nadi = girl_nadi if (girl_nadi and girl_nadi.strip()) else derived.get("girl_nadi")
    boy_rashi = boy_rashi if (boy_rashi and boy_rashi.strip()) else derived.get("boy_rashi")
    girl_rashi = girl_rashi if (girl_rashi and girl_rashi.strip()) else derived.get("girl_rashi")
    boy_rajju = boy_rajju if (boy_rajju and boy_rajju.strip()) else derived.get("boy_rajju")
    girl_rajju = girl_rajju if (girl_rajju and girl_rajju.strip()) else derived.get("girl_rajju")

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
    report.birth_profiles = birth_profiles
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

        if valid_options is None:
            return raw

        value = raw.capitalize()
        if value in valid_options:
            return value

        opts = "/".join(valid_options)
        print(f"Invalid input '{raw}'. Expected one of ({opts}), or type 'why'.")


def _prompt_validated(prompt_text: str, why_key: str, validator) -> str:
    """Prompt for a free-form birth field, validating with `validator`, or '' if skipped."""
    while True:
        raw = prompt_with_why(prompt_text, why_key, optional=True)
        if not raw:
            return ""
        try:
            validator(raw)
            return raw
        except ValueError as error:
            print(f"{error} (Or press Enter if unknown, or type 'why'.)")


def _prompt_person_cli(who: str) -> Dict[str, str]:
    """Collect birth details for one partner, falling back to components if incomplete."""
    from astrology import parse_birth_date, parse_birth_time, resolve_place

    label = who.title()
    print(f"--- {label} ---")
    place = _prompt_validated(
        f"{label}'s Birth Place (e.g. Colombo, Kandy, London) [Enter if unknown]: ",
        "birth_place",
        resolve_place,
    )
    b_date = ""
    b_time = ""
    if place:
        b_date = _prompt_validated(
            f"{label}'s Birth Date (YYYY-MM-DD) [Enter if unknown]: ",
            "birth_date",
            parse_birth_date,
        )
    if place and b_date:
        b_time = _prompt_validated(
            f"{label}'s Birth Time (24h HH:MM) [Enter if unknown]: ",
            "birth_time",
            parse_birth_time,
        )

    if place and b_date and b_time:
        profile = calculate_birth_profile(b_date, b_time, place)
        print(
            f"  -> Derived from birth chart ({profile.birth_place}, {profile.utc_iso}): "
            f"Nakshatra={profile.nakshatra} (Pada {profile.pada}), Rashi={profile.rashi}, "
            f"Gana={profile.gana}, Nadi={profile.nadi}, Rajju={profile.rajju}\n"
        )
        return {
            f"{who}_birth_place": place,
            f"{who}_birth_date": b_date,
            f"{who}_birth_time": b_time,
        }

    print(
        f"  -> Full birth date & time are not known for the {who}; "
        "asking the Porondam components instead.\n"
    )
    valid_rashis = tuple(RASHI_ELEMENTS.keys())
    return {
        f"{who}_gana": prompt_with_why(f"{label}'s Gana (Deva/Manusha/Rakshasa): ", "gana", VALID_GANAS),
        f"{who}_nadi": prompt_with_why(f"{label}'s Nadi (Mula/Adi/Madhya/Antya): ", "nadi", VALID_NADIS),
        f"{who}_rashi": prompt_with_why(f"{label}'s Rashi (Zodiac, e.g. Cancer) [Optional]: ", "rashi", valid_rashis, optional=True),
        f"{who}_rajju": prompt_with_why(f"{label}'s Rajju (Shira/Kantha/Udara/Kati/Pada) [Optional]: ", "rajju", VALID_RAJJUS, optional=True),
    }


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
    print("Enter birth place, date, and time to derive all Porondam components automatically,")
    print("or press Enter when unknown to enter the Porondam components directly.")
    print("Tip: Type 'why' or '?' at any question to see why the ES asks for it.\n")

    inputs: Dict[str, str] = {}
    inputs.update(_prompt_person_cli("boy"))
    inputs.update(_prompt_person_cli("girl"))

    report = run_porondam_analysis(**inputs)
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
