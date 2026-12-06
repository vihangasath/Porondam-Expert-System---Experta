"""Goal-driven (backward chaining) consultation and result explanations.

The consultation decides which question to ask next. It starts from the goal
"evaluate each Porondam". For each partner, it first tries the sub-goal
"compute chart from birth place, date, and time" so Nakshatra, Rashi, Gana,
Nadi, and Rajju can all be derived automatically. If birth date or time is
unknown (even when birth place is known), it falls back to asking the
individual Porondam components (and Nakshatra when a derivable component is
unknown). The verdict itself is produced by the forward-chaining engine in
porondam_es.py.
"""

from dataclasses import dataclass, field
from itertools import product
from typing import Dict, List, Optional, Sequence

from astrology import (
    BirthProfile,
    calculate_birth_profile,
    parse_birth_date,
    parse_birth_time,
    resolve_place,
)
from knowledge import (
    BIRTH_ATTRIBUTES,
    DERIVABLE,
    NAKSHATRAS,
    OPTIONS,
    PEOPLE,
    PORONDAMS,
    derive,
)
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
        if self.attribute == "birth_place":
            return f"Where was the {self.person} born?"
        if self.attribute == "birth_date":
            return f"What is the {self.person}'s birth date?"
        if self.attribute == "birth_time":
            return f"What is the {self.person}'s birth time?"
        if self.attribute == "nakshatra":
            return f"What is the {self.person}'s birth star (Nakshatra)?"
        return f"What is the {self.person}'s {self.attribute.title()}?"

    @property
    def options(self) -> tuple:
        if self.attribute == "nakshatra":
            return tuple(NAKSHATRAS)
        if self.attribute in BIRTH_ATTRIBUTES:
            return ()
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
    birth_profiles: Dict[str, BirthProfile] = field(default_factory=dict)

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
        if person not in PEOPLE:
            raise ValueError(f"Invalid answer for {key}: '{value}'.")
        if value == UNKNOWN:
            continue
        if attribute == "birth_place":
            resolve_place(value)
        elif attribute == "birth_date":
            parse_birth_date(value)
        elif attribute == "birth_time":
            parse_birth_time(value)
        else:
            valid = tuple(NAKSHATRAS) if attribute == "nakshatra" else OPTIONS.get(attribute, ())
            if value not in valid:
                raise ValueError(f"Invalid answer for {key}: '{value}'.")


def _next_birth_attribute(answers: Dict[str, str], person: str) -> Optional[str]:
    """Return the next birth detail to ask for `person`, or None if unavailable/done."""
    if any(answers.get(f"{person}_{attr}") == UNKNOWN for attr in BIRTH_ATTRIBUTES):
        return None
    if any(f"{person}_{attr}" in answers for attr in (*PORONDAMS, "nakshatra")):
        return None
    for attr in BIRTH_ATTRIBUTES:
        if f"{person}_{attr}" not in answers:
            return attr
    return None


def _birth_attribute_from_profile(profile: BirthProfile, porondam: str) -> str:
    return getattr(profile, porondam)


def consult(answers: Dict[str, str], confidence: Optional[Dict[str, str]] = None) -> State:
    """Work backwards from the goals and return the next question, if any."""
    validate_answers(answers)
    confidence = confidence or {}
    state = State()

    birth_cf: Dict[str, float] = {}
    for person in PEOPLE:
        b_place = _known(answers, f"{person}_birth_place")
        b_date = _known(answers, f"{person}_birth_date")
        b_time = _known(answers, f"{person}_birth_time")
        if b_place and b_date and b_time:
            profile = calculate_birth_profile(b_date, b_time, b_place)
            state.birth_profiles[person] = profile
            birth_cf[person] = min(
                _cf(confidence, f"{person}_{attr}") for attr in BIRTH_ATTRIBUTES
            )
            state.derivations.append(
                f"IF {person} birth = {profile.birth_date} {profile.birth_time} in "
                f"{profile.birth_place} ({profile.timezone_name}) THEN {person} Nakshatra = "
                f"{profile.nakshatra} (Pada {profile.pada}) AND Rashi = {profile.rashi}"
            )

    for porondam in PORONDAMS:
        impossible = False
        for person in PEOPLE:
            key = f"{person}_{porondam}"
            star_key = f"{person}_nakshatra"
            star = _known(answers, star_key)
            direct = _known(answers, key)
            profile = state.birth_profiles.get(person)
            birth_val = _birth_attribute_from_profile(profile, porondam) if profile else None
            star_val = derive(star, porondam) if star else None
            deduced = birth_val or star_val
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
                    source_desc = (
                        f"the {profile.nakshatra} birth chart" if birth_val else f"the {star} birth star"
                    )
                    state.warnings.append(
                        f"The {person}'s stated {porondam.title()} ({direct}) disagrees with "
                        f"{source_desc}, which gives {deduced}. Your direct answer was used."
                    )
            elif birth_val:
                state.facts[key] = birth_val
                state.confidence[key] = birth_cf[person]
                state.sources[key] = "deduced"
                goal.update(
                    status="derived",
                    detail=f"{birth_val} (from birth chart: {profile.nakshatra}, {profile.rashi})",
                )
                state.derivations.append(
                    f"IF {person} chart = {profile.nakshatra} / {profile.rashi} "
                    f"THEN {person} {porondam.title()} = {birth_val}"
                )
            elif star_val:
                state.facts[key] = star_val
                state.confidence[key] = _cf(confidence, star_key)
                state.sources[key] = "deduced"
                goal.update(status="derived", detail=f"{star_val} (deduced from {star})")
                state.derivations.append(
                    f"IF {person} Nakshatra = {star} THEN {person} {porondam.title()} = {star_val}"
                )
            elif impossible:
                goal.update(status="skipped", detail="not asked: partner's value is unavailable")
            elif state.question:
                continue
            else:
                next_birth = _next_birth_attribute(answers, person)
                if next_birth is not None:
                    chain.append(
                        f"Sub-goal: derive the {person}'s chart from birth place, date, and time"
                    )
                    state.question = Question(person, next_birth, chain)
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
