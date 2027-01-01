"""v5.51: a supplement to POP's forecasts, the mean of its past residuals (docs/notes/v551_spec.md)."""


def fail(why: str):
    raise SystemExit(f"recall_supplement: {why}")
