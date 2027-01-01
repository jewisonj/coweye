# One-piece finger remote, v2 - FROZEN 2027-01-01, being printed

Do not change these files or the live model (version 1798769764-f8fc). New work goes in a new revision folder and a new model. The version with the bought square buttons is `../one-piece-remote-v2b/`.

The whole remote on one finger: no wrist pack, no cord, no strap. An open ring holds it on, and the button holder and battery box share one rounded shape. Supersedes `../one-piece-remote-v1/`.

- Live, editable model: https://claude.ai/artifact/Y7zBa5uQkf53fJvonkBWyz
- Inside: 150 mAh LiPo (4 x 17 x 30 mm) beside a Seeed XIAO board, stick-on antenna (40 x 20 mm) in the lid, two 12 x 12 x 4.5 mm switches for Left and Right, and two 6 x 6 x 5 mm switches behind the lid for speed and off/on.
- Size: 39 mm along the finger, 32 x 34.5 mm across, back 8.4 mm off the finger, about 23 g (estimate).
- Ring: 22 mm inside diameter (69 mm around), 1.8 mm thick, 15 mm wide, 6.5 mm opening, round tip. The size is `channel_d` in both `body.part.txt` and `lid.part.txt`; change both.
- `source/`: the model's source text.

## Print (tough resin)

| File | Quantity |
|---|---|
| `one_piece_v2_body.stl` | 1 |
| `one_piece_v2_lid.stl` | 1 |
| `one_piece_v2_cover.stl` | 1 |
| `one_piece_v2_cap_print_2.stl` | 2 |
| `one_piece_v2_small_cap_print_2.stl` | 2 |

The lid has a rib along its top edge that locates it; glue or tape it. Bend the small switches' legs flat or trim them.

## Tested, guessed and open

- Simulated only, with assumed tough-resin figures (1500 MPa stiffness, 35 MPa strength): about 11 N opens the ring 2 mm with a margin of about 3. Repeated use is not tested, and ordinary brittle resin may snap.
- Guesses to measure: ring size, small switch plunger (3.5 mm across, 5 mm total height), which side is the back of the finger.
- The stock XIAO ESP32-C3 charger is too strong for a 150 mAh cell. Do not charge the cell from it unchanged.
- Antenna range is untested, there are no seals, and the sleep, speed and off/on firmware for this remote is not written.
- Being printed; not fit-checked yet. Have someone qualified check the design before it is used.
