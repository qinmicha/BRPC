"""v5.46 (docs/notes/v546_spec.md, binding): POP, the switching filter whose new labels may come from a population of thetas learned from the old ones."""


def fail(why: str):
    raise SystemExit(f"recall_pop: {why}")
