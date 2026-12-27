#!/usr/bin/env bash
set -euo pipefail
RECIPE=".buildozer/android/platform/python-for-android/pythonforandroid/recipes/pygame/__init__.py"
if [[ ! -f "$RECIPE" ]]; then
  echo "Pygame recipe not found at $RECIPE" >&2
  echo "Run Buildozer once to let it download python-for-android, then retry." >&2
  exit 1
fi
python - "$RECIPE" <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text()
old = 'setup_template = open(join("buildconfig", "Setup.Android.SDL2.in")).read()'
new = old + '\n            setup_template = setup_template.replace("surface src_c/surface.c", "surface src_c/simd_blitters_sse2.c src_c/simd_blitters_avx2.c src_c/surface.c")'
if 'simd_blitters_sse2.c src_c/simd_blitters_avx2.c' in s:
    print('Pygame Android SIMD patch already applied.')
elif old in s:
    p.write_text(s.replace(old, new, 1))
    print('Applied Pygame Android SIMD patch.')
else:
    raise SystemExit('Expected Pygame recipe template line not found; upstream recipe may have changed.')
PY
