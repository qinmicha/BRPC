"""v5.43: the switching filter SW directly against BRPC, and where its assumptions break (docs/notes/v543_spec.md)."""


def fail(text: str):
    raise SystemExit(f"recall_direct: {text}")
