# the graves closed behind his back: mounds, lying boards, the fallen cord; after yerles.sh, for that writes the places anew
set -eo pipefail; S=$KARASU_CALISMA; A=$KARASU_DEPO/araclar/mezar; U="uv run --offline --no-project --with numpy --with pillow --with scipy python -X utf8"; M=$S/canli/public/mezar; mkdir -p $S/mezar/yatik
$U -I $A/tahta_kur.py $S/mezar/tahta_olc.npz $S/mezar/ham/toprak.npz $S/mezar/v3 $S/mezar/tahta_tek.npz | tail -1
$U -I $A/kapak.py $S/mezar/ham $S/mezar/tahta_tek.npz $M $S/mezar/v4 $S/mezar/v5 | tail -4 | cut -c1-200
(cd $S/oyun/node2 && node parca_ince.mjs $S/mezar/v4 $M && node parca_ince.mjs $S/mezar/v5 $S/mezar/yatik); cp $S/mezar/yatik/tahta.json $M/yatik.json; cp $S/mezar/yatik/tahta.bin $M/yatik.bin
$U $A/ip.py $S/mezar/ham $S/canli/public/yol $M kapali | tail -2 | cut -c1-200
$U -I -c "import json,sys; f=sys.argv[1]+'/yerler.json'; y=json.load(open(f)); y.update(json.load(open(sys.argv[1]+'/ipk_yer.json'))); json.dump(y,open(f,'w'))" $M; rm $M/ipk_yer.json
$U $A/kapak_yakin.py $S/mezar/ham $S/mezar/yaprak_kutu.json $M
