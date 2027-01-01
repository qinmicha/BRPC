"""v5.47: forecasts of the response, one batch ahead, by the filters of theta and by BRPC (docs/notes/v547_spec.md)."""


def fail(why: str):
    raise SystemExit(f"recall_forecast: {why}")
