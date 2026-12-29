"""v5.39: learned noise and borrowing where the residual lies below the floor and a level lies at the bound of the box (docs/notes/v539_spec.md)."""


def fail(text: str):
    raise SystemExit(f"recall_floor: {text}")
