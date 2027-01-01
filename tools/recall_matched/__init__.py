"""v5.52: theta against BRPC for the older and the newer arms on the same streams (docs/notes/v552_spec.md)."""


def fail(why: str):
    raise SystemExit(f"recall_matched: {why}")
