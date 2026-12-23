# Builds the SolidCraft command scripts for three parametric jaw pairs for a 4 in milling vise:
#   soft-jaws-step-4in.json, v-jaws-4in.json and plastic-face-jaws-4in.json   (run: python3 -I jaws4in.py OUTDIR)
# Then: solidcraft-cli run OUTDIR/<name>.json --save <name>.sc --out <name>.step
# The plastic face alone, laid flat, from the model's folder (writes plastic-face-jaws-4in-face.step there):
#   solidcraft-cli run OUTDIR/plastic-face-jaws-4in-face.json --in plastic-face-jaws-4in.sc
# Final frame, as CamCraft's built-in vise: origin on the fixed jaw's clamping face (the face that touches the part;
# on the step jaws the upper face above the seat), centred along the jaws, X along the jaws, the fixed jaw on the +Y
# side, the movable jaw opening toward -Y, Z up. Z = 0 where the part sits: the seat on the step jaws (as CamCraft's
# vise floor, or its ledge with a grip step), the bottom of the jaws on the V jaws.
# `opening` is the gap between the lower faces (step jaws) or between the clamping faces (V jaws).
# The pair is built with the fixed jaw on -Y, Z = 0 at the jaw bottom, and turned 180 deg about Z as the last step
# (so the vertical V is built at -vv_x and lands at +vv_x); the step jaws are moved down by jaw_h - step_h there.
# Sizes: see fixtures/models/README.md (where each default comes from).
import json, os, sys

C = lambda c, **p: dict(command=c, params=p)


def common(S):
    P = lambda n, e, c: S.append(C("parameters.add", name=n, expression=e, comment=c))
    P("jaw_w", "4 in", "jaw width along the vise (X)")
    P("jaw_h", "1.75 in", "jaw height (Z)")
    P("jaw_t", "1.5 in", "jaw blank thickness (Y)")
    P("hole_s", "2.5 in", "screw hole spacing, centre to centre")
    P("hole_z", "0.69 in", "screw hole centre height above the jaw bottom")
    P("hole_d", "13/32 in", "screw clearance hole (3/8 SHCS, normal fit)")
    P("cb_d", "5/8 in", "counterbore diameter (3/8 SHCS)")
    P("head_h", "0.375 in", "screw head height, max (3/8 SHCS)")
    P("head_below", "1/16 in", "how far the screw head sits below the clamping face")
    P("cb_depth", "head_h + head_below", "counterbore depth from the clamping face")
    return P


def holes(S, body, face_y, back_y, into):
    """Through holes and counterbores from the clamping face at face_y; into = +1 or -1 (direction into the jaw)."""
    out = "+" if into < 0 else "-"  # toward the air in front of the face
    for i, sx in enumerate(("-hole_s / 2", "hole_s / 2")):
        # through hole: from 2 mm in front of the face to past the back
        S.append(C("solid.cylinder", diameter="hole_d", height="jaw_t + 4 mm",
                   base=[sx, f"{face_y} {out} 2 mm", "hole_z"], axis=[0, into, 0],
                   operation="cut", targets=[body], name=f"{body} screw hole {i+1}"))
        S.append(C("solid.cylinder", diameter="cb_d", height="cb_depth + 1 mm",
                   base=[sx, f"{face_y} {out} 1 mm", "hole_z"], axis=[0, into, 0],
                   operation="cut", targets=[body], name=f"{body} counterbore {i+1}"))


def step_jaws():
    """Step at the TOP of each jaw. The lower face (full thickness) carries the counterbores. Over the top step_h the
    face is cut back by step_d: the part sits on the seat, step_h below the jaw top, and the upper faces clamp it.
    Built frame (before the turn): the fixed jaw's upper face at Y = 0, its lower face at Y = step_d."""
    S = []
    P = common(S)
    P("step_h", "0.25 in", "step: height of the upper (clamping) face = how far the seat sits below the jaw top")
    P("step_d", "0.25 in", "step: how far the upper face is cut back from the lower face; the seat left is step_d - relief_r")
    P("relief_r", "1/16 in", "radius of the relief groove in the inside corner of the step")
    P("opening", "0 in", "gap between the two lower faces; 0 = closed (they touch). Gap at the step = 2 * step_d + opening")
    for body, into, low, up in (("Fixed jaw", -1, "step_d", "0 in"),
                                ("Movable jaw", 1, "step_d + opening", "2 * step_d + opening")):
        # blank: full thickness behind the lower face
        y0 = f"{low} - jaw_t" if into < 0 else low
        S.append(C("solid.box", length="jaw_w", width="jaw_t", height="jaw_h", corner=["-jaw_w / 2", y0, "0 in"],
                   body_name=body, name=f"{body} blank"))
        # cut the face back by step_d over the top step_h, leaving the seat
        cy = up if into < 0 else f"{low} - 1 mm"
        S.append(C("solid.box", length="jaw_w + 2 mm", width="step_d + 1 mm", height="step_h + 1 mm",
                   corner=["-jaw_w / 2 - 1 mm", cy, "jaw_h - step_h"], operation="cut", targets=[body], name=f"{body} step"))
        # relief groove along the inside corner of the step (where the upper face meets the seat)
        S.append(C("solid.cylinder", radius="relief_r", height="jaw_w + 2 mm", base=["-jaw_w / 2 - 1 mm", up, "jaw_h - step_h"],
                   axis="X", operation="cut", targets=[body], name=f"{body} corner relief"))
        holes(S, body, low, None, into)
    return S


def v_jaws():
    S = []
    P = common(S)
    P("v_angle", "90 deg", "included angle of both V-grooves")
    P("vh_d", "0.25 in", "horizontal V depth: clamping face to the (sharp) bottom of the V")
    P("vv_d", "0.5 in", "vertical V depth: clamping face to the (sharp) bottom of the V")
    P("v_relief_r", "1/16 in", "radius of the relief groove at the bottom of each V")
    P("vh_z", "(hole_z + cb_d / 2 + jaw_h) / 2", "height of the horizontal V's bottom line: midway between the counterbore top and the jaw top")
    P("vv_x", "0 in", "X position of the vertical V's bottom line")
    P("opening", "0 in", "gap between the two clamping faces; 0 = closed")
    P("big", "2 in", "size of the helper boxes that cut the V (any size well over the V depths)")
    # fixed jaw: plain
    S.append(C("solid.box", length="jaw_w", width="jaw_t", height="jaw_h", corner=["-jaw_w / 2", "-jaw_t", "0 in"],
               body_name="Fixed jaw", name="Fixed jaw blank"))
    holes(S, "Fixed jaw", "0 in", None, -1)
    # movable jaw: V-grooves
    J = "V jaw"
    S.append(C("solid.box", length="jaw_w", width="jaw_t", height="jaw_h", corner=["-jaw_w / 2", "opening", "0 in"],
               body_name=J, name="V jaw blank"))
    holes(S, J, "opening", None, 1)
    ay = "opening + vv_d"  # Y of the bottom (apex) of the vertical V
    # vertical V (along Z): a wedge = two half-spaces through the apex line, turned by +-v_angle/2 about Z
    for k, (corner_x, ang) in enumerate((("-vv_x - big", "v_angle / 2"), ("-vv_x", "-v_angle / 2"))):
        S.append(C("solid.box", length="big", width="2 * big", height="jaw_h + 4 mm",
                   corner=[corner_x, f"{ay} - big", "-2 mm"], body_name=f"vv{k}", name=f"Vertical V half {k+1}"))
        S.append(C("solid.move", bodies=[f"vv{k}"], axis=[0, 0, 1], angle=ang, origin=["-vv_x", ay, "0 in"],
                   name=f"Vertical V half {k+1} turn"))
    S.append(C("solid.combine", target="vv0", tools=["vv1"], operation="intersect", name="Vertical V wedge"))
    S.append(C("solid.combine", target=J, tools=["vv0"], operation="cut", name="Vertical V"))
    # horizontal V (along X): the same, turned about X
    ay = "opening + vh_d"
    for k, (corner_z, ang) in enumerate((("vh_z - big", "-v_angle / 2"), ("vh_z", "v_angle / 2"))):
        S.append(C("solid.box", length="jaw_w + 4 mm", width="2 * big", height="big",
                   corner=["-jaw_w / 2 - 2 mm", f"{ay} - big", corner_z], body_name=f"vh{k}", name=f"Horizontal V half {k+1}"))
        S.append(C("solid.move", bodies=[f"vh{k}"], axis=[1, 0, 0], angle=ang, origin=["0 in", ay, "vh_z"],
                   name=f"Horizontal V half {k+1} turn"))
    S.append(C("solid.combine", target="vh0", tools=["vh1"], operation="intersect", name="Horizontal V wedge"))
    S.append(C("solid.combine", target=J, tools=["vh0"], operation="cut", name="Horizontal V"))
    # reliefs at the bottom of each V
    S.append(C("solid.cylinder", radius="v_relief_r", height="jaw_h + 2 mm", base=["-vv_x", "opening + vv_d", "-1 mm"], axis="Z",
               operation="cut", targets=[J], name="Vertical V relief"))
    S.append(C("solid.cylinder", radius="v_relief_r", height="jaw_w + 2 mm", base=["-jaw_w / 2 - 1 mm", "opening + vh_d", "vh_z"], axis="X",
               operation="cut", targets=[J], name="Horizontal V relief"))
    return S


def plastic_face_jaws():
    """Two metal jaws, each with a thin plastic face in a shallow pocket. The pocket is open at the top and has a ledge
    at the bottom and at each end, so a push down or sideways goes into metal edges, not into the face screws. The
    plastic stands proud of the metal by `proud`, so the metal never touches the part. Two #6 socket flat head cap
    screws from the front hold each face; it comes off with the jaw still on the vise. The face covers the jaw's own
    mounting counterbores on purpose. Both faces are the same flat part.
    Built frame (before the turn): the fixed face's front at Y = 0, Z = 0 at the jaw bottom."""
    S = []
    P = common(S)
    P("face_t", "3/16 in", "plastic face thickness")
    P("proud", "1/16 in", "how far the plastic stands proud of the metal jaw face")
    P("pocket_d", "face_t - proud", "pocket depth in the metal jaw face")
    P("ledge_h", "1/4 in", "height of the metal ledge under the face (the face sits on it)")
    P("ledge_w", "1/4 in", "width of the metal ledge at each end of the face")
    P("pocket_r", "1/8 in", "radius of the pocket's two lower inside corners (the end mill's radius, or more)")
    P("fit_gap", "0.010 in", "gap between the face and the pocket at each end: fit and the plastic's heat growth")
    P("face_w", "jaw_w - 2 * ledge_w - 2 * fit_gap", "plastic face width (X)")
    P("face_h", "jaw_h - ledge_h", "plastic face height (Z): from the ledge to the jaw top")
    P("fs_s", "1.25 in", "face screw spacing, centre to centre")
    P("fs_z", "ledge_h + face_h / 2", "face screw height above the jaw bottom")
    P("fs_d", "0.138 in", "face screw: #6 socket flat head cap screw, body diameter")
    P("fs_head_d", "0.307 in", "face screw head diameter, theoretical sharp, max")
    P("fs_angle", "82 deg", "countersink included angle (the head is 80 +- 2 deg)")
    P("fs_below", "1/32 in", "how far the face screw head sits below the plastic face")
    P("cs_d", "fs_head_d + 2 * fs_below * tan(fs_angle / 2)", "countersink diameter at the plastic face")
    P("fs_clear", "0.170 in", "clearance hole in the plastic (#18 drill, normal fit for #6)")
    P("fs_tap", "0.113 in", "tap drill for 6-32 in the metal (#33)")
    P("tap_depth", "1/2 in", "tap drill depth in the metal, from the pocket floor")
    P("opening", "0 in", "gap between the two plastic faces; 0 = closed (they touch)")
    a = "(jaw_w / 2 - ledge_w)"  # X of the pocket's end walls
    for metal, face, into, front in (("Fixed jaw", "Fixed jaw face", -1, "0 in"),
                                     ("Movable jaw", "Movable jaw face", 1, "opening")):
        out = "+" if into < 0 else "-"     # toward the air in front of a face
        inn = "-" if into < 0 else "+"     # into the jaw
        mfront = f"{front} {inn} proud"    # the metal jaw face
        floor = f"{front} {inn} face_t"    # the pocket floor = the back of the plastic
        y_metal = f"{mfront} - jaw_t" if into < 0 else mfront
        S.append(C("solid.box", length="jaw_w", width="jaw_t", height="jaw_h", corner=["-jaw_w / 2", y_metal, "0 in"],
                   body_name=metal, name=f"{metal} blank"))
        # pocket, open at the top, with the two lower inside corners rounded to pocket_r
        py = floor if into < 0 else f"{mfront} - 1 mm"
        S.append(C("solid.box", length=f"2 * {a}", width="pocket_d + 1 mm", height="face_h - pocket_r + 1 mm",
                   corner=[f"-{a}", py, "ledge_h + pocket_r"], operation="cut", targets=[metal], name=f"{metal} pocket"))
        S.append(C("solid.box", length=f"2 * {a} - 2 * pocket_r", width="pocket_d + 1 mm", height="face_h + 1 mm",
                   corner=[f"-{a} + pocket_r", py, "ledge_h"], operation="cut", targets=[metal], name=f"{metal} pocket bottom"))
        for i, sx in enumerate((f"-{a} + pocket_r", f"{a} - pocket_r")):
            S.append(C("solid.cylinder", radius="pocket_r", height="pocket_d + 1 mm", base=[sx, py, "ledge_h + pocket_r"],
                       axis=[0, 1, 0], operation="cut", targets=[metal], name=f"{metal} pocket corner {i+1}"))
        # the jaw's own mounting screws: counterbored from the pocket floor (the plastic covers them)
        holes(S, metal, floor, None, into)
        # tapped holes (tap drill) for the face screws
        for i, sx in enumerate(("-fs_s / 2", "fs_s / 2")):
            S.append(C("solid.cylinder", diameter="fs_tap", height="tap_depth + 1 mm", base=[sx, f"{floor} {out} 1 mm", "fs_z"],
                       axis=[0, into, 0], operation="cut", targets=[metal], name=f"{metal} face screw tap hole {i+1}"))
        # the plastic face: a flat plate, its two lower corners rounded to clear the pocket corners
        fy = floor if into < 0 else front
        S.append(C("solid.box", length="face_w", width="face_t", height="face_h", corner=["-face_w / 2", fy, "ledge_h"],
                   body_name=face, name=f"{face} plate"))
        for i, (cx, bx) in enumerate((("-(face_w / 2 - pocket_r)", "-face_w / 2 - 1 mm"), ("face_w / 2 - pocket_r", "face_w / 2 - pocket_r"))):
            S.append(C("solid.box", length="pocket_r + 1 mm", width="face_t + 2 mm", height="pocket_r + 1 mm",
                       corner=[bx, f"{fy} - 1 mm", "ledge_h - 1 mm"], operation="cut", targets=[face], name=f"{face} corner {i+1} cut"))
            S.append(C("solid.cylinder", radius="pocket_r", height="face_t", base=[cx, fy, "ledge_h + pocket_r"],
                       axis=[0, 1, 0], operation="join", targets=[face], name=f"{face} corner {i+1} round"))
        for i, sx in enumerate(("-fs_s / 2", "fs_s / 2")):
            S.append(C("solid.cylinder", diameter="fs_clear", height="face_t + 2 mm", base=[sx, f"{front} {out} 1 mm", "fs_z"],
                       axis=[0, into, 0], operation="cut", targets=[face], name=f"{face} screw hole {i+1}"))
            # countersink: a cone from 0.5 mm in front of the face, so that it is cs_d wide at the face
            S.append(C("solid.cone", diameter="cs_d + 2 * 0.5 mm * tan(fs_angle / 2)",
                       height="(cs_d / 2) / tan(fs_angle / 2) + 0.5 mm", top_radius="0 mm",
                       base=[sx, f"{front} {out} 0.5 mm", "fs_z"], axis=[0, into, 0],
                       operation="cut", targets=[face], name=f"{face} countersink {i+1}"))
    return S


def face_flat(path):
    """Run on the saved plastic-face design: lays the fixed jaw's face flat (back on Z = 0, countersinks up, centred on
    X and Y, rounded corners toward -Y) and writes it alone to `path`. Both faces are this same part."""
    return {"commands": [
        C("solid.move", bodies=["Fixed jaw face"], axis=[1, 0, 0], angle="-90 deg", origin=[0, 0, 0], name="Lay the face flat"),
        C("solid.move", bodies=["Fixed jaw face"], translate=[0, "-(ledge_h + face_h / 2)", "face_t"], name="Centre it, back on Z = 0"),
        C("file.export", bodies=["Fixed jaw face"], path=path)]}


def face_exploded(pull="1.25 in", screw_l="1/2 in"):
    """For the picture only, run on the saved plastic-face design: leaves the fixed jaw alone, pulls its face off by
    `pull` (toward -Y) and draws its two face screws (#6 flat head, `screw_l` long overall, 80 deg head) in front of it,
    on their axes."""
    S = [C("solid.remove", bodies=["Movable jaw", "Movable jaw face"]),
         C("solid.move", bodies=["Fixed jaw face"], translate=[0, f"-({pull})", 0], name="Pull the face off")]
    draw_screws(S, f"-({pull}) - {screw_l} - 0.1 in", 1, screw_l, "Face screw")
    return {"commands": S}


def face_screws_in(screw_l="1/2 in"):
    """For the picture only: draws the four face screws in place, each head fs_below under its plastic face."""
    S = []
    draw_screws(S, "fs_below", 1, screw_l, "Fixed face screw")
    draw_screws(S, "-opening - fs_below", -1, screw_l, "Movable face screw")
    return {"commands": S}


def draw_screws(S, yh, into, screw_l, name):
    """Two #6 flat head screws (80 deg head, screw_l overall) on the face screw axes; head top at Y = yh, pointing along
    into * Y."""
    hh = "(fs_head_d - fs_d) / 2 / tan(40 deg)"
    s = "+" if into > 0 else "-"
    for i, sx in enumerate(("-fs_s / 2", "fs_s / 2")):
        S.append(C("solid.cone", diameter="fs_head_d", top_diameter="fs_d", height=hh, base=[sx, yh, "fs_z"], axis=[0, into, 0],
                   operation="new", body_name=f"{name} {i+1}", name=f"{name} {i+1} head"))
        S.append(C("solid.cylinder", diameter="fs_d", height=f"{screw_l} - {hh}", base=[sx, f"{yh} {s} {hh}", "fs_z"],
                   axis=[0, into, 0], operation="join", targets=[f"{name} {i+1}"], name=f"{name} {i+1} body"))
        S.append(C("appearance.assign", bodies=[f"{name} {i+1}"], color="#3a3f47"))


def finish(S, bodies, lift="0 in", colors=("#9aa4ae", "#c9a86a")):
    """Turn the pair to the CamCraft vise frame and move it by `lift` in Z (the step jaws: seat to Z = 0)."""
    S.append(C("solid.move", bodies=bodies, axis=[0, 0, 1], angle="180 deg", origin=[0, 0, 0], translate=[0, 0, lift],
               name="Turn to the CamCraft vise frame (fixed jaw on +Y)"))
    for b, c in zip(bodies, colors):
        S.append(C("appearance.assign", bodies=[b], color=c))
    return {"commands": S}


if __name__ == "__main__":
    out = sys.argv[1]
    json.dump(finish(step_jaws(), ["Fixed jaw", "Movable jaw"], "-(jaw_h - step_h)"), open(os.path.join(out, "soft-jaws-step-4in.json"), "w"), indent=0)
    json.dump(finish(v_jaws(), ["Fixed jaw", "V jaw"]), open(os.path.join(out, "v-jaws-4in.json"), "w"), indent=0)
    json.dump(finish(plastic_face_jaws(), ["Fixed jaw", "Movable jaw", "Fixed jaw face", "Movable jaw face"],
                     colors=("#9aa4ae", "#c9a86a", "#f3efe2", "#f3efe2")),
              open(os.path.join(out, "plastic-face-jaws-4in.json"), "w"), indent=0)
    json.dump(face_flat("plastic-face-jaws-4in-face.step"), open(os.path.join(out, "plastic-face-jaws-4in-face.json"), "w"), indent=0)
    json.dump(face_exploded(), open(os.path.join(out, "plastic-face-jaws-4in-exploded.json"), "w"), indent=0)
    json.dump(face_screws_in(), open(os.path.join(out, "plastic-face-jaws-4in-screws.json"), "w"), indent=0)
