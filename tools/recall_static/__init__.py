"""v5.28: a particle filter with constant theta inside a regime and a jump law that remembers closed regimes (docs/notes/v528_spec.md)."""


def fail(text: str):
    raise SystemExit(f"recall_static: {text}")
