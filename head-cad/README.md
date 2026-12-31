# Control head enclosure CAD

The current design is **v4**, in `v4/`. It matches the rev A board in `pcb/revA/`. It has not been updated for the rev B board yet.

![Head v4](head_preview.png)

`head_preview.png` in this folder is always a copy of the current version's preview.

| Folder | Status | What it is |
|---|---|---|
| `v4/` | Current | Flush 101 mm head on the motor end cap, matched to PCB rev A: encoder window, USB-C bung, three sealed buttons, light pipe, breather. |
| `v3/` | Superseded | Same shell as v4 before the board layout existed. |
| `v1/` | Superseded | 112 mm head with a heatsink plate and 50 W resistor under the floor. |
| `v0/` | Superseded | First blocky concept: sleeve over the motor can with a side lead pocket. |

Each folder holds STEP and STL files, a preview image and the CadQuery script that made them.

Not in the model yet: the battery dock (still a placeholder) and the M12 charge socket from the built-in charger proposal.
