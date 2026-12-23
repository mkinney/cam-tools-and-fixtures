# Jaws for a 4 in milling vise

Three pairs of jaws for a common 4 in milling vise ("Kurt type"), drawn in [SolidCraft](https://solidcraft.io/). Every size is a named parameter.

**These jaws were drawn but have not been machined by anybody yet. Check the sizes against your own vise before you cut.**

| Folder | What |
|---|---|
| `soft-jaws-step-4in/` | A pair with a step at the top. The part sits on a seat 1/4 in below the jaw top, and the upper faces clamp it. A relief groove in the inside corner keeps a burr or a chip from holding the part off the seat. The lower faces carry two counterbored screw holes each. |
| `v-jaws-4in/` | A plain fixed jaw and a V jaw. The V jaw has a horizontal and a vertical 90° V-groove for round bar, with a relief groove at the bottom of each V. |
| `plastic-face-jaws-4in/` | Two metal jaws, each with a thin plastic face (3/16 in) in a shallow pocket. The metal does the holding; the plastic only keeps a finished part from being marked. Four bodies: fixed jaw, movable jaw, and a face for each. `plastic-face-jaws-4in-face.step` is the face alone, laid flat, for milling from sheet or printing. |

Each folder holds `<name>.sc` (the SolidCraft design with its parameters), `<name>.step` (all bodies, millimetres) and `<name>.png` (the picture).

![soft-jaws-step-4in](soft-jaws-step-4in/soft-jaws-step-4in.png)
![v-jaws-4in](v-jaws-4in/v-jaws-4in.png)
![plastic-face-jaws-4in](plastic-face-jaws-4in/plastic-face-jaws-4in.png)

## Plastic-face jaws

**For finishing and light work, not for roughing. Plastic creeps and is slippery: check that the part cannot move before you cut.**

- **How the force goes into metal.** Each metal jaw has a pocket 1/8 in deep (`pocket_d`) in its face, open at the top, with a 1/4 in ledge under the face and one at each end. The face sits on the bottom ledge and between the end ledges, with its whole back on the pocket floor. A push down goes into the bottom ledge, a push sideways into an end ledge, and the clamping force into the pocket floor. The screws only keep the face in the pocket.
- **The metal never touches the part.** The plastic stands 1/16 in (`proud`) in front of the metal face, the ledges included.
- **Fixing: two #6 socket flat head cap screws from the front**, into 6-32 tapped holes in the pocket floor. A hex key takes the face off with the jaw still on the vise. Each head sits 1/32 in (`fs_below`) below the plastic face. What was dropped, and why:
  - Magnets: an aluminium jaw does not attract them, so both parts would need magnets or steel inserts, which makes the face thicker.
  - Counterbored cap screws: a #6 cap screw head is 0.138 in tall, so the face would have to be about 1/4 in or more.
  - Tape or glue: the face cannot be taken off cleanly and put back in the same place.
- **The jaw's own mounting screws are covered on purpose.** Chips stay out of their counterbores. To take the jaw off the vise, take the face off first (two screws).
- **Thin, flat, the same part both sides.** 3/16 in is the least a #6 flat head allows: it leaves 0.077 in of plastic under the countersink. The face is a flat plate with two countersunk holes and two rounded lower corners (to clear the pocket's corner radius). The same part fits both jaws. Mill it from sheet or print it flat, countersinks up.
- **Flat for now.** A part's outline can be cut or printed into the face later. Keep such a cut clear of the countersinks: the screw heads are only 1/32 in below the face.
- **Heat growth.** The face is 0.010 in (`fit_gap`) short of the pocket at each end. That covers the face warming about 68 °F (38 °C) more than the jaw, for the plastic that grows most in NOTES.md; the others get more. The face can always grow upward, since the pocket is open at the top.
- **Which plastic.** Acetal is the first choice: of the four in NOTES.md it is the stiffest and creeps least, and nylon is close behind. HDPE and polypropylene are a quarter as stiff or less under a long load, so use them only for very light clamping.

`opening` is the gap between the two plastic faces. The frame is as on the V jaws: Y = 0 on the fixed jaw's plastic face, Z = 0 at the jaw bottom.

## Step jaws: how a part sits

- The lower part of each jaw is the full 1.5 in thick. Over the top 1/4 in (`step_h`), the face is cut back by 1/4 in (`step_d`). That leaves a seat 3/16 in wide (`step_d - relief_r`).
- A part sits on both seats, with its sides against the upper faces. So 1/2 in stock is clamped over its lower 1/4 in, and its upper 1/4 in stands free above the jaws. Any part taller than `step_h` stands above the jaw top.
- `opening` is the gap between the **lower** faces. The gap between the upper faces is `2 x step_d + opening`.
- For a part of width W, set `opening` = W - 2 x `step_d` = W - 0.5 in. Example: a 1.25 in wide part needs `opening` = 0.75 in.
- The narrowest part the step holds is 2 x `step_d` = 0.5 in wide, at `opening` = 0. Make it a little wider, so the lower faces do not meet before the part is gripped.

## Where the model sits

Both models use the frame of CamCraft's built-in vise:

- The origin is on the fixed jaw's clamping face (the face that touches the part), centred along the jaws.
- X runs along the jaws. The fixed jaw is on the +Y side, and the movable jaw opens toward -Y.
- Step jaws: Y = 0 is the fixed jaw's **upper** face, and its lower face is at Y = -`step_d`. Z = 0 is the seat, the plane the part's bottom sits on, as on CamCraft's vise floor. The jaws reach from Z = -1.5 in to Z = +0.25 in.
- V jaws: Y = 0 is the plain fixed jaw's face, and Z = 0 is the bottom of the jaws.
- Plastic-face jaws: Y = 0 is the fixed jaw's plastic face, and Z = 0 is the bottom of the jaws.
- The files are saved closed, with `opening` = 0: the lower faces touch (step jaws), or the faces touch (V jaws, plastic faces).
- The flat face file `plastic-face-jaws-4in-face.step` has its back on Z = 0, the countersinks up, and is centred on X and Y.

## Import into CamCraft

Import the `.step` as a model, then mark it as a fixture. Through CamCraft's MCP tools, that is `import_model` and then `add_fixture`. Use the STEP files: CamCraft does not import the multi-body `.sc` files yet.

To clamp a part, set `opening` and export the STEP again. Both jaws are in one model, so they move together. On the V jaws and the plastic-face jaws, move the fixture (`move_fixture`) by the height of your jaws above your part's Z reference.

## Parameters

Change them in SolidCraft, or from the command line:

`solidcraft-cli run --in soft-jaws-step-4in.sc --param "opening=0.75 in" --out my-jaws.step`

All three designs share the jaw blank and the mounting screw sizes (on the plastic-face jaws the counterbores start at the pocket floor):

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
| `head_below` | 1/16 in (1.59 mm) | how far the screw head sits below the face it is in |
| `cb_depth` | `head_h + head_below` = 7/16 in (11.11 mm) | counterbore depth |
| `opening` | 0 in | step jaws: gap between the lower faces; V jaws: gap between the faces; plastic-face jaws: gap between the plastic faces |

Step jaws only:

| Parameter | Default | What |
|---|---|---|
| `step_h` | 0.25 in (6.35 mm) | height of the upper face: how far the seat sits below the jaw top |
| `step_d` | 0.25 in (6.35 mm) | how far the upper face is cut back from the lower face |
| `relief_r` | 1/16 in (1.59 mm) | radius of the corner relief, centred on the inside corner. The seat left is `step_d - relief_r` = 3/16 in. |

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

Plastic-face jaws only:

| Parameter | Default | What |
|---|---|---|
| `face_t` | 3/16 in (4.76 mm) | plastic face thickness |
| `proud` | 1/16 in (1.59 mm) | how far the plastic stands in front of the metal |
| `pocket_d` | `face_t - proud` = 1/8 in (3.18 mm) | pocket depth in the metal jaw face |
| `ledge_h` | 1/4 in (6.35 mm) | height of the metal ledge under the face |
| `ledge_w` | 1/4 in (6.35 mm) | width of the metal ledge at each end |
| `pocket_r` | 1/8 in (3.18 mm) | radius of the pocket's two lower corners: the end mill's radius or more. The face's corners have the same radius. |
| `fit_gap` | 0.010 in (0.25 mm) | gap between the face and the pocket at each end, for fit and heat growth |
| `face_w` | `jaw_w - 2 x ledge_w - 2 x fit_gap` = 3.48 in | face width |
| `face_h` | `jaw_h - ledge_h` = 1.5 in | face height, from the ledge to the jaw top |
| `fs_s` | 1.25 in (31.75 mm) | face screw spacing, centre to centre |
| `fs_z` | `ledge_h + face_h / 2` = 1 in | face screw height above the jaw bottom |
| `fs_d` | 0.138 in | #6 screw body diameter |
| `fs_head_d` | 0.307 in | #6 socket flat head diameter, theoretical sharp, max |
| `fs_angle` | 82 deg | countersink angle (the head is 80° ± 2°) |
| `fs_below` | 1/32 in (0.79 mm) | how far the screw head sits below the plastic face |
| `cs_d` | `fs_head_d + 2 x fs_below x tan(fs_angle/2)` = 0.361 in | countersink diameter at the face |
| `fs_clear` | 0.170 in (#18 drill) | screw hole in the plastic, normal fit |
| `fs_tap` | 0.113 in (#33 drill) | tap drill for 6-32 in the metal |
| `tap_depth` | 1/2 in (12.7 mm) | tap drill depth from the pocket floor |

The face screws are #6-32 socket flat head cap screws, 1/2 in long overall: 11/32 in of screw goes into the metal, about 2.5 times its diameter. Use a longer screw if you make `face_t` thicker.

Limits that the model does not check:

- Step jaws: the seat and its relief must stay above the counterbores, so `step_h + relief_r <= jaw_h - hole_z - cb_d/2`. With the defaults, `step_h` may go up to 0.685 in.
- V jaws: the horizontal V must stay clear of the counterbores and the jaw top. With the defaults, 0.124 in of face is left below the V and 0.124 in above it.
- The vertical V must stay between the screw holes, so `vv_x + vv_d * tan(v_angle/2)` must be less than `hole_s/2 - cb_d/2` = 0.94 in.
- Plastic-face jaws: the countersink must not go through the face. Plastic left under it: `face_t - (cs_d - fs_clear) / 2 / tan(fs_angle/2)` = 0.077 in at the defaults. A thinner face needs a smaller screw.
- The mounting counterbores must stay on the pocket floor, above the ledge: `hole_z - cb_d/2 >= ledge_h` (0.375 in against 0.25 in).
- The face screws must clear the mounting counterbores: `hole_s/2 - fs_s/2` must be more than `cb_d/2 + cs_d/2` (0.625 in against 0.493 in).

## Bar sizes the V's hold

| V | Depth | Smallest bar (stands proud of the V face) | Largest bar (touches the V edge) |
|---|---|---|---|
| horizontal | 0.25 in | 0.207 in (5.3 mm) | 0.707 in (18.0 mm) |
| vertical | 0.5 in | 0.414 in (10.5 mm) | 1.414 in (35.9 mm) |

- Stay away from the largest size.
- With a bar of diameter D in a V of depth d, set `opening` = D/2 x (1 + √2) - d. Example: a 1/2 in bar in the horizontal V needs 0.354 in.
- The bar's centre is D/2 from the plain fixed jaw. The horizontal V sets the centre's height, and the vertical V sets its X, whatever the bar's size.
- In the horizontal V, the top of every bar stays below the jaw top (the largest bar reaches 1.730 in, the jaw top is at 1.75 in). Use it for cross holes through the gap between the jaws, and for work on bar ends that stick out past the jaws. To work on the top of a bar, stand it in the vertical V.

## What to check first

1. Measure your own vise's jaws and screws, and change the parameters to match: width, height, thickness, hole spacing, hole height and screw size. The source page gives the hole height (0.69 in) without saying which face it is measured from. Here it is read from the bottom.
2. Use the screws that fit your vise. Their thread and length are not given here. The head must sit in the 7/16 in counterbore.
3. Step jaws: the part sits on the two 3/16 in seats. Check that both seats are clean. A burr on the part's bottom edge goes into the corner relief, but a part with a large chamfer or radius there may sit on its edge, not on its bottom.
4. V jaws: use bar sizes from the table above.
5. Plastic-face jaws: mill the pocket with an end mill of radius `pocket_r` or less (1/4 in diameter at the defaults). Check that the face sits flat on the pocket floor and on the bottom ledge, and that its front is 1/16 in proud of the metal everywhere. Take a light cut and check that the part has not moved.

How the models were checked, where the sizes come from and the design rules used: [NOTES.md](NOTES.md).

## Licence

The models and pictures in `fixtures/models/` are under CC BY 4.0. The scripts in `fixtures/models/builder/` are under MIT (`LICENSE`).
