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

from astrology import BIRTH_PLACES, NAKSHATRA_DATA, BirthProfile, calculate_birth_profile
from porondam_es import (
    RASHI_ELEMENTS,
    VALID_GANAS,
    VALID_NADIS,
    VALID_RAJJUS,
    run_porondam_analysis,
)

PORONDAMS = ("gana", "nadi", "rashi", "rajju")
PEOPLE = ("boy", "girl")
BIRTH_ATTRIBUTES = ("birth_place", "birth_date", "birth_time")

OPTIONS: Dict[str, tuple] = {
    "gana": VALID_GANAS,
    "nadi": VALID_NADIS,
    "rashi": tuple(RASHI_ELEMENTS),
    "rajju": VALID_RAJJUS,
}
FIELDS = tuple(f"{who}_{key}" for key in PORONDAMS for who in PEOPLE)

# Name: (Sinhala name, Gana, Nadi, Rajju). Rashi is not listed because several
# Nakshatras span two signs.
NAKSHATRAS: Dict[str, tuple] = dict(NAKSHATRA_DATA)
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


def derive_from_birth(
    birth_date: Optional[str], birth_time: Optional[str], birth_place: Optional[str]
) -> Optional[BirthProfile]:
    """Compute a person's full Porondam profile if date, time, and place are all known."""
    if not (birth_date and birth_time and birth_place):
        return None
    return calculate_birth_profile(birth_date, birth_time, birth_place)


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
