# One-piece finger remote, v4: slimmer back, real UWB board (2027-01-01)

The same layout as `../one-piece-remote-v3/`, with 1.4 mm taken out of the back and the UWB board drawn to its real size.

- Live, editable model: https://claude.ai/artifact/5SBRHP3pPA9xcKujSZBFur
- The back stands 14.8 mm off the finger (v3: 16.2). The box is 0.4 mm longer across the finger (33.6 mm), so the UWB board has room. About 33 g with everything in it (estimate).
- **UWB board:** REYAX RYUW122_Lite, sizes read from the maker's 3D model: 17 x 25 mm board, antenna 5.2 mm past the end, 30.2 mm in all, 3.2 mm thick without the pin header. Antenna end toward the thumb, above the top of the battery.
- **Battery:** 602535 LiPo, 6 x 25 x 35 mm at most, with a protection board.
- **Back switches:** 6 x 6 x 8 mm, stems 1.4 mm out of the cover.
- Where the 1.4 mm came from: a thinner tray with rails (the sheet has no window now), less slack over the battery, and a relief in the cover over the USB-C socket. What is left above the battery is the boards themselves plus room for solder joints.
- `button`, `bay_w`, `bay_d`, `lid_t` and `channel_d` are in both `body.part.txt` and `lid.part.txt`; change both files together.

## Print (tough resin)

| File | Quantity |
|---|---|
| `one_piece_v4_body.stl` | 1 |
| `one_piece_v4_lid.stl` | 1 |
| `one_piece_v4_tray.stl` | 1 |

## Assembly notes

- Snip the UWB board's header pins off on both sides, flush with the plastic bar and with the board, and solder wires to what is left. The board does not fit with its pins on.
- Keep solder joints under the XIAO lower than 0.5 mm, or bring those wires in from the top.
- Fold the switch legs up against the switch sides or trim them, so no sharp end points at the battery. A dab of glue holds each switch on its post.
- Order: main buttons and cables, battery, tray, switches, boards, cover.

## Tested, guessed and open

- No overlapping parts in the model. Simulated ring flex as before: about 11 N opens it 2 mm, margin about 3, with assumed tough-resin figures.
- XIAO height (4.4 mm over the USB-C socket) and the switch sizes are typical figures, not measured.
- The USB-C socket sits close under the stick-on antenna, closer than in v3. Range is untested for both radios.
- Run time, charging, seals and firmware: see the v3 README.
- Not printed or fit-checked. Have someone qualified check the design before it is used.
