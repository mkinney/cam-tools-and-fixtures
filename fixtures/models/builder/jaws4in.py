# Builds the SolidCraft command scripts for two parametric soft-jaw pairs for a 4 in milling vise:
#   soft-jaws-step-4in.json  and  v-jaws-4in.json   (run: python3 -I jaws4in.py OUTDIR)
# Then: solidcraft-cli run OUTDIR/<name>.json --save <name>.sc --out <name>.step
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


def finish(S, bodies, lift="0 in"):
    """Turn the pair to the CamCraft vise frame and move it by `lift` in Z (the step jaws: seat to Z = 0)."""
    S.append(C("solid.move", bodies=bodies, axis=[0, 0, 1], angle="180 deg", origin=[0, 0, 0], translate=[0, 0, lift],
               name="Turn to the CamCraft vise frame (fixed jaw on +Y)"))
    for b, c in zip(bodies, ("#9aa4ae", "#c9a86a")):
        S.append(C("appearance.assign", bodies=[b], color=c))
    return {"commands": S}


if __name__ == "__main__":
    out = sys.argv[1]
    json.dump(finish(step_jaws(), ["Fixed jaw", "Movable jaw"], "-(jaw_h - step_h)"), open(os.path.join(out, "soft-jaws-step-4in.json"), "w"), indent=0)
    json.dump(finish(v_jaws(), ["Fixed jaw", "V jaw"]), open(os.path.join(out, "v-jaws-4in.json"), "w"), indent=0)
