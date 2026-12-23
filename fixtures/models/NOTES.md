# Notes on the 4 in soft jaws

How the models in this folder were checked, where their sizes come from, and the design rules used. For what they are and how to use them, see [README.md](README.md).

## Checks done (solidcraft-cli 0.68.0)

- Every jaw is one valid closed solid (1 shell, no feature or parameter errors). The STEP files read back with the same volumes.
- The jaws do not overlap: `inspect.interference` found nothing (exact check, nothing left unchecked). When closed, the lower faces (step jaws) or the faces (V jaws) touch.
- Volumes, model vs. hand calculation:
  - step jaw: 158451.3 vs 158451.3 mm³ each
  - plain fixed jaw: 163151.4 vs 163151.6 mm³
  - V jaw: 151943.2 vs 151943.3 mm³
- Step jaws, measured from the model (frame as in the README: Y = 0 on the fixed jaw's upper face, Z = 0 on the seat):
  - holes: 13/32 in through, counterbore 5/8 x 7/16 in deep, at X ±1.25 in and Z -0.81 in (0.69 in above the jaw bottom), entering the lower faces, which meet at Y -0.25 in when closed
  - corner relief: R 1/16 in, its axis on the inside corner at Z 0 (Y 0 on the fixed jaw, Y -0.5 in on the movable jaw when closed)
  - seat: 3/16 in wide at Z 0. Gap between the upper faces when closed: 0.5 in
  - 21 probe points (`inspect.classify_points`) on both sides of each face, in the seat, the relief, the counterbore and the hole: all inside or outside as expected
  - bounds, closed: X ±50.8, Y -44.45 to 31.75, Z -38.1 to 6.35 mm
- V jaws, measured back from the STEP file:
  - holes: 13/32 in through, counterbore 5/8 x 7/16 in deep, at X ±1.25 in and Z 0.69 in
  - V flanks: 45.00° each side (90° included)
  - horizontal V: Z 1.126 to 1.626 in at the face
  - vertical V: X ±0.5 in at the face
  - relief: R 1/16 in at each V bottom
- The screw head (0.375 in max) sits 1/16 in below the face it enters, on both pairs.
- Wall left behind each counterbore: 1.0625 in (27.0 mm) on both pairs.
- Step jaws: material between the counterbore top and the bottom of the corner relief, 0.435 in (11.05 mm). Wall behind the relief, 1.1875 in (30.2 mm).
- V jaws: wall left behind each V, relief included: horizontal 1.1875 in (30.2 mm), vertical 0.9375 in (23.8 mm).
- Other sizes, rebuilt from the `.sc` files, one solid each and the volumes as calculated:
  - step jaws: `opening` 1 in; `step_h` 0.5 in; `jaw_h` 1.5 in; `jaw_t` 1.25 in; `step_d` 0.375 in; `jaw_h` 1.5 in with `step_h` 0.375 in
  - V jaws: `jaw_h` 1.5 in with `vh_d` 0.2 in; `opening` 1 in
- The step limit `step_h + relief_r <= jaw_h - hole_z - cb_d/2`: 0.7475 in at the defaults, so `step_h` up to 0.685 in. With a 1.5 in jaw, up to 0.435 in.

## Import into CamCraft

Tested headless with `camcraft-cli mcp` (CamCraft 0.33.0, no window), `import_model` then `add_fixture`:

- Both STEP files import with one note only, "length unit: mm (stated by the file)", and become fixtures. Their bounds in CamCraft match the models:
  - step jaws: X -50.8 to 50.8, Y -44.45 to 31.75, Z -38.1 to 6.35 mm
  - V jaws: X -50.8 to 50.8, Y -38.1 to 38.1, Z 0 to 44.45 mm
- The `.sc` files are refused: "multi-body designs are not imported yet".
- CamCraft's built-in standard vise puts its origin on the fixed jaw's clamping face, at the floor the stock sits on. A grip step is offered only on its self-centering vises, and there the origin is on the ledge. So the step jaws have Z = 0 on their seat.
- Not tested: the import in the app window, and a toolpath checked against these fixtures.

## Bar sizes: how they are worked out

For a 90° V of depth d (face to sharp bottom), a bar of radius R lies with its centre R x √2 behind the bottom. It touches each flank at a distance R from the bottom.

- **It touches the flanks, not the relief:** R > `v_relief_r` (1/16 in). This limit never decides.
- **It touches the flanks inside the V:** the flank is d x √2 long, so R <= d x √2. At that limit the bar touches the very edge of the V.
- **It stands proud of the V jaw face, so the plain jaw can clamp it:** the bar's front is R x √2 + R from the bottom, which must be more than d. So R > d / (1 + √2) = 0.414 d.
- The gap between the faces with the bar clamped is R x (1 + √2) - d.
- In the horizontal V, the bar's top is at `vh_z` + R: at most 1.376 + 0.354 = 1.730 in, below the 1.75 in jaw top. A 90° V touches the bar 45° above its centre, and that contact must stay below the jaw top, so a bar can never stand more than 0.29 R above it. Moving the V up gains little, so the horizontal V stays where it is.

Carr Lane (p. 72) and Hoffman (p. 34) both say to place a vee so that differences in the part's size do not move the dimension that matters. Here the V sets the centre in Z (horizontal V) or in X (vertical V), and the flat fixed jaw is the datum for Y.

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

The makers agree on width, thickness, hole spacing and screw size. They differ on height: 1.75 in (Haas) and 1.5 in (McMaster). 1.75 in is the default because it comes from the same page as the hole height. For a 1.5 in jaw, set `jaw_h` to 1.5 in, and on the V jaws `vh_d` to 0.2 in. That size was tested: it leaves 0.05 in of face above and below the V, and the step jaws keep their 1/4 in step. Vendor names here only state fit. No vendor CAD or drawing was used.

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
