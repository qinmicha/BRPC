# Companion of v5.12 on the delivered PlantSim panels: the nine-feature ensembles on the grid filter

Status: written 2026-12-23 (Chicago), before any v5.21 score and before any delivery; design from consultation 45. It is frozen (this text, the network files and digests, the code) before v5.21 is scored; the results of v5.21 change
nothing in it.

## Amendment of the delivery's reservation
So far the delivered panels (docs/notes/plantsim_data_request.md) were reserved for v5.12 alone. From now on they serve two evaluations fixed beforehand: v5.12, unchanged and primary, with its particle filter, code and
verdict (tag recall-v5.12-frozen); and this companion. Both are run once, both verdicts are published whatever they are, neither is selected or changed because of the other. Order: v5.12's freeze procedure and launch first, then
the companion; its report does not enter v5.12's.

## Study
- Data: the three delivered, manifest-verified panels, seeds 1090-1092 (one panel each), split ids 500-529, ten per panel: the panels, calibration rows and 180-row screening geometry of v5.12, its P20 included. The code refuses to run
  without v5.12's verified manifest of the delivered file.
- Emulators: A; B, A with v5.7's correction cross-fitted on the panel's own labelled rows as in v5.12 (descriptive, wherever v5.12 defines it); E, the SAME twenty ensembles as v5.21, by digest, scores averaged over the
  ensembles, never their predictions. No plant row trains or selects an ensemble.
- Filter: v5.21's, flat and veto. Streams R4, R20, P4, P20, true boundaries. No mode 0.
- Aggregation: splits within a panel, then panels, then ensembles, equal weights; ratios last.
- Readings: v5.21's four readings with their limits, without the mode 0 condition; all required; E against A. Every panel is also reported alone.
- Resolution: three panels are three independent replicates; unanimous improvement gives at best an exact two-sided sign-flip p of 0.25. A pass is confirmation on new rows of the same simulator in that sense, no more.
