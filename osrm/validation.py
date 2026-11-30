"""Input validation shared by every module."""
import json
from pathlib import Path

MAX_ITEMS = 1000          # upper bound for any input list
MAX_VALUE = 1_000_000     # upper bound for any single number


class ValidationError(ValueError):
    """Raised when user input is missing, malformed or out of range."""


def integer(value, name, minimum=0, maximum=MAX_VALUE):
    # bool is a subclass of int in Python, so reject it explicitly
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{name} must be an integer, got {value!r}")
    if not minimum <= value <= maximum:
        raise ValidationError(f"{name} must be between {minimum} and {maximum}, got {value}")
    return value


def int_list(values, name, minimum=0, maximum=MAX_VALUE, allow_empty=False):
    if not isinstance(values, list):
        raise ValidationError(f"{name} must be a list")
    if not values and not allow_empty:
        raise ValidationError(f"{name} must not be empty")
    if len(values) > MAX_ITEMS:
        raise ValidationError(f"{name} has more than {MAX_ITEMS} items")
    return [integer(v, f"{name}[{i}]", minimum, maximum) for i, v in enumerate(values)]


def section(data, name, keys):
    """Return data[name] after checking that all required keys exist."""
    if not isinstance(data, dict) or not isinstance(data.get(name), dict):
        raise ValidationError(f"input is missing the '{name}' section")
    missing = [k for k in keys if k not in data[name]]
    if missing:
        raise ValidationError(f"'{name}' section is missing: {', '.join(missing)}")
    return data[name]


def load_json(path):
    path = Path(path)
    if not path.is_file():
        raise ValidationError(f"input file not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValidationError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValidationError("top level of the input file must be a JSON object")
    return data
