def required_text(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("must not be empty")
    return value


def optional_required_text(value: str | None) -> str | None:
    return None if value is None else required_text(value)


def optional_text(value: str | None) -> str | None:
    return (value or "").strip() or None
