"""One arm more for the diagnosis of v5.38: `learned` without its carry-over.  A new regime starts from the first law (SHAPE, SHAPE x floor), whatever variance was learned before; all else, the random numbers too, as in `mix learned`.

Written and run by the reviewer of v5.38 after its results were seen: 30 redraws under A, one run each, EXPLORATORY, itself not reviewed.  Records figs/recall/s38/nc_A_<redraw>.json, copied as they were.

    python -m tools.recall_noise_plant.nocarry --check 4841       runs a redraw again and compares it with its record; writes nothing"""
from __future__ import annotations

import argparse

import numpy as np

from tools.recall_compare import streams as S4
from tools.recall_emulator.run_v519 import read_json
from tools.recall_learn.filters import Settings
from tools.recall_noise import filters as F
from tools.recall_several.filters import BOX

from . import run_v538 as V


class NoCarry(F.Learned):
    def start(self, t, w, a, b) -> None:
        super().start(t, None, None, None)

    def passed(self, a, b) -> tuple:
        return np.full(len(a), F.SHAPE), np.full(len(a), F.SHAPE * self.floor)


def run(like, T: int, key: tuple, seen: dict) -> dict:
    F.LAWS["nocarry"] = NoCarry                          # in this process alone
    try:
        r = F.run(F.Plant(like, T, key, Settings(), 0), "mix", "nocarry", seen["floor"])
    finally:
        del F.LAWS["nocarry"]
    return dict(theta=(seen["lo"] + (seen["hi"] - seen["lo"]) * r.mean[:, 0] / BOX).tolist(), noise=r.noise.tolist(), now=r.now.sum(1).tolist(), before=r.before.sum(1).tolist(), changes=int(r.changes), seconds=r.seconds)


if __name__ == "__main__":
    import torch
    torch.set_num_threads(1)
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", type=int, required=True)
    k = ap.parse_args().check
    like, T, key, seen = V.facts(S4.make(S4.Unit("R4", k, k, k), True), "A")
    new, old = run(like, T, key, seen), read_json(V.OUT / f"nc_A_{k}.json")
    print(k, {q: float(np.abs(np.array(new[q]) - np.array(old[q])).max()) for q in ("theta", "noise", "now", "before", "changes")})
