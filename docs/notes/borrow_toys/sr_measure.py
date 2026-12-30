"""Three measurements beside the toy, no filter, no gate (truth of development seed 43191, random parameter vectors; they are computations on the generator, not results of a method).

1. How often two regimes agree at standing inputs: for pairs of random parameter vectors, the share whose true responses differ by less than the band 2.5 sigma sqrt(1 + 1/10) at ALL of P standing
   inputs, for the inputs chosen by the toy's rule and for random inputs.
2. What standing rows do to the projection: the least-squares theta on reference rows drawn from the input law, against the same with the standing inputs added at their share of a batch (full
   weight) and added once in a visit of 10 batches.
3. The passive case: the true response at a new random input against the response at the nearest of n earlier inputs of the same regime: mean square difference, beside 2 sigma^2 (what a
   repeat would have) and beside the mean square difference of two regimes."""
import math
import sys

import numpy as np

sys.path.insert(0, "/private/tmp/claude-501/s/202570774666/scratchpad/borrow")
import sr_streams as S                                    # noqa: E402
from tools.recall_several import streams as S5            # noqa: E402

truth = S5.Truth("C", 5, 43191)
fam, r, sig = truth.fam, np.random.default_rng([4310, 43191, 99]), 0.2
TH = r.uniform(*S5.INSIDE, (160, 5))
Xs = S.standing_inputs(fam, np.random.default_rng([4310, 43191, 6]))
Xq = r.random((4, 8))
band = 2.5 * sig * math.sqrt(1.1)
for name, X in (("the toy's standing inputs", Xs), ("random inputs", Xq)):
    Z = np.array([truth(X, th) for th in TH])            # [regimes, 4]
    i, j = np.triu_indices(len(TH), 1)
    dz = np.abs(Z[i] - Z[j])
    print(f"1. {name}: rms difference of two regimes at one input {np.sqrt((dz ** 2).mean(0)).round(2).tolist()}; share of pairs within the band {band:.2f} at one input "
          f"{(dz < band).mean(0).round(3).tolist()}; at the first one {float((dz[:, :1] < band).all(1).mean()):.3f}, the first two {float((dz[:, :2] < band).all(1).mean()):.4f}, all four {float((dz < band).all(1).mean()):.5f}")

ref, out = truth.X, {}
for th in TH[:24]:
    z = truth(ref, th)
    base = truth.search.locally(ref, z, th)[0]
    for name, P, rep in (("4 of 20, full weight", 4, 3000 // 16), ("2 of 20, full weight", 2, 3000 // 18), ("2 of 4, full weight", 2, 3000 // 2), ("1 of 4, full weight", 1, 3000 // 3),
                         ("4 standing, once in 160 random rows", 4, 3000 // 160), ("2 standing, once in 20 random rows", 2, 3000 // 20)):
        Xm = np.concatenate([ref, np.repeat(Xs[:P], rep, 0)])
        zm = np.concatenate([z, np.repeat(truth(Xs[:P], th), rep)])
        out.setdefault(name, []).append(truth.search.locally(Xm, zm, base)[0] - base)
print("2. shift of the least-squares theta (rms over coordinates and 24 parameter vectors) when the standing inputs are added to rows from the input law:")
for name, v in out.items():
    v = np.array(v)
    print(f"      {name:38s} median |shift| of a coordinate {np.median(np.abs(v)):.4f}, 90 % {np.quantile(np.abs(v), 0.9):.4f}, rms {np.sqrt((v ** 2).mean()):.4f}, largest {np.abs(v).max():.3f}")

Z = np.array([truth(ref[:400], th) for th in TH[:40]])
i, j = np.triu_indices(40, 1)
between = float(((Z[i] - Z[j]) ** 2).mean())
print(f"3. two regimes differ by {between:.2f} mean square at a random input; a repeat compares with variance 2 sigma^2 = {2 * sig * sig:.2f}")
for n in (16, 160, 1600):
    d2, h, e2, s2 = [], [], [], []
    for th in TH[:12]:
        old, new = r.random((n, 8)), r.random((100, 8))
        dist = np.sqrt(((new[:, None, :] - old[None, :, :]) ** 2).sum(2))
        k = dist.argmin(1)
        d2.append(float(((truth(new, th) - truth(old[k], th)) ** 2).mean()))
        e2.append(float(((truth.delta(new, th) - truth.delta(old[k], th)) ** 2).mean())), s2.append(float((truth.delta(new, th) ** 2).mean()))
        h.append(float(dist.min(1).mean()))
    print(f"      nearest of {n:4d} earlier inputs: distance {np.mean(h):.2f}, mean square difference of the SAME regime's response {np.mean(d2):.3f}; nats a row for telling two regimes apart "
          f"{between / (2 * (2 * sig * sig + np.mean(d2))):.2f} (a standing row: {between / (2 * 2 * sig * sig):.1f}; through the simulator with the error as noise: about {between / (2 * 0.123):.1f} if the simulators differ as the truths do)")
    print(f"           the simulator's ERROR at the new input against the error at that neighbour: mean square difference {np.mean(e2):.3f}, where two unrelated values would give {2 * np.mean(s2):.3f} "
          f"(mean square of the error {np.mean(s2):.3f}): the neighbour removes {100 * (1 - np.mean(e2) / (2 * np.mean(s2))):.0f} % of it")
