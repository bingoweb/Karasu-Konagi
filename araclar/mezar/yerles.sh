# the places chain of the graveyard: cord, own things, everything's places, the leaves; stops at the first failure
set -eo pipefail; S=$KARASU_CALISMA; D=$KARASU_DEPO/araclar/mezar; U="uv run --offline --no-project --with numpy --with pillow --with scipy python -X utf8"; M=$S/canli/public/mezar
$U $D/ip.py $S/mezar/ham $S/canli/public/yol $S/mezar/paket | grep -i "ip \|suyun" | cut -c1-200
$U $D/kendi.py $D/parca.json $S/mezar/paket $M $S/canli/public/yol > /dev/null; $U $D/yer.py $S/mezar/ham $S/envanter_orman.json $S/canli/public/yol $M > /dev/null
KARASU_CALISMA=$S $U $D/serpme.py | tail -4
KARASU_CALISMA=$S $U $D/tuz.py | tail -1
KARASU_CALISMA=$S $U $D/yamac.py | grep -E "KENAR|YAMAC"
$U $D/ip_bag.py $M
