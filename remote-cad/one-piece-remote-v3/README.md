# One-piece finger remote, v3: thicker back (2027-01-01)

Follows the v2b print: the 22 mm ring fits well, the printed back button caps did not work well, and there is room to spare behind the finger. Supersedes v2b for new prints.

**Being printed (2027-01-01), frozen.** `../one-piece-remote-v4/` follows it, 1.4 mm thinner.

- Live, editable model: https://claude.ai/artifact/BuZu6Y6yzTBnJLG8UnA6dH
- The back now stands 16.2 mm off the finger (v2b: 8.4). 40.5 mm along the finger, 41.2 x 34.5 mm across with the stems, about 33 g with everything in it (estimate; v2b 22.5 g). Ring and main buttons are unchanged.
- **Back switches:** 6 x 6 x 8 mm tact switches. Their own stems come through 4.3 mm holes and stand 1.2 mm out, with no printed caps. Each stands on a solid post. The 12 mm kind is too long: it would reach into the battery.
- **Battery:** room for a 602535 LiPo (6 x 25 x 35 mm, 500 mAh class) against the finger. Get one with a protection board.
- **Board tray:** a thin plate between the battery and the boards. The XIAO sits on one half, the UWB radio on the other.
- **UWB radio:** space for a REYAX RYUW122_Lite, header pins left off. The module is 13 x 16.7 mm (datasheet); the small board it sits on was guessed at 18 x 26 mm. The maker's 3D model says 17 x 25 mm plus 5.2 mm of antenna, 30.2 mm in all, which fits this 30.6 mm bay with 0.2 mm to spare at each end once the header pins are snipped off. Put its antenna end toward the thumb, and keep wires from crossing it. The remote works without it.
- `button`, `bay_w`, `bay_d`, `lid_t` and `channel_d` are in both `body.part.txt` and `lid.part.txt`; change both files together.

## Print (tough resin)

| File | Quantity |
|---|---|
| `one_piece_v3_body.stl` | 1 |
| `one_piece_v3_lid.stl` | 1 |
| `one_piece_v3_tray.stl` | 1 |

## Assembly notes

- Order: main buttons and their cables, battery, tray, switches, boards, cover. Both button cables pass through one 5.6 x 3.2 mm hole.
- Fold the switch legs up against the switch sides or trim them, so no sharp end points at the battery. A dab of glue holds each switch on its post.
- Cover the window in the tray with Kapton tape, so solder joints under the XIAO cannot touch the battery.
- Stick the tray to the battery with thin foam tape.

## Tested, guessed and open

- Simulated only, with assumed tough-resin figures: about 11 N opens the ring 2 mm with a margin of about 3, as before. The heavier, deeper back has not been tried on a finger and may twist the ring more.
- Run time (estimates): about 4 h without the radio, 1.5 to 2 h with it. Its datasheet says 181 mA receiving.
- The XIAO ESP32-C3 charges at 380 mA (Seeed). Check that the battery allows that.
- UWB range on a hand, and with the battery and the second antenna this close, is unproven. Test the radios on their own first (`firmware/uwb_test/`).
- No seals. Sleep, speed, off/on and combined radio firmware is not written.
- Not printed or fit-checked. Have someone qualified check the design before it is used.
