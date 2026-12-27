"""The forecast of v5.33 (docs/notes/v533_spec.md, "Forecast", a supplement): v5.31's (tools/recall_several/forecast.py), names, kernels and `own` included.  It changes no estimate of theta.
`recall` lends the rows of a closed regime with the probability that its ERROR is back:
    `theta` (rho = 0)   v5.31's own rule, untouched: a_k S_k / J, all closures of a cloud as one set.  Theta back means error back
    rho > 0             by closure j of cloud k: a_k S_k rho B_j / (closures of k) over the bracket, at theta at birth, as the filter carries it (State.back)"""
from __future__ import annotations

import numpy as np

from tools.recall_several.forecast import NAMES, STORE, Forecaster, borrowed, flat             # noqa: F401


class Apart(Forecaster):
    def returned(self, st, S, b: int, of: np.ndarray, v: np.ndarray) -> list:
        """[(probability, X, residuals)] of what may be lent to the regime born at b."""
        if not S.rho:
            return Forecaster.returned(st, S, b, of, v)
        out = []
        for j, p in enumerate(v @ S.back[of]):
            if p > STORE:
                c = S.closed[j]
                f0 = (v @ st.fam.ysim32(flat(st, *c.rows)[0], S.birth[of])).astype(float)
                out.append((float(p), *borrowed(st, c, f0.reshape(c.rows[1] - c.rows[0] + 1, -1))))
        return out
