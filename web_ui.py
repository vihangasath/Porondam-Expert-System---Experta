"""Web interface for the Porondam Expert System.

Uses only the Python standard library. Reasoning stays in porondam_es.py,
consultation.py and knowledge.py; this module collects input and displays it.

Pages: Consultation, Quick check, Knowledge base, Learning, ES qualities.
"""

import argparse
import inspect
import json
import time
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List, Optional, Sequence
from urllib.parse import parse_qs, urlsplit

from astrology import BIRTH_PLACES, BirthProfile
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
    BIRTH_ATTRIBUTES,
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
    derive,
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
.trio { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
select, input[type=text], input[type=number], input[type=date], input[type=time] { width: 100%; padding: 8px; font: inherit; }
.toggle { display: inline-flex; align-items: center; gap: 8px; margin-top: 10px; cursor: pointer; font-size: .92rem; }
.components { margin-top: 12px; padding-top: 10px; border-top: 1px dashed var(--line); }
[hidden] { display: none !important; }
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
@media (max-width: 520px) { .pair, .trio { grid-template-columns: 1fr; } }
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
    return f"{person.title()}'s {attribute.replace('_', ' ').title()}"


def _birth_places_datalist() -> str:
    options = "".join(f'<option value="{escape(name)}">' for name in sorted(BIRTH_PLACES))
    return f'<datalist id="birth-places">{options}</datalist>'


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

    birth_profiles = report.birth_profiles or (state.birth_profiles if state else {})
    charts_html = ""
    if birth_profiles:
        chart_rows = [
            (
                escape(who.title()),
                escape(f"{p.birth_date} {p.birth_time} · {p.birth_place} ({p.timezone_name})"),
                escape(f"{p.nakshatra} ({p.sinhala_nakshatra}), Pada {p.pada}"),
                escape(p.rashi),
                escape(f"{p.gana} / {p.nadi} / {p.rajju}"),
            )
            for who, p in birth_profiles.items()
        ]
        charts_html = "<h2>Calculated birth chart details</h2>" + _table(
            ("Partner", "Birth details", "Nakshatra", "Rashi", "Gana / Nadi / Rajju"),
            chart_rows,
        )

    return (
        '<section class="result" id="result"><h2>Result</h2>'
        f'<p class="verdict">{escape(report.verdict)}</p>'
        f"<p>Score: {report.earned_score:.0f} / {report.max_score:.0f} &middot; "
        f"Compatibility certainty factor: {percentage}%{timing}</p>"
        f'<meter min="0" max="100" value="{percentage}">{percentage}%</meter>{warnings}'
        f"{charts_html}"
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
    error_notice = ""
    if action == "back" and order:
        last = order.pop()
        values.pop(f"a_{last}", None)
        values.pop(f"c_{last}", None)
    elif asked and action in ("answer", "unknown"):
        answer = UNKNOWN if action == "unknown" else values.get("value", "").strip()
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
        if asked and action == "answer" and asked in answers:
            answers.pop(asked, None)
            confidence.pop(asked, None)
            if asked in order:
                order.remove(asked)
            error_notice = str(error)
            state = consult(answers, confidence)
            rules = _rules(store)
        else:
            return _page("/", "Consultation", _error(str(error)) + '<p><a href="/">Start again</a></p>')

    carried = {"order": ",".join(answers)}
    for key in answers:
        carried[f"a_{key}"] = answers[key]
        carried[f"c_{key}"] = confidence[key]

    body = ""
    if state.question:
        body += _question(
            state,
            carried,
            notice=action == "answer" and not values.get("value", "").strip(),
            error_notice=error_notice,
        )
    else:
        started = time.perf_counter()
        report = run_porondam_analysis(**state.facts, custom_rules=rules, allow_incomplete=True)
        report.birth_profiles = state.birth_profiles
        elapsed = (time.perf_counter() - started) * 1000
        body += (
            f'<form method="post" action="/consult">{_hidden(carried)}<div class="row">'
            '<button class="plain" name="action" value="back">Change last answer</button>'
            '<a href="/">Start a new consultation</a></div></form>'
        )
        body += _result(report, rules, state, elapsed, known=state.facts)

    body += _reasoning_so_far(state, answers, confidence)
    return _page("/", "Consultation", body)


def _question(
    state: State, carried: Dict[str, str], notice: bool, error_notice: str = ""
) -> str:
    question = state.question
    if question.attribute == "birth_place":
        input_html = (
            '<input type="text" name="value" list="birth-places" '
            'placeholder="e.g. Colombo, Kandy, Galle, London" autocomplete="off">'
            '<p class="muted">Select a listed city or type a place with timezone '
            '(e.g. "Matara" or "MyTown, Asia/Colombo").</p>'
            f"{_birth_places_datalist()}"
        )
    elif question.attribute == "birth_date":
        input_html = (
            '<input type="date" name="value" min="1850-01-01" max="2100-12-31">'
            '<p class="muted">Format: YYYY-MM-DD (used to locate the Moon in the zodiac).</p>'
        )
    elif question.attribute == "birth_time":
        input_html = (
            '<input type="time" name="value">'
            '<p class="muted">Local 24-hour birth time (HH:MM). If uncertain, adjust confidence below or press “I don’t know”.</p>'
        )
    else:
        choices = []
        for option in question.options:
            extra = f" ({NAKSHATRAS[option][0]})" if question.attribute == "nakshatra" else ""
            choices.append(
                f'<label><input type="radio" name="value" value="{option}"> {option}{extra}</label>'
            )
        input_html = f'<div class="choices">{"".join(choices)}</div>'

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
    warning = ""
    if error_notice:
        warning = f'<p class="error">{escape(error_notice)}</p>'
    elif notice:
        warning = '<p class="notice">Enter or choose an answer, or press “I don’t know”.</p>'
    carried = {**carried, "asked": question.key}
    back = (
        '<button class="plain" name="action" value="back">Back</button>'
        if carried["order"] else ""
    )
    return (
        f'{warning}<form class="card" method="post" action="/consult">{_hidden(carried)}'
        f"<h2>{escape(question.text)}</h2>"
        f"{input_html}"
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
    return f'<label>{label}<select name="{name}">{"".join(items)}</select></label>'


def _nakshatra_select(name: str, selected: str, who: str) -> str:
    items = ['<option value="">Not known (optional helper)</option>']
    for star, details in NAKSHATRAS.items():
        mark = " selected" if star == selected else ""
        items.append(f'<option value="{escape(star)}"{mark}>{escape(star)} ({escape(details[0])})</option>')
    return (
        f'<label>Birth star / Nakshatra (auto-fills Gana, Nadi, Rajju)'
        f'<select name="{name}" onchange="fillFromNakshatra(\'{who}\', this.value)">'
        f'{"".join(items)}</select></label>'
    )


def _person_fieldset(who: str, values: Dict[str, str], show_comp: bool) -> str:
    b_date = values.get(f"{who}_birth_date", "")
    b_time = values.get(f"{who}_birth_time", "")
    b_place = values.get(f"{who}_birth_place", "")
    manual_checked = " checked" if values.get(f"{who}_manual") == "1" or show_comp else ""
    hidden_attr = "" if show_comp else " hidden"

    birth_row = (
        '<div class="trio">'
        f'<label>Birth date<input type="date" name="{who}_birth_date" '
        f'value="{escape(b_date)}" min="1850-01-01" max="2100-12-31" '
        f'oninput="syncBirthMode(\'{who}\')"></label>'
        f'<label>Birth time (24h)<input type="time" name="{who}_birth_time" '
        f'value="{escape(b_time)}" oninput="syncBirthMode(\'{who}\')"></label>'
        f'<label>Birth place<input type="text" name="{who}_birth_place" list="birth-places" '
        f'placeholder="e.g. Colombo, Kandy, London" value="{escape(b_place)}" '
        f'autocomplete="off" onchange="revealIfPlaceOnly(\'{who}\')" '
        f'oninput="syncBirthMode(\'{who}\')"></label>'
        "</div>"
    )
    toggle = (
        f'<label class="toggle"><input type="checkbox" id="{who}_manual" name="{who}_manual" '
        f'value="1"{manual_checked} onchange="toggleComponents(\'{who}\')"> '
        "Don't know full birth date &amp; time — show Porondam components instead</label>"
    )
    comp_selects = "".join(
        _select(
            f"{who}_{key}",
            f"{title}{' (optional)' if optional else ''}",
            OPTIONS[key],
            optional,
            values.get(f"{who}_{key}", ""),
        )
        for key, title, optional in ATTRIBUTE_TITLES
    )
    nak_helper = _nakshatra_select(
        f"{who}_nakshatra", values.get(f"{who}_nakshatra", ""), who
    )
    components = (
        f'<div class="components" id="{who}_components"{hidden_attr}>'
        f'<p class="muted">Enter {who}\'s Porondam components (or pick a Nakshatra to auto-fill Gana, Nadi, and Rajju):</p>'
        f"{nak_helper}"
        f'<div class="pair">{comp_selects}</div>'
        "</div>"
    )
    return f"<fieldset><legend>{who.title()}</legend>{birth_row}{toggle}{components}</fieldset>"


def _form(values: Dict[str, str], force_show: Optional[Dict[str, bool]] = None) -> str:
    force_show = force_show or {}
    groups = []
    for who in PEOPLE:
        b_date = values.get(f"{who}_birth_date", "").strip()
        b_time = values.get(f"{who}_birth_time", "").strip()
        b_place = values.get(f"{who}_birth_place", "").strip()
        has_manual = any(values.get(f"{who}_{k}", "").strip() for k in (*PORONDAMS, "nakshatra"))
        partial_birth = bool(b_date or b_time or b_place) and not (b_date and b_time and b_place)
        show_comp = bool(
            force_show.get(who)
            or values.get(f"{who}_manual") == "1"
            or has_manual
            or partial_birth
        )
        groups.append(_person_fieldset(who, values, show_comp))

    why_list = "".join(
        f"<p><b>{title}:</b> {escape(WHY_EXPLANATIONS[key])}</p>"
        for key, title, _ in ATTRIBUTE_TITLES
    )
    return (
        '<form method="post" action="/quick#result">'
        f"{_birth_places_datalist()}"
        f'{"".join(groups)}<button class="wide" type="submit">Check compatibility</button>'
        f"<details><summary>Why are these Porondams evaluated?</summary>{why_list}</details>"
        '</form><script src="/quick.js" defer></script>'
    )


def quick_script() -> str:
    """Client-side helper for conditional component visibility and Nakshatra autofill."""
    nak_map = json.dumps({star: [vals[1], vals[2], vals[3]] for star, vals in NAKSHATRAS.items()})
    return (
        f"const NAK_MAP={nak_map};\n"
        "function toggleComponents(who){\n"
        "  const box=document.getElementById(who+'_manual');\n"
        "  document.getElementById(who+'_components').hidden=!box.checked;\n"
        "}\n"
        "function syncBirthMode(who){\n"
        "  const d=document.querySelector('[name='+who+'_birth_date]').value.trim();\n"
        "  const t=document.querySelector('[name='+who+'_birth_time]').value.trim();\n"
        "  const p=document.querySelector('[name='+who+'_birth_place]').value.trim();\n"
        "  const box=document.getElementById(who+'_manual');\n"
        "  if(d&&t&&p&&!box.checked){document.getElementById(who+'_components').hidden=true;}\n"
        "}\n"
        "function revealIfPlaceOnly(who){\n"
        "  const d=document.querySelector('[name='+who+'_birth_date]').value.trim();\n"
        "  const t=document.querySelector('[name='+who+'_birth_time]').value.trim();\n"
        "  const p=document.querySelector('[name='+who+'_birth_place]').value.trim();\n"
        "  const box=document.getElementById(who+'_manual');\n"
        "  if(p&&(!d||!t)){box.checked=true;document.getElementById(who+'_components').hidden=false;}\n"
        "}\n"
        "function fillFromNakshatra(who,star){\n"
        "  const vals=NAK_MAP[star];if(!vals)return;\n"
        "  ['gana','nadi','rajju'].forEach((k,i)=>{document.querySelector('[name='+who+'_'+k+']').value=vals[i];});\n"
        "}\n"
    )


def render_page(
    values: Optional[Dict[str, str]] = None, store: Optional[KnowledgeStore] = None
) -> str:
    """Build the quick-check page; when form values are given, include the result."""
    outcome = ""
    force_show: Dict[str, bool] = {}
    if values is not None:
        fields: Dict[str, str] = {name: values.get(name, "").strip() for name in FIELDS}
        birth_kwargs: Dict[str, str] = {}
        try:
            for who in PEOPLE:
                b_date = values.get(f"{who}_birth_date", "").strip()
                b_time = values.get(f"{who}_birth_time", "").strip()
                b_place = values.get(f"{who}_birth_place", "").strip()
                manual_mode = values.get(f"{who}_manual") == "1"
                star = values.get(f"{who}_nakshatra", "").strip()
                if star:
                    if star not in NAKSHATRAS:
                        raise ValueError(f"Invalid Nakshatra '{star}' for {who}.")
                    for attr in ("gana", "nadi", "rajju"):
                        if not fields[f"{who}_{attr}"]:
                            fields[f"{who}_{attr}"] = derive(star, attr) or ""

                has_core_manual = bool(fields[f"{who}_gana"] and fields[f"{who}_nadi"])
                if not manual_mode and b_date and b_time and b_place:
                    birth_kwargs[f"{who}_birth_date"] = b_date
                    birth_kwargs[f"{who}_birth_time"] = b_time
                    birth_kwargs[f"{who}_birth_place"] = b_place
                elif (b_date or b_time or b_place) and not has_core_manual:
                    force_show[who] = True
                    missing = [
                        label for val, label in (
                            (b_date, "birth date"),
                            (b_time, "birth time"),
                            (b_place, "birth place"),
                        )
                        if not val
                    ]
                    raise ValueError(
                        f"{who.title()}'s {' and '.join(missing)} missing — cannot compute "
                        f"chart from birth place alone. Please complete {who.title()}'s "
                        "Porondam components shown below."
                    )

            rules = _rules(store)
            started = time.perf_counter()
            report = run_porondam_analysis(**fields, **birth_kwargs, custom_rules=rules)
            elapsed = (time.perf_counter() - started) * 1000
            known = {**{k: v.strip().capitalize() for k, v in fields.items() if v.strip()}, **report.facts}
            outcome = _result(report, rules, elapsed_ms=elapsed, known=known)
        except ValueError as error:
            outcome = _error(str(error))
    intro = (
        "<p>Enter each partner's <b>birth date, birth time, and birth place</b> to compute their "
        "chart automatically. If exact date or time is unknown, the Porondam components will "
        "appear for that partner instead. Use <a href='/'>Consultation</a> for step-by-step questioning.</p>"
    )
    return _page("/quick", "Quick check", intro + _form(values or {}, force_show) + outcome)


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
    ("Makes deductions", "/", "Consultation", "Give birth place, date, and time to deduce all four Porondams — or answer “I don’t know” and give the birth star."),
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
            elif url.path == "/quick.js":
                self._send(quick_script(), content_type="application/javascript; charset=utf-8")
                return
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

    def _send(self, body: str, content_type: str = "text/html; charset=utf-8") -> None:
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", content_type)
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
