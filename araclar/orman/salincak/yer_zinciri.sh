#!/usr/bin/env bash
# yer_zinciri.sh: every place round the swing anew: swing and tree, bracken on the bare rise and its rim, the places of the follower and of the dead beside the trunks (src/orman/{izleyen,dikilenler}.ts; made by dikilen.py), the ground he looks back over at the end, her hair. Starts from the places as they were before the swing (once/), so a later change of the road's places must be copied there first, without these.
B=$(cd "$(dirname "$0")" && pwd); S=${KARASU_CALISMA:?}; R=${KARASU_DEPO:?}; Y=$S/canli/public/yol; O=$S/orman/salincak/once
[ -d $O ] || { mkdir -p $O; cp $Y/yerler.json $Y/esya.json $O/; cp $Y/agac.json $S/orman/agac_1046.json; }
py() { uv run --offline --no-project --with numpy --with scipy --with pillow python -I -X utf8 "$@"; }
py $B/../salincak/koy.py | tail -1 && py $B/../salincak/ince_egrelti.py && py $B/../uzak_ot3.py && py $B/../tepe_cali.py && py $B/../izleyen_yer.py "$R" | tail -1 && py $B/../salincak/agac_al.py && py $B/../salincak/yakin_ince.py && py $B/../geri_bak.py "$R" && (cd $S/orman && uv run --offline --no-project --with numpy --with scipy --with pillow python -X utf8 $B/../olu/sac_kadin.py | tail -1)
