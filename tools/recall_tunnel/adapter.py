"""Another simulator under the early studies' code (calib/recall/driver.py: run_pass), which is not changed: `under(sim)` rebinds the places where sin(5 theta x) + 5 x is written, as calib/recall/fastfit.py: install rebinds its fit,
and puts them back.  A function that has the formula inside is compiled from its own source with that one expression replaced; `under` refuses to start when the expression is not there as often as listed here.

    predictive.VecSimulator.predict                the learners' and the forecasts' simulator
    fingerprint.Fingerprinter.ysim                 the mean curves of the distance
    theta_fuse.ThetaFuser.add_batch, theta_fuse_pf.ParticleThetaFuser.add_batch, batch_scale, _add_tempered, loglik          the fused theta
    oracle.OracleTruth.__init__, multiregime.truth                                                                           what the oracle reads, never another arm
No number of the method is touched.  Every form below has the arithmetic, and so the rounding, of the line it stands for: with Early the code gives its old results bit for bit (test_v553.py)."""
from __future__ import annotations

import contextlib
import inspect
import textwrap

import numpy as np
import torch

from calib.recall import fingerprint, multiregime, oracle, predictive, theta_fuse, theta_fuse_pf

from . import fail

GRIDS, PARTICLES = "np.sin(5.0 * self.grid[:, None] * x[None, :]) + 5.0 * x[None, :]", "(np.sin(5.0 * th[:, None] * x[None, :]) + 5.0 * x[None, :])"
LINES = ((theta_fuse.ThetaFuser, "add_batch", GRIDS, "SIM.rows(x, self.grid)"), *((theta_fuse_pf.ParticleThetaFuser, f, GRIDS, "SIM.rows(x, self.grid)") for f in ("add_batch", "batch_scale", "_add_tempered")),
         (theta_fuse_pf.ParticleThetaFuser, "loglik", PARTICLES, "SIM.rows(x, th)"), (oracle.OracleTruth, "__init__", '(np.sin(5.0 * float(b["th"]) * self.x) + 5.0 * self.x)', 'SIM.one(self.x, float(b["th"]))'))


class Early:
    """The early studies' problem."""
    torch = staticmethod(lambda x, th: torch.sin(5.0 * th * x) + 5.0 * x)
    curves = staticmethod(lambda x, th: np.sin(5.0 * np.outer(th, x)) + 5.0 * x[None, :])
    rows = staticmethod(lambda x, th: np.sin(5.0 * th[:, None] * x[None, :]) + 5.0 * x[None, :])
    one = staticmethod(lambda x, th: np.sin(5.0 * th * x) + 5.0 * x)
    truth = staticmethod(multiregime.truth)


class Other:
    """A simulator of our filters, ysim(x [N], theta [M]) -> [M, N], in one parameter on [0, 3] and one input on [0, 1].  phi, the early studies' name for what makes a regime, is here the height of a constant discrepancy."""

    def __init__(self, ysim):
        self.curves = self.rows = ysim

    def torch(self, x, th):
        return torch.as_tensor(self.rows(x[:, 0].detach().numpy(), th[0].detach().numpy()).T.copy(), dtype=torch.promote_types(x.dtype, th.dtype))

    def one(self, x, th):
        return self.rows(x, np.array([th]))[0]

    def truth(self, x, phi, th, lam=1.0):
        return self.one(x, th) + phi


def _with(owner, name: str, old: str, new: str, sim):
    f = inspect.getattr_static(owner, name)
    text = textwrap.dedent(inspect.getsource(f))
    if text.count(old) != 1:
        fail(f"{owner.__name__}.{name} has {text.count(old)} times {old}: the recall code is not the one this adapter was written for")
    text = text.replace(old, new)
    if "sin(" in text or "SIM." not in text:
        fail(f"{owner.__name__}.{name} has still a simulator of its own")
    space = {**f.__globals__, "SIM": sim}
    exec(compile("from __future__ import annotations\n" + text, f.__code__.co_filename, "exec"), space)
    return space[name]


@contextlib.contextmanager
def under(sim):
    """Inside, the driver runs on sim."""
    def predict(self, x, theta):
        if x.dim() == 1:
            x = x[None, :]
        mu = sim.torch(x[:, 0:1], theta[:, 0:1].reshape(1, -1))
        return mu, torch.zeros_like(mu)
    new = [(predictive.VecSimulator, "predict", predict), (fingerprint.Fingerprinter, "ysim", staticmethod(sim.curves)), (multiregime, "truth", sim.truth), *((o, n, _with(o, n, a, b, sim)) for o, n, a, b in LINES)]
    old = [(o, n, inspect.getattr_static(o, n)) for o, n, _ in new]
    for o, n, f in new:
        setattr(o, n, f)
    try:
        yield
    finally:
        for o, n, f in old:
            setattr(o, n, f)
