# Runtime per stream (seconds; mean over streams, by cell)

grid = head_step + head_forecast seconds of tf, tf:M1, tfflat, tfflat:M1 + the grid fuser (add_batch, close_segment); particle = the same for tfp, tfp:M1, tfpflat, tfpflat:M1 (without their diagnostics) + the particle fuser (add_batch, close_segment with the FFBSm history).  wall = the whole job (all heads, diagnostics included).

| cell | streams | T (mean) | wall | grid | particle | particle / grid | grid fuser | particle fuser | tf | tfp | tfflat | tfpflat | diagnostics | peak RSS MB (max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| yxc | 90 | 160 | 17 | 4.8 | 7.3 | 1.58 | 0.2 | 2.8 | 2.3 | 2.2 | 2.2 | 2.2 | 0.3 | 473 |

By tau source (all cells):

| tau source | grid | particle | particle / grid |
|---|---|---|---|
| bocpd | 5.2 | 7.9 | 1.59 |
| oracle | 5.2 | 7.6 | 1.48 |
| wcusum | 4.0 | 6.5 | 1.67 |