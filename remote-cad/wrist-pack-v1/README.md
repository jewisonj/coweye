# Wrist remote pack, v1 concept (2026-12-31) - NOT CHOSEN, see ../wrist-pack-v2/

Forearm pack for the CowEye remote, reworked for a swap-out battery and a pull-away finger cord. Supersedes `../wrist-pack-v0/` (flat LiPo pouch, fixed cord).

- Live, editable model: https://claude.ai/artifact/HHTeJiJpmyyGAQu2Bd72AH
- Battery: one 123A-size cell lying across the elbow end under its own door (one M3 coin-slot screw, tongue under the lid). Takes a CR123A (3 V, not rechargeable) or a protected 16340 rechargeable.
- Power: cell to a small 5 V step-up module, then to the XIAO's 5V pin. The XIAO's BAT pads are NOT used, so nothing in the pack can charge the cell. Rechargeables are charged outside the pack.
- Finger cord: 3-contact magnetic pogo connector at the hand end (pack half in the end wall).
- Buttons: three 18 x 18 x 6 mm stick-on buttons in the lid (Speed down, Stop, Speed up), over the electronics.
- Size: 94 x 45 mm body, 64 mm across the strap wings, 16.5 mm above the arm at the buttons, 21 mm at the battery hump. About 85 g (estimate).
- `CowEye_wrist_pack_v1_tray.stl`, `_lid.stl`, `_door.stl`: the three printed parts. STEP files come from the live model (Share, then Export).
- `source/`: the model's source text.

Not measured or tested: forearm curve (45 mm radius guess), battery contacts (none drawn yet), magnetic connector size, step-up module size, button pocket fit, radio range, sealing. Have someone qualified check the design before it is used.
