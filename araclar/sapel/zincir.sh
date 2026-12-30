# ground, pieces, places of the chapel path, one after the other; stops at the first failure
set -eo pipefail; S=$KARASU_CALISMA; P="uv run --offline --no-project --with numpy --with scipy --with numba --with pillow python -X utf8"
$P $S/sapel/yap.py $S/sapel/ham $S/sapel/v $S/canli/public/sapel 2>&1 | grep -E "AYAK|ALTI|bitti|rror|line" | cut -c1-160
(cd $S/oyun/node2 && node parca_ince.mjs $S/sapel/v $S/canli/public/sapel | tail -2); bash $S/sapel/yerles.sh | grep -E "SERPME|EGR|genc|MUM|rror" | cut -c1-60
