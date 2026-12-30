"""The finished filters with the functions of kernels.py.

    run(world, prior, noise, floor)              v5.36's loop (tools/recall_noise/filters.py); prior `pool` is v5.40's
    switching(world, goes, sticks, size, floor)  v5.42's SW (tools/recall_switch/switch.py)
    Additive, Coupled                            the worlds: first simulator family with v5.31's proposal, second one with v5.40's Student proposal
Neither loop is written again.  `own` makes a function from the finished one's code with names of its own: the finished module is not touched, so an old arm and a fast one can run side by side in one process.  A change
of a finished loop would reach this package too; they are finished, and test_fast.py compares whole runs."""
from __future__ import annotations

import types

import numpy as np

from tools.recall_multi.jump import Profile, Student, guided
from tools.recall_noise import filters as F
from tools.recall_prior import filters as P
from tools.recall_prior import laws
from tools.recall_several.filters import Settings
from tools.recall_share import arms as A40
from tools.recall_switch import switch as W

from . import kernels as K


def own(f, **names):
    """The function f with these names in the place of its module's."""
    g = types.FunctionType(f.__code__, {**f.__globals__, **names}, f.__name__, f.__defaults__, f.__closure__)
    g.__kwdefaults__ = f.__kwdefaults__
    return g


# ------------------------------------------------------------------------------------------------------------ worlds
class Cells(Profile):
    log_density = K.profile


class Mixture(Student):
    log_density = K.mixture


class Additive(F.Several):
    """exact: True asks the family's own float32 simulator, and whole runs repeated the finished filter's estimates to rounding on every stream tried; a draw at the very edge could still flip.  False: kernels.simulate.  It takes a quarter to a third off SW's time and next to nothing off
    that of our filter; its rounding can turn an accepted step into a refused one, and then the run parts from the finished one as another seed would."""
    exact = True
    sample = own(P.Several.sample, guided=own(guided, Profile=Cells))

    def sse(self, b: int, t: int, x: np.ndarray, v: np.ndarray) -> np.ndarray:
        return K.sse(self.st, self.rows, b, t, x, v, self.exact)

    def log(self, t: int, x: np.ndarray) -> np.ndarray:
        """What the proposal has put into its weights: the loops take it out again and put `sse` in its place, so it has to be the same arithmetic, whatever `exact` is."""
        return self.like.log(t, x)

    def since(self, b: int, t: int, x: np.ndarray) -> np.ndarray:
        return -0.5 * K.sse(self.st, self.rows, b, t, x, 1.0 / self.st.s2, self.exact)


class Coupled(Additive):
    sample = own(A40.Several.sample, Student=Mixture)


# ------------------------------------------------------------------------------------------------------------ the law of a new regime, the noise
class Served(laws.Served):
    def density(self, x: np.ndarray, columns: int) -> tuple:
        ratio = float(self.each.sum()) / self.new if self.new > 0.0 else 0.0
        return own(laws.Served.density, cloud_density=lambda th, clouds: K.cloud_density(th, clouds, ratio))(self, x, columns)


class Quick:
    def serve(self, who, told=None):
        return Served(*super().serve(who, told))


class Memory(Quick, laws.Memory):
    pass


class Pool(Quick, A40.Pool):
    pass


class Learned(F.Learned):
    log = own(F.Learned.log, log_lower=K.log_lower)


# ------------------------------------------------------------------------------------------------------------ the filters
def run(world, prior: str, noise: str, floor: float, law=None) -> F.Run:
    """law: a class in the place of `noise`'s, such as one that also watches the particles."""
    if noise == "learned" and F.LAWS["learned"] is not F.Learned:
        raise RuntimeError("recall_fast: somebody has replaced the law `learned` (breakeven.watching?), and this run would not use it: pass it as `law` instead")
    pool = prior == "pool"
    f = own(F.run, PRIORS={**F.PRIORS, "pool": "pooled"}, LAWS={**F.LAWS, "learned": Learned, **({noise: law} if law else {})}, Memory=Pool if pool else Memory, normalised=K.normalised)
    return f(world, prior, noise, floor)


def switching(world, goes: str, sticks: str, size: W.Size, floor: float) -> W.Run:
    """The world has to draw size.start places in the opening batch (its Settings' `start`); exact=False suits it."""
    return own(W.run, log_lower=K.log_lower)(world, goes, sticks, size, floor, Learned)


def world(st, family: str, a: Settings = Settings(), rep: int = 0, exact: bool = True):
    """family: "A", the additive simulator, or "B", the coupled one."""
    w = dict(A=Additive, B=Coupled)[family](st, a, rep)
    w.exact = exact
    return w
