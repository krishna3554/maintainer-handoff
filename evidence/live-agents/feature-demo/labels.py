def normalize_label(label: str) -> str:
    normalized = " ".join(label.split())
    if not normalized:
        raise ValueError("label must not be empty")
    return normalized
