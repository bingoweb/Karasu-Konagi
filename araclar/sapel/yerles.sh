# the places chain of the chapel path; PAKET = where the baked things lie; stops at the first failure
set -eo pipefail; S=$KARASU_CALISMA; U="uv run --offline --no-project --with numpy --with pillow --with scipy python -X utf8"
$U $S/sapel/yer.py $S/sapel/ham $S/sapel/parca.json $S/sapel/parca2.json $S/envanter_orman.json ${PAKET:-$S/sapel/paket} $S/canli/public/yol $S/canli/public/sapel | grep -v "^PAKET" | cut -c1-600
$U $S/sapel/ip_ucu.py
$U $S/sapel/serpme.py | grep -v "^PAKET" | cut -c1-400
$U $S/sapel/egrelti.py | grep "EGRELTI\|genc"
$U $S/sapel/yaprak.py | tail -1
$U $S/sapel/mum_yap.py | grep MUM
$U $S/sapel/duman.py
$U $S/sapel/tas_yosun.py
$U $S/sapel/leke.py  # last: yer.py has laid the baked skins down anew

$U $S/sapel/bag.py | tail -1  # the lashings, drawn round the coffin itself
