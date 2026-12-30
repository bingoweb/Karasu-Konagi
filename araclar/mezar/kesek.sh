S=$KARASU_CALISMA
blender -b --factory-startup $S/mezar/parca2.blend -P $KARASU_DEPO/araclar/mezar/kesek.py -- $S/mezar $KARASU_KAYNAK/materials/brown_mud_dry/brown_mud_dry_disp_2k.png 2>&1 | grep -E "KESEK|rror"
"$BL" -b --factory-startup -P $S/oyun/esya_pisir.py -- $S/mezar/kesek.blend $S/mezar/pis $S/mezar/kesek.json 2>&1 | grep -E "ESYA kesek|ince|rror"
uv run --offline --no-project --with pillow --with numpy python -I -X utf8 $S/oyun/esya_doku.py $S/mezar/pis $S/mezar/paket kesek_0 kesek_2 kesek_4 2>&1 | tail -3
(cd $S/oyun/node2 && node ince.mjs $S/mezar/pis $S/mezar/paket $S/mezar/tarif.json kesek_0 kesek_2 kesek_4 | tail -3); date +%H:%M:%S
