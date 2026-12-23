# Soft jaws for a 4 in milling vise

Two pairs of jaws for a common 4 in milling vise ("Kurt type"), drawn in [SolidCraft](https://solidcraft.io/). Every size is a named parameter.

**These jaws were drawn but have not been machined by anybody yet. Check the sizes against your own vise before you cut.**

| Folder | What |
|---|---|
| `soft-jaws-step-4in/` | A pair with a step to set the part on. There is a relief groove in the inside corner of each step, so a burr on the part or a chip cannot hold the part off the seat. Each jaw has two counterbored screw holes. |
| `v-jaws-4in/` | A plain fixed jaw and a V jaw. The V jaw has a horizontal and a vertical 90° V-groove for round bar, with a relief groove at the bottom of each V. |

Each folder holds `<name>.sc` (the SolidCraft design with its parameters), `<name>.step` (both jaws, millimetres) and `<name>.png` (the picture). `builder/` holds the scripts that made them.

![soft-jaws-step-4in](soft-jaws-step-4in/soft-jaws-step-4in.png)
![v-jaws-4in](v-jaws-4in/v-jaws-4in.png)

## Where the model sits

The frame is the same as CamCraft's built-in vise:

- The origin is on the fixed jaw's clamping face, centred along the jaws. That face is the vise's jaw line.
- X runs along the jaws. The fixed jaw is on the +Y side, and the movable jaw opens toward -Y.
- Z = 0 is the bottom of the jaws, not the vise floor.
- `opening` is the gap between the two clamping faces. The files are saved closed. On the step jaws, closed means the two ledges touch, so `opening` = 2 x `step_d` = 0.5 in. On the V jaws, closed means the faces touch, so `opening` = 0.

To clamp a part, set `opening` to the part's width and export the STEP again. The STEP holds both jaws as one model, so they move together in CamCraft.

## Import into CamCraft

Import the `.step` as a model, then mark it as a fixture. Through CamCraft's MCP tools, that is `import_model` and then `add_fixture`.

Tested headless with `camcraft-cli mcp` (CamCraft 0.33.0, no window):

- Both STEP files import with no notes other than "length unit: mm (stated by the file)". They become fixtures, and the bounds match the models (step jaws -50.8..50.8, -44.45..31.75, 0..44.45 mm).
- The `.sc` files are refused: "multi-body designs are not imported yet". Use the STEP files.
- Not tested: the import in the app window, and a toolpath checked against these fixtures.

If your vise's jaws sit at a different height from your part's Z reference, move the fixture by that amount (`move_fixture`).

## Parameters

Change them in SolidCraft, or from the command line:

`solidcraft-cli run --in soft-jaws-step-4in.sc --param "opening=1.25 in" --out my-jaws.step`

Both designs share the jaw blank and screw sizes:

| Parameter | Default | What |
|---|---|---|
| `jaw_w` | 4 in (101.6 mm) | jaw width, along X |
| `jaw_h` | 1.75 in (44.45 mm) | jaw height |
| `jaw_t` | 1.5 in (38.1 mm) | jaw blank thickness |
| `hole_s` | 2.5 in (63.5 mm) | screw hole spacing, centre to centre |
| `hole_z` | 0.69 in (17.5 mm) | screw hole centre height above the jaw bottom |
| `hole_d` | 13/32 in (10.32 mm) | clearance hole for a 3/8 in socket head cap screw |
| `cb_d` | 5/8 in (15.88 mm) | counterbore diameter |
| `head_h` | 0.375 in (9.53 mm) | screw head height, max |
| `head_below` | 1/16 in (1.59 mm) | how far the screw head sits below the clamping face |
| `cb_depth` | `head_h + head_below` = 7/16 in (11.11 mm) | counterbore depth |
| `opening` | see above | gap between the clamping faces |

Step jaws only:

| Parameter | Default | What |
|---|---|---|
| `step_h` | 0.25 in (6.35 mm) | height of the seat above the jaw bottom |
| `step_d` | 0.25 in (6.35 mm) | how far the ledge stands out of the clamping face |
| `relief_r` | 1/16 in (1.59 mm) | radius of the corner relief, centred on the corner. The seat left for the part is `step_d - relief_r` = 3/16 in. |

V jaws only:

| Parameter | Default | What |
|---|---|---|
| `v_angle` | 90 deg | included angle of both V's |
| `vh_d` | 0.25 in (6.35 mm) | depth of the horizontal V, from the face to the sharp bottom |
| `vv_d` | 0.5 in (12.7 mm) | depth of the vertical V |
| `v_relief_r` | 1/16 in (1.59 mm) | radius of the relief at each V bottom |
| `vh_z` | `(hole_z + cb_d/2 + jaw_h) / 2` = 1.376 in | height of the horizontal V, midway between the counterbore top and the jaw top |
| `vv_x` | 0 in | X position of the vertical V |
| `big` | 2 in | size of the helper boxes that cut the V's; no need to change it |

Limits that the model does not enforce:

- Step jaws: the counterbore must stay clear of the step, so `step_h + relief_r <= hole_z - cb_d/2`. The defaults allow up to 0.315 in.
- V jaws: the horizontal V must stay clear of the counterbores and the jaw top. With the defaults, 0.124 in of face is left below the V and 0.124 in above it.
- The vertical V must stay between the screw holes, so `vv_x + vv_d * tan(v_angle/2)` must be less than `hole_s/2 - cb_d/2` = 0.94 in.

## Bar sizes the V's hold

For a 90° V of depth d (face to sharp bottom), a bar of radius R lies with its centre R x √2 behind the bottom. It touches each flank at a distance R from the bottom.

- **It touches the flanks, not the relief:** R > `v_relief_r` (1/16 in).
- **It touches the flanks inside the V:** the flank is d x √2 long, so R <= d x √2. At that limit, the bar touches the very edge of the V, so stay below it.
- **It stands proud of the V jaw face, so the plain jaw can clamp it:** the bar's front is at R x √2 + R from the bottom, which must be more than d. So R > d / (1 + √2) = 0.414 d.

| V | Depth d | Smallest bar (proud of the face) | Largest bar (contact at the V edge) |
|---|---|---|---|
| horizontal | 0.25 in | 0.207 in (5.3 mm) | 0.707 in (18.0 mm) |
| vertical | 0.5 in | 0.414 in (10.5 mm) | 1.414 in (35.9 mm) |

The relief limit (a bar over 1/8 in) is never the one that decides. When a bar of diameter D is clamped, the gap between the jaw faces is `opening` = D/2 x (1 + √2) - d. For example, a 1/2 in bar in the horizontal V leaves 0.354 in.

The flat fixed jaw is the datum for Y: the bar's centre is D/2 from that face. The V sets the centre in Z (horizontal V) or in X (vertical V) whatever the bar's size. Carr Lane (p. 72) and Hoffman (p. 34) both say to place a vee so that differences in the part's size do not move the dimension that matters.

## What to check first

1. Measure your own vise's jaws and screws, and change the parameters to match: width, height, thickness, hole spacing, hole height and screw size. The hole height on the source page (0.69 in) does not say which face it is measured from. Here it is read as measured from the bottom.
2. The screw thread and length are not given here. Use the screws that fit your vise, with the head sitting in the 7/16 in counterbore.
3. Step jaws: the part seats on the two 3/16 in ledges. Check that both ledges are clean, and that the part does not reach into the corner relief.
4. V jaws: use bar sizes from the table above, away from the largest size.

## Checks done (solidcraft-cli 0.68.0)

- Every jaw is one valid closed solid (1 shell, no feature or parameter errors). The STEP files read back with the same volumes.
- The jaws do not overlap: `inspect.interference` found nothing (exact check, nothing left unchecked). When closed, the ledges or faces touch.
- Volumes, model vs. hand calculation:
  - step jaw: 139029.5 vs 139029.5 mm³ each
  - plain fixed jaw: 163151.4 vs 163151.6 mm³
  - V jaw: 151943.2 vs 151943.3 mm³
- Measured back from the STEP files:
  - holes: 13/32 in through, counterbore 5/8 x 7/16 in deep, at X ±1.25 in and Z 0.69 in
  - V flanks: 45.00° each side (90° included)
  - horizontal V: Z 1.126 to 1.626 in at the face
  - vertical V: X ±0.5 in at the face
  - relief: R 1/16 in at each V bottom and in each step corner
  - step seat: 3/16 in wide at Z 0.25 in
- The screw head (0.375 in max) sits 1/16 in below the clamping face.
- Wall left behind each counterbore:
  - step jaws: 0.8125 in (20.6 mm)
  - V jaws: 1.0625 in (27.0 mm)
- Wall left behind each V, relief included:
  - horizontal V: 1.1875 in (30.2 mm)
  - vertical V: 0.9375 in (23.8 mm)
- The models also rebuild at other sizes: a 1.5 in jaw height with `vh_d` 0.2 in, a 1 in opening, and `step_h` 0.3 in with `jaw_t` 1.25 in.

## Where the sizes come from

The jaw blank, from makers' pages (read 2026-12-22):

- Haas Tooling 05-0085, a 4 in machinable vise jaw: <https://www.haastooling.com/p/05-0085>. It lists:
  - overall width 4.0 in, height 1.75 in, depth 1.5 in
  - screw spacing 2.5 in
  - screw hole height 0.69 in
  - counterbore 0.71 in, screw hole 0.41 in
- McMaster-Carr 1005N27, a machinable aluminium jaw: <https://www.mcmaster.com/product/1005N27/>. It lists:
  - 4 in wide x 1-1/2 in high x 1.5 in thick
  - holes 2-1/2 in centre to centre, 0.409 in
  - for 3/8 in mounting screws
  - a hole pattern that the page says fits most vises, Kurt among them
- Penn Tool 70-952-7, Gibraltar soft jaws for 4 in vises: <https://penntoolco.com/gibraltar-soft-jaws-for-4-vises-70-952-7>. It lists a thinner jaw (4-1/16 x 1-1/4 x 5/8 in), which is not used here.

The makers agree on width, thickness, hole spacing and screw size. They differ on height: 1.75 in (Haas) and 1.5 in (McMaster). 1.75 in is the default because it comes from the same page as the hole height. For a 1.5 in jaw, set `jaw_h` to 1.5 in and `vh_d` to 0.2 in. That size was tested, and it leaves 0.05 in of face above and below the V. Vendor names here only state fit. No vendor CAD or drawing was used.

Screw and counterbore: Machinery's Handbook, 31st ed.:

- Table 4, p. 1814 (ANSI/ASME B18.3): a 3/8 in socket head cap screw has a head diameter of 0.562 in max and a head height of 0.375 in max.
- Table 5, p. 1815: the normal-fit drill is 13/32 in and the counterbore is 5/8 in.

Haas lists a larger counterbore (0.71 in). Set `cb_d` to match your jaws.

## Design rules used

In our own words:

- **Relieve locators and leave out inside corners where chips collect.** Carr Lane, Jig and Fixture Handbook, 4th ed., pp. 41-42. Hoffman, Jig and Fixture Design, 5th ed., pp. 25, 32-33: keep the part above chips and burrs; a relief groove can take the place of a relief angle. This is the reason for the corner relief on the step and the relief at each V bottom.
- **A 90° vee is the normal angle for stable, repeatable location of round work.** A wider vee (120°) is only for larger diameters in a small space. Carr Lane, p. 71. This is the reason for `v_angle` = 90°.
- **Soft jaws are machined into custom vise-jaw fixtures.** Step jaws raise short parts without parallels and go in pairs. A V jaw holds round work horizontal or vertical and usually works against a flat jaw. Carr Lane, pp. 332, 334; Hoffman, p. 53. This is the reason for the step pair, and for the V jaw paired with a plain jaw.

## How the files were made

`builder/jaws4in.py` writes the two SolidCraft command scripts. `solidcraft-cli run <script> --save <name>.sc --out <name>.step` builds each one. `builder/pictures.sh` renders the pictures, run from the repo root.

## Licence

The models and pictures in `fixtures/models/` are under CC BY 4.0. The scripts in `fixtures/models/builder/` are under MIT (`LICENSE`).
