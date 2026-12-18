# Raw outputs of recall v5.1 (tag recall-v5.1 on branch recall-experiments)

Per-job JSON / txt outputs behind the summaries of v4.4 (screen batches 1-3, track), v4.4dim, v4.4dim_ess, v4.4dimx and
v4.5 (borrow rules, 1-D and PlantSim), validation seeds 1020-1022. Produced on the Windows PC, 2026-12-17.

Restore into a checkout of recall-experiments (paths inside the archive start at figs/recall/s02/...):

    git fetch <fork> recall-v5.1-outputs
    git --work-tree=/tmp/v51out checkout FETCH_HEAD -- .      # or: git worktree add ../v51out FETCH_HEAD
    sha256sum -c SHA256SUMS                                    # macOS: shasum -a 256 -c SHA256SUMS
    cat recall_v5.1_outputs.tar.gz.part_* | tar -xzf - -C <repo root>

The summaries can then be rebuilt with the commands in docs/notes/recall_versions.md (entries v4.4 ... v5.1).
