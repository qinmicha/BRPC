"""v5.50: may the method take the published CRP transitions instead of SW's (docs/notes/v550_spec.md)?"""


def fail(why: str):
    raise SystemExit(f"recall_final: {why}")
