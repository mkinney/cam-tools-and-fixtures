#!/bin/sh
# Renders the pictures from the saved designs (run from the repo root). Needs solidcraft-cli and Python with Pillow.
# With no argument, all three; or name some: step v face
set -e
T=${TMPDIR:-/tmp}/jaws4in-pictures
mkdir -p "$T"
S=fixtures/models/soft-jaws-step-4in/soft-jaws-step-4in.sc
V=fixtures/models/v-jaws-4in/v-jaws-4in.sc
F=fixtures/models/plastic-face-jaws-4in/plastic-face-jaws-4in.sc
O="--width 1200 --height 900 --no-grid --no-axes"
WHICH=${*:-step v face}
for w in $WHICH; do case $w in
step)
# x = -31.75 mm is the plane through the left screw hole
solidcraft-cli snapshot --in $S --param "opening=1.5 in" --out "$T/a1.png" --view iso $O >/dev/null
solidcraft-cli snapshot --in $S --param "opening=1.5 in" --out "$T/a2.png" --view right --section x=-31.75 $O >/dev/null
solidcraft-cli snapshot --in $S --out "$T/a3.png" --view iso $O >/dev/null
python3 -I fixtures/models/builder/compose.py fixtures/models/soft-jaws-step-4in/soft-jaws-step-4in.png \
  "soft-jaws-step-4in: seat 0.25 in below the top, step 0.25 in deep (3/16 in seat), R 1/16 in corner relief, 3/8 in cap screw counterbores" \
  "$T/a1.png" "lower faces 1.5 in apart (2 in at the step)" "$T/a2.png" "cut through a screw hole, seen from +X (fixed jaw right)" \
  "$T/a3.png" "closed, as in the file (the lower faces touch)"
;;
v)
# camera from the fixed-jaw (+Y) side, so the V faces the viewer
solidcraft-cli snapshot --in $V --param "opening=2 in" --out "$T/b1.png" \
  --camera '{"target":[0,0,20],"yaw":2.4,"pitch":0.6,"distance":330}' $O >/dev/null
solidcraft-cli snapshot --in $V --param "opening=2 in" --out "$T/b2.png" --view right --section x=-31.75 $O >/dev/null
solidcraft-cli snapshot --in $V --param "opening=2 in" --out "$T/b3.png" --view top $O >/dev/null
python3 -I fixtures/models/builder/compose.py fixtures/models/v-jaws-4in/v-jaws-4in.png \
  "v-jaws-4in: plain fixed jaw; V jaw with a horizontal and a vertical 90 deg V, R 1/16 in relief at each V bottom" \
  "$T/b1.png" "opened 2 in, seen from the fixed-jaw side" "$T/b2.png" "cut through a screw hole, seen from +X (fixed jaw right)" \
  "$T/b3.png" "from above: the vertical V"
;;
face)
# the cut and the exploded view run scripts from the builder on the saved design (they draw the screws)
python3 -I fixtures/models/builder/jaws4in.py "$T"
solidcraft-cli snapshot --in $F --param "opening=1.5 in" --out "$T/c1.png" --view iso $O >/dev/null
# x = -15.875 mm is the plane through the left face screws
solidcraft-cli snapshot "$T/plastic-face-jaws-4in-screws.json" --in $F --param "opening=1.5 in" --out "$T/c2.png" \
  --view right --section x=-15.875 $O >/dev/null
solidcraft-cli snapshot "$T/plastic-face-jaws-4in-exploded.json" --in $F --out "$T/c3.png" --view iso $O >/dev/null
python3 -I fixtures/models/builder/compose.py fixtures/models/plastic-face-jaws-4in/plastic-face-jaws-4in.png \
  "plastic-face-jaws-4in: 3/16 in plastic faces in 1/8 in pockets, 1/16 in proud; two #6 flat head screws each" \
  "$T/c1.png" "plastic faces 1.5 in apart" "$T/c2.png" "cut through a face screw, seen from +X (fixed jaw right)" \
  "$T/c3.png" "fixed jaw, face pulled off, its two screws"
;;
*) echo "unknown: $w (step, v or face)" >&2; exit 2;;
esac; done
