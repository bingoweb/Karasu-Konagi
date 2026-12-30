#!/usr/bin/env bash
# zincir.sh: build the swing, bake it, pack its pictures, even out the rope's colour, thin it
B=$(cd "$(dirname "$0")" && pwd); S=${KARASU_CALISMA:?}; BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; cd $S/orman/salincak; mkdir -p pis paket; export BLENDER_USER_EXTENSIONS=$S/higgs/bos
timeout 400 "$BL" -t 6 -b --factory-startup -P $B/../salincak/kur.py -- $S/higgs/c/salincak_t.glb $S/orman/salincak/salincak.blend $S/ky/sal.png 2>&1 | grep -E "SAL|rror" | cut -c1-200
timeout 900 "$BL" -t 6 -b --factory-startup -P $B/../ortak/esya_pisir.py -- $S/orman/salincak/salincak.blend $S/orman/salincak/pis $B/../salincak/salincak.json > pisir.log 2>&1; echo "pisirme $?"; tail -2 pisir.log | cut -c1-200
uv run --offline --no-project --with pillow --with numpy python -I -X utf8 $B/../ortak/esya_doku.py $S/orman/salincak/pis $S/orman/salincak/paket 2>&1 | tail -2 | cut -c1-200
rm -f paket/e_salincak_renk_asil.jpg; uv run --offline --no-project --with pillow --with numpy --with scipy python -I -X utf8 $B/../salincak/ip_renk.py yaz | tail -1
(cp $B/../ortak/ince.mjs $S/oyun/node2/ && cd $S/oyun/node2 && node ince.mjs $S/orman/salincak/pis $S/orman/salincak/paket $B/../salincak/tarif.json salincak 2>&1 | tail -2 | cut -c1-300)
echo ZINCIR
