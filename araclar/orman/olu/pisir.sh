#!/usr/bin/env bash
# pisir.sh <iri|kambur|kadin>: bake, pack and thin one shrouded body
B=$(cd "$(dirname "$0")" && pwd); S=${KARASU_CALISMA:?}; k=$1; cd $S/orman/olu5; mkdir -p pis_$k paket_$k
BLENDER_USER_EXTENSIONS=$S/higgs/bos timeout 900 "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -t 6 -b --factory-startup -P $B/../ortak/esya_pisir.py -- $S/orman/olu5/$k.blend $S/orman/olu5/pis_$k $S/orman/olu5/$k.json > pisir_$k.log 2>&1; echo "pişirme $?"; tail -2 pisir_$k.log | cut -c1-200
uv run --offline --no-project --with pillow --with numpy python -I -X utf8 $B/../ortak/esya_doku.py $S/orman/olu5/pis_$k $S/orman/olu5/paket_$k 2>&1 | tail -2 | cut -c1-200
(cp $B/../ortak/ince.mjs $S/oyun/node2/ && cd $S/oyun/node2 && node ince.mjs $S/orman/olu5/pis_$k $S/orman/olu5/paket_$k $S/orman/olu5/${k}_tarif.json olu_$k 2>&1 | tail -2 | cut -c1-300)
rm -f paket_$k/temiz_renk.jpg  # leke.py must take its clean copy anew
ls -la paket_$k | awk '{print $5,$9}'; date +%H:%M:%S
