"""A film of the pictures that blender/kaba/cekim.py has drawn. Between two of them the movement is worked out (ffmpeg follows what has gone where), then come
the size and the film look, whose grain is new in every picture.

uv run --no-project --with numpy --with pillow python blender/arac/film_yap.py <folder> <out.mp4> [--saniyede=10 --en=1536 --kesme=48,... --kalite=17 --acil=0.5 --kapan=0.7]

--saniyede: how many pictures were drawn for a second; --kesme: the pictures a new shot begins with, over which nothing is worked out; --acil, --kapan: seconds
of rising out of the black and of sinking back into it.
"""
import errno
import itertools
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path[:0] = (str(p) for p in Path(__file__).resolve().parents[:2])
import film
from kaba import dosya

FPS = 30


def between(folder, first, many, rate, w, h):
    """The pictures of one shot, thirty a second; the last one stays as long as any other."""
    count = round(many * FPS / rate)
    way = f"tpad=stop_mode=clone:stop=3,minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none"
    with subprocess.Popen(["ffmpeg", "-v", "error", "-framerate", str(rate), "-start_number", str(first), "-i", str(folder / "f_%04d.png"), "-frames:v", str(count), "-vf",
                           f"trim=end_frame={many},{way}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE) as runs:
        for _ in range(count):
            raw = runs.stdout.read(w * h * 3)
            if len(raw) < w * h * 3:
                raise SystemExit(f"FILM: {first}. kareden başlayan çekim yarım kaldı")
            yield np.frombuffer(raw, np.uint8).reshape(h, w, 3)
    if runs.returncode:
        raise SystemExit(f"FILM: {first}. kareden başlayan çekimin ara kareleri hesaplanamadı")


def main(folder, out, rate, wide, cuts, quality, rises, sinks):
    drawn = sorted(int(p.stem[2:]) for p in folder.glob("f_*.png"))
    if not drawn:
        raise SystemExit(f"FILM: {folder} içinde f_0000.png gibi çizilmiş kare yok")
    if drawn != list(range(drawn[0], drawn[-1] + 1)):
        raise SystemExit("FILM: aradan kare eksik")
    w, h = Image.open(folder / f"f_{drawn[0]:04d}.png").size
    size = wide, round(wide * h / w / 2) * 2
    shots = list(itertools.pairwise([drawn[0], *cuts, drawn[-1] + 1]))
    whole = sum(round((b - a) * FPS / rate) for a, b in shots)

    def write(to):
        try:
            with subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow",
                                   "-crf", str(quality), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(to)], stdin=subprocess.PIPE) as writes:
                for k, seen in enumerate(itertools.chain.from_iterable(between(folder, a, b - a, rate, w, h) for a, b in shots)):
                    light = min(1.0, (k + 1) / (FPS * rises) if rises else 1.0, (whole - 1 - k) / (FPS * sinks) if sinks else 1.0)
                    im = Image.fromarray(seen if light >= 1 else (seen * light**1.5).astype(np.uint8))
                    writes.stdin.write(np.asarray(film.film(im if im.size == size else im.resize(size, Image.Resampling.LANCZOS), k)).tobytes())
        except OSError as e:
            if e.errno not in (errno.EPIPE, errno.EINVAL):  # anything but an encoder that has died
                raise
        if writes.returncode:
            raise SystemExit("FILM: ffmpeg filmi yazamadı")
    dosya.whole(out, write)  # a shot that breaks off leaves the old film
    print("FILM", whole, "kare", round(whole / FPS, 1), "s", out)


if __name__ == "__main__":
    say = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    where, to = (Path(a) for a in sys.argv[1:] if not a.startswith("--"))
    main(where, to, float(say.get("saniyede", 10)), int(say.get("en", 1536)), [int(v) for v in say.get("kesme", "").split(",") if v], int(say.get("kalite", 17)), float(say.get("acil", 0)),
         float(say.get("kapan", 0)))
