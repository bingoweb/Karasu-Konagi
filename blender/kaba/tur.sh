#!/bin/bash
# tur.sh [kur] KAM_x=name ... [--olcek=50 --ornek=8 --gizle=COLL]
# kur builds the steps of ADIM (default "arka duvar") onto hafif.blend into arka.blend; then the frames, then the film look.
# YER=tam|on is the folder under var/kaba. All output goes to var/kaba/tur.log, whose last line is EXIT:<code>.
# A lost graphics card ends Blender; what is still missing is drawn by a new one, three times at most.
cd "$(dirname "$0")/../.." || exit 1
mkdir -p var/kaba
exec > var/kaba/tur.log 2>&1
trap 'echo "EXIT:$?"' EXIT
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
D="var/kaba/${YER:-on}"; mkdir -p "$D"

if [ "$1" = kur ]; then
  shift
  if [ ! -f var/kaba/hafif.blend ]; then
    "$B" -b var/kaba/kaba.blend -P blender/kaba/cek.py -- hafif var/kaba/hafif.blend > var/kaba/hafif.log 2>&1
    grep -aE "KUR|rror" var/kaba/hafif.log
    [ -f var/kaba/hafif.blend ] || exit 1
  fi
  read -ra steps <<< "${ADIM:-arka duvar}"
  "$B" -b var/kaba/hafif.blend -P blender/kaba/cek.py -- "${steps[0]}" var/kaba/arka.blend "${steps[@]:1}" > var/kaba/arka.log 2>&1
  grep -aE "KUR|rror|line [0-9]" var/kaba/arka.log
  grep -aq "Traceback" var/kaba/arka.log && exit 1
fi

flags=(); all=()
for a in "$@"; do case $a in --*) flags+=("$a") ;; *) all+=("$a") ;; esac; done
left=("${all[@]}"); : > var/kaba/cek.log
for _ in 1 2 3; do
  [ ${#left[@]} -eq 0 ] && break
  "$B" -b var/kaba/arka.blend -P blender/kaba/cek.py -- cek "$(pwd -W)/$D" "${left[@]}" "${flags[@]}" >> var/kaba/cek.log 2>&1
  rest=(); for a in "${left[@]}"; do grep -aq "CEKILDI ${a#*=} " var/kaba/cek.log || rest+=("$a"); done; left=("${rest[@]}")
done
grep -a "CEKIL" var/kaba/cek.log
for a in "${all[@]}"; do
  n=${a#*=}
  [ -f "$D/$n.png" ] && PYTHONUTF8=1 uv run --no-project --with numpy --with pillow python blender/arac/film.py "$D/$n.png" "$D/${n}_film.png"
done
[ ${#left[@]} -eq 0 ] || { echo "EKSIK ${left[*]}"; exit 1; }
echo BITTI
