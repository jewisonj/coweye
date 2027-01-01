# CowEye wrist remote pack, 123A version, v0 (concept, 2026-12-31)

Sister of the rechargeable pack in `../wrist-pack-v2/`. Same flat button deck, side cord pocket and single 2 inch strap, but powered by one swap-out CR123A cell. Not built or tested. Have someone qualified check the design before it is used.

Live model: https://claude.ai/artifact/BTC2RfUPMM2QEtgzS31xtr

- One CR123A (17 x 34.5 mm) lies across the elbow end under its own door: one M3 coin-slot screw into a brass insert, tongue tucked under the lid.
- Power: cell -> 5 V step-up module (Pololu U1V11F5 class, about 11 x 15 mm) -> XIAO 5V pin. The XIAO's battery pads are not used, so nothing in the pack can charge the cell. No charging tail and no USB opening (lid off to load firmware).
- Antenna: Seeed's stick-on film (40 x 20 x 0.2 mm on their sheet for the A-01) sits in a 0.6 mm seat under the hand end of the lid, away from the cell, buttons and arm. The hand-end lid screws moved inboard to clear it.
- Size: 114 x 45 mm body, 74 mm across the strap wings (6.5 mm thick, rounded, 52.5 x 6.3 mm slot; wider than the 65 mm resin plate, so print it on edge or tilted), 14.5 mm above the arm at the buttons (lid 6 mm, cable tunnels at the pocket floor) and 21 mm at the cell door. About 105 g with cell (estimate).
- Prints: tray, lid, door (STL here; STEP from the live model's Share > Export).

Not drawn or decided yet: the cell's spring contacts, reverse-battery protection, a diode between the step-up and the 5V pin (so a USB cable can never push current back toward the cell), gasket. Antenna performance inside the pack is untested.
