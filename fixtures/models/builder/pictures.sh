#!/bin/sh
# Renders the two pictures from the saved designs (run from the repo root). Needs solidcraft-cli and Python with Pillow.
set -e
T=${TMPDIR:-/tmp}/jaws4in-pictures
mkdir -p "$T"
S=fixtures/models/soft-jaws-step-4in/soft-jaws-step-4in.sc
V=fixtures/models/v-jaws-4in/v-jaws-4in.sc
O="--width 1200 --height 900 --no-grid --no-axes"
# x = -31.75 mm is the plane through the left screw hole
solidcraft-cli snapshot --in $S --param "opening=1.5 in" --out "$T/a1.png" --view iso $O >/dev/null
solidcraft-cli snapshot --in $S --param "opening=1.5 in" --out "$T/a2.png" --view right --section x=-31.75 $O >/dev/null
solidcraft-cli snapshot --in $S --out "$T/a3.png" --view iso $O >/dev/null
# camera from the fixed-jaw (+Y) side, so the V faces the viewer
solidcraft-cli snapshot --in $V --param "opening=2 in" --out "$T/b1.png" \
  --camera '{"target":[0,0,20],"yaw":2.4,"pitch":0.6,"distance":330}' $O >/dev/null
solidcraft-cli snapshot --in $V --param "opening=2 in" --out "$T/b2.png" --view right --section x=-31.75 $O >/dev/null
solidcraft-cli snapshot --in $V --param "opening=2 in" --out "$T/b3.png" --view top $O >/dev/null
python3 -I fixtures/models/builder/compose.py fixtures/models/soft-jaws-step-4in/soft-jaws-step-4in.png \
  "soft-jaws-step-4in: seat 0.25 in below the top, step 0.25 in deep (3/16 in seat), R 1/16 in corner relief, 3/8 in cap screw counterbores" \
  "$T/a1.png" "lower faces 1.5 in apart (2 in at the step)" "$T/a2.png" "cut through a screw hole, seen from +X (fixed jaw right)" \
  "$T/a3.png" "closed, as in the file (the lower faces touch)"
python3 -I fixtures/models/builder/compose.py fixtures/models/v-jaws-4in/v-jaws-4in.png \
  "v-jaws-4in: plain fixed jaw; V jaw with a horizontal and a vertical 90 deg V, R 1/16 in relief at each V bottom" \
  "$T/b1.png" "opened 2 in, seen from the fixed-jaw side" "$T/b2.png" "cut through a screw hole, seen from +X (fixed jaw right)" \
  "$T/b3.png" "from above: the vertical V"
