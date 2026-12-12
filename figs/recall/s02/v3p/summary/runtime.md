# Runtime per stream (seconds; mean over streams, by cell)

grid = head_step + head_forecast seconds of tf, tf:M1, tfflat, tfflat:M1 + the grid fuser (add_batch, close_segment); particle = the same for tfp, tfp:M1, tfpflat, tfpflat:M1 (without their diagnostics) + the particle fuser (add_batch, close_segment with the FFBSm history).  wall = the whole job (all heads, diagnostics included).

| cell | streams | T (mean) | wall | grid | particle | particle / grid | grid fuser | particle fuser | tf | tfp | tfflat | tfpflat | diagnostics | peak RSS MB (max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S6 | 180 | 1120 | 174 | 59.1 | 72.5 | 1.23 | 0.6 | 14.1 | 29.1 | 28.9 | 28.5 | 28.5 | 1.5 | 553 |
| S | 180 | 1120 | 224 | 75.3 | 91.0 | 1.21 | 0.8 | 16.0 | 37.0 | 37.2 | 36.4 | 36.8 | 1.9 | 684 |
| H | 180 | 1120 | 153 | 48.1 | 62.3 | 1.30 | 0.7 | 15.2 | 23.6 | 23.2 | 22.9 | 22.9 | 1.5 | 663 |
| Hn | 180 | 1120 | 151 | 48.5 | 61.7 | 1.28 | 0.8 | 15.7 | 23.8 | 22.7 | 22.9 | 22.4 | 1.7 | 641 |
| S10 | 180 | 1120 | 214 | 72.1 | 88.1 | 1.22 | 0.8 | 16.8 | 35.4 | 35.4 | 34.9 | 34.9 | 2.1 | 573 |

By tau source (all cells):

| tau source | grid | particle | particle / grid |
|---|---|---|---|
| bocpd | 63.7 | 77.6 | 1.22 |
| oracle | 62.6 | 77.7 | 1.25 |
| wcusum | 55.6 | 70.1 | 1.27 |