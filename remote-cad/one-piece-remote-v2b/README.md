# One-piece finger remote, v2b: bought square buttons (2027-01-01)

**Printed and tried on 2027-01-01:** the 22 mm ring fits well; the printed caps for the back switches did not work well. Superseded by `../one-piece-remote-v3/`.

The same remote as `../one-piece-remote-v2/` (frozen, being printed), but with the two bought 18 x 18 x 6 mm stick-on buttons from proto 1B in place of the 12 mm switches, printed caps and button cover.

- Live, editable model: https://claude.ai/artifact/PYB3UnmCvYaHon1MA87qBe
- Size: 40.5 mm along the finger (v2: 39), 32.2 x 34.5 mm across, about 22.5 g (estimate). Ring, battery, XIAO, antenna and the two small back switches are as in v2.
- Buttons glue into 4.5 mm deep pockets, so only their bevel and plunger stand above the rim. The battery box rises behind them to just under the plunger tops.
- Wires: each cable drops through a notch behind its button into a hidden trough, then all four wires go through one 3 x 3.2 mm hole between the battery and the small switches. Cut the outer jacket off just past the button; the full cables do not fit through the hole. Fill the notches with glue.
- `button` (18 mm) and `channel_d` (22 mm) are in both `body.part.txt` and `lid.part.txt`; change both files together.

## Print (tough resin)

| File | Quantity |
|---|---|
| `one_piece_v2b_body.stl` | 1 |
| `one_piece_v2b_lid.stl` | 1 |
| `one_piece_v2b_small_cap_print_2.stl` | 2 (same part as v2) |

## Tested, guessed and open

- Simulated only, with assumed tough-resin figures (1500 MPa stiffness, 35 MPa strength): about 11 N opens the ring 2 mm with a margin of about 3, the same as v2. Repeated use is not tested.
- Measure the buttons first: the pockets are 18.3 mm, for the 18 mm in the listing. The cable's place (middle of one side, about 1.6 mm up) and thickness (2.6 mm) are guesses.
- The open points in the v2 README apply here too: ring size, charging current for the small cell, antenna range, no seals, firmware not written.
- Have someone qualified check the design before it is used.
