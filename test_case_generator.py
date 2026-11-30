"""Parsing and validation of model output and user edits."""
import json
import re

CATEGORIES = ["Positive", "Negative", "Edge"]
PRIORITIES = ["High", "Medium", "Low"]
FIELDS = ["scenario", "category", "preconditions", "steps",
          "test_data", "expected_result", "priority"]


def parse_json(text):
    """Return the JSON object in a model reply, or raise ValueError."""
    match = re.search(r"\{.*\}", text or "", re.DOTALL)
    if not match:
        raise ValueError("The model did not return JSON.")
    return json.loads(match.group())  # JSONDecodeError is a ValueError


def _text(value):
    if value is None or value != value:  # None or NaN
        return ""
    if isinstance(value, list):
        return "\n".join(_text(v) for v in value)
    if isinstance(value, dict):
        return ", ".join(f"{k}: {v}" for k, v in value.items())
    return str(value).strip()


def validate_cases(raw):
    """Check required fields and allowed values, drop duplicates, assign IDs.

    Returns (cases, problems).
    """
    cases, problems, seen = [], [], set()
    if not isinstance(raw, list):
        return [], ["test_cases is not a list."]
    for number, item in enumerate(raw, 1):
        if not isinstance(item, dict):
            problems.append(f"Row {number}: not an object.")
            continue
        case = {f: _text(item.get(f)) for f in FIELDS}
        case["category"] = case["category"].capitalize()
        case["priority"] = case["priority"].capitalize()
        missing = [f for f in FIELDS if not case[f]]
        if missing:
            problems.append(f"Row {number}: missing {', '.join(missing)}.")
        elif case["category"] not in CATEGORIES:
            problems.append(f"Row {number}: invalid category.")
        elif case["priority"] not in PRIORITIES:
            problems.append(f"Row {number}: invalid priority.")
        else:
            key = tuple(case[f].lower() for f in ("scenario", "test_data", "expected_result"))
            if key in seen:
                problems.append(f"Row {number}: duplicate.")
                continue
            seen.add(key)
            cases.append({"id": f"TC-{len(cases) + 1:02d}", **case})
    return cases, problems
