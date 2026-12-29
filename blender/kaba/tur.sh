#!/bin/bash
# tur.sh [kur] KAM_x=name ... [--olcek=50 --ornek=8]
# kur builds the steps of ADIM (default "arka duvar") onto hafif.blend into arka.blend; then the frames, then the film look.
# YER=tam|on is the folder under var/kaba. All output goes to var/kaba/tur.log, whose last line is EXIT:<code>.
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
[ ${#all[@]} -eq 0 ] && { echo BITTI; exit 0; }
"$B" -b var/kaba/arka.blend -P blender/kaba/bakis.py -- "$(pwd -W)/$D" "${all[@]}" "${flags[@]}" > var/kaba/cek.log 2>&1
grep -aE "CEKIL|rror|line [0-9]" var/kaba/cek.log
left=()
for a in "${all[@]}"; do
  n=${a#*=}
  grep -aq "CEKILDI $n " var/kaba/cek.log || left+=("$a")
  [ -f "$D/$n.png" ] && PYTHONUTF8=1 uv run --no-project --with numpy --with pillow python blender/arac/film.py "$D/$n.png" "$D/${n}_film.png"
done
[ ${#left[@]} -eq 0 ] || { echo "EKSIK ${left[*]}"; exit 1; }
echo BITTI
