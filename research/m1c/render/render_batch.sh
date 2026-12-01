#!/usr/bin/env bash
# Full rendered clips (D-71.1) at the benchmarked setting: 50 % resolution (960 x 540), Cycles CPU 8 samples, both views,
# all 100 frames (10 fps), reference landmarks and masks. Usage: research/m1c/render/render_batch.sh E1:1001 E2:2006 ...
set -euo pipefail
B="/Users/m80007279/Desktop/Sari Project/tools/Blender-4.5.17.app/Contents/MacOS/Blender"
for item in "$@"; do
  obj="${item%%:*}"; seed="${item##*:}"; O="out/m1c/render/clips/${obj}_${seed}"
  PYTHONPATH=src .venv/bin/python research/m1c/render/export_spec.py "$obj" "$seed" "$O"
  "$B" -b --factory-startup --python-exit-code 1 -P research/m1c/render/blender_build.py -- --spec "$O/sim/scene_spec.json" \
     --out "$O" --engine CYCLES --samples 8 --scale 50 --frames all --views ceiling,eye --masks --reference > "$O/provenance_blender.log" 2>&1
  grep RQ1_RENDER_DONE "$O/provenance_blender.log"
  # X4 gate correction C: seal the reference artifacts (scene spec, provenance, landmarks, masks) at generation time
  PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_reference_seal.py at_render "$O"
done
