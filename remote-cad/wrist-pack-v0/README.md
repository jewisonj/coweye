# Wrist remote pack, v0 concept (2026-12-31)

**Superseded by `../wrist-pack-v2/`.**

Forearm pack for the CowEye remote: holds the Seeed XIAO ESP32-C3, a 603450 LiPo cell (6 x 34 x 50 mm, about 1200 mAh, with protection board), three 18 x 18 x 6 mm stick-on buttons (Speed down, Stop, Speed up), a status light and an optional 10 mm vibration motor. The two finger cords enter at the hand end beside the charging socket.

- Live, editable model: https://claude.ai/artifact/HHTeJiJpmyyGAQu2Bd72AH
- Size: 88 x 40 mm body, 60 mm across the strap wings, 16.5 mm above the arm at the middle. About 80 g with everything in it (estimate).
- `CowEye_wrist_pack_v0_tray.stl`, `_lid.stl`: the two printed parts. STEP files come from the live model (Share, then Export).
- `source/`: the model's source text from the live model.
- Two 20 mm hook-and-loop straps through the wing slots. Underside is hollowed to a 45 mm radius (a guess at the top of the forearm; it is one number in the live model).
- Lid: four 2.2 mm thread-forming screws into 1.8 mm pilot holes.

Not measured or tested: forearm curve, battery size against a real cell, button pocket fit, radio range with the antenna inside, sealing (the lid joint is flat, no gasket yet). Have someone qualified check the design before it is used.
