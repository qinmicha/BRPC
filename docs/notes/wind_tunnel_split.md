# Wind tunnel data: what is train and what is test

Fixed 2027-01-01, before any value of any file was read. Seen until then: file names, dates, sizes, row counts, the header line of one train file, the authors' README, and the published list of intervention targets (read earlier; it says which settings change in which segment, for the test run too).

Source: `wt_walks_v1.zip`, Gamella, Peters, Bühlmann (Nature Machine Intelligence 2025), CC BY 4.0, MD5 as published. Kept outside the repository, in `../wind_tunnel/raw`.

- **Split by whole experiments, never by rows:** neighbouring rows are seconds apart and alike. The list is `tools/recall_tunnel/split.json`.
- **Train:** `regime_jumps_single` (32 regimes of 10,000 rows), `loads_hatch_mix` runs 1 and 2 (slow and fast), `actuators_random_walk` 1 to 8.
- **Test:** `regime_jumps_multi` (32 regimes), `loads_hatch_mix` runs 3 to 5 (slow and fast), `actuators_random_walk` 9 to 16.
- **Everything is decided on train:** whether a few rows can tell the hatch open from closed, the simulator and its fixed constants, the noise, the prior box, all settings of BRPC and of our methods, the readings and the pass marks.
- **Test files are not unpacked** until code, settings and pass marks are committed under a tag. Then one run, reported whatever it says. No second run after a change.
- **Limit:** train and test come from one device, recorded weeks to months apart. Test shows that the result holds on new runs of this tunnel, not on another one. `regime_jumps_multi` is a single physical run, so streams drawn from it are not independent repeats.
