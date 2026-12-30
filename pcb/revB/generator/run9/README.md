# How the delivered rev B routing was made

1. `build_pcb.sh 12`: place (`board.py`), pre-place plane vias for hemmed-in pads (`prefan.sh`), autoroute with Freerouting 1.9.0 (result kept here as `route.ses`), then `post.sh` (finishing router, fill, stitching, rule check). That left 3 open connections.
2. `patch1_gate_signal.json` applied with `applypatch.py` (moves two tracks, gives the GH1 gate signal a via at each end), then `finish.py` for GH1 and GND, then once more with `KEEPRIP=1` for GND.
3. `patch2_ground_pads.json` applied with `applypatch.py` (moves one PACK_TH link to an inner layer so the ground fill reaches C31/R29, adds a ground via for R72/C48), then fill and rule check: 0 open connections.

The autorouter is not repeatable run to run, so rebuilding from scratch gives a different routing with its own few leftovers to close by hand.
4. `widen_run.sh` (`widen.py` on a `vdump.py` dump of the board, then `widen_apply.py`): splits every track into short pieces and widens each piece to 0.4, 0.3, 0.25 or 0.2 mm where the spacing rules allow. Three areas are left unwidened because wider tracks there cut ground fill off from its vias (boxes are the defaults in `widen_run.sh`).
