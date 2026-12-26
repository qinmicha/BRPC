"""v5.30: one particle filter for constant and for drifting theta: v5.28's, with the hazard and every regime's scale of movement learned (docs/notes/v530_spec.md)."""


def fail(text: str):
    raise SystemExit(f"recall_learn: {text}")
