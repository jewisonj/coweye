# Wrist remote pack, v2 concept (2026-12-31) - CURRENT

Jack's choices on 2026-12-31: built-in flat rechargeable cell, buttons over the battery, a short captive USB-C charging tail that parks in the back of the pack, and a pull-away magnetic cord to the finger board. Supersedes `../wrist-pack-v0/` and `../wrist-pack-v1/` (swap-out 123A cell, not chosen).

- Live, editable model: https://claude.ai/artifact/HHTeJiJpmyyGAQu2Bd72AH
- Battery: the 102050 LiPo Jack bought, 10 x 20 x 50 mm, 1000 mAh, with protection board, on the XIAO BAT pads.
- Charging tail: USB-C plug on about 100 mm of lead, leaving the elbow end through a glued notch at the lid joint. Wires run in the lid's wire channel to the XIAO's 5V and GND pads. The plug needs a 5.1k resistor from CC to GND or a USB-C charger will not switch on. Parked, the plug sits in a blind pocket in the elbow wall.
- Finger cord: a ready-made magnetic 4-contact charger cable with its USB end cut off. Its bar head drops into a sunk pocket on the SIDE of the pack at the hand end, so the cord runs straight to the hand. Head length, height, sink depth and cord diameter are four numbers in the model, to be set from the cable actually bought. The pack half of the coupler sits behind the pocket floor.
- One 2 inch (51 mm) elastic strap through a 52.5 x 6.3 mm slot each side (Trilancer 12 x 2 inch elastic cinch strap), set toward the elbow to leave that side free.
- No USB opening in the case. Firmware goes in through the XIAO's own socket with the lid off.
- Antenna: stick-on film (40 x 20 x 0.2 mm on Seeed's sheet) in a 0.6 mm seat under the hand end of the lid; the lid reaches over the cord pocket there to make room. Status light moved to the hand-end edge.
- Battery bay (2026-12-31): sized for the 10 x 20 x 50 mm cell Jack bought. Cell sits against one side behind a low rib; 15 mm beside it and 15 mm past its end are free for leads, the plug and button wires. Tray rim raised from 8.5 to 12.5 mm.
- Plain cord entry: a 4.4 mm round-bottomed notch in the hand end at the lid joint, for a finger cord with no plug. Tie a knot or cable tie inside as strain relief. The magnetic pocket is still there.
- Size: 104 x 40 mm body, 69 mm across the strap wings (68 mm long, 6.5 mm thick, 6.4 mm bar outside the slot, rounded edges; wider than the 65 mm resin plate, so print it on edge or tilted), 18.5 mm above the arm (lid 6 mm, top level with the start of the button bevel; button cables leave through tunnels at the pocket floor). About 90 g (estimate). The parked tail loops about 35 mm behind the pack.
- `CowEye_wrist_pack_v2_tray.stl`, `_lid.stl`: the two printed parts. STEP files come from the live model (Share, then Export).

Not measured or tested: forearm curve (54 mm radius, from the 4 to 4.5 inch across that Jack measured), magnetic socket size, plug pocket fit and how well it keeps water out, button pocket fit, radio range, sealing of the lid joint. Have someone qualified check the design before it is used.

## Parts list (checked 2026-12-31; prices US$, each)

| Part | What | Price | Notes |
|---|---|---|---|
| Seeed XIAO ESP32-C3 | radio board | about 5 | already chosen; fit its antenna |
| 102050 LiPo, 3.7 V 1000 mAh, 10 x 20 x 50 mm, protected, 1.25 mm 2-pin plug (AKZYTUE, already bought) | battery | bought | needs a mating 1.25 mm socket lead, or cut the plug and solder to the BAT pads |
| Adafruit 5978 | USB-C plug breakout, 5.1k on CC built in, 24.1 x 14.3 x 3.1 mm | about 3 | the charging tail's plug; solder 2-core lead to VBUS and GND, cover in glue-lined heat-shrink |
| Adafruit 5358 | 4-contact magnetic pogo connector, right angle, BOTH halves, 0.1 in pitch | 6.50 | one half in the pack wall, the other on the finger cord; size not published |
| Adafruit 5412 (optional) | 60 cm cable with the 4-contact magnetic head moulded on, all 4 wires | 4.95 | ready-made finger cord; out of stock at Adafruit on 2026-12-31 |
| 18 x 18 x 6 mm stick-on buttons | Speed down, Stop, Speed up | owned | 2 spares in hand, 1 more needed |
| 3 mm LED + 330 ohm | status light | cents | |
| 2.2 mm thread-forming screws, 10 mm | lid, 4 off | cents | |
| 2 inch (51 mm) elastic strap, 1 off; 2 to 3 mm neoprene pad | arm mount | few dollars | |
