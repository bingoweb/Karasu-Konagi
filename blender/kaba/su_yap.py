"""Cuts the scanned litter of an autumn wood apart: every leaf, twig and bit of bark that lies alone in the scan becomes an outline of its own, with the
shape it had there: how it curls and where its veins stand out is worked back out of the slopes in the scan's normal map.

uv run --no-project --with numpy --with pillow --with scipy python -I blender/kaba/su_yap.py <kaynak>  (-I: this folder has a dis.py)
Writes <kaynak>/su/yapraklar.npz: `kenar`, the outlines one after another in parts of the scan (0..1, y up), and `son`, where each of them ends; `kutu`, the
box of each (first column, first row from below, columns, rows, of 2048), and `boy`, the heights in all those boxes one after another, row by row, in metres.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy import sparse
from scipy.sparse.linalg import spsolve

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kaba import dosya

Image.MAX_IMAGE_PIXELS = None


def outline(mask):
    """Once round it, point by point (Moore's neighbours)."""
    m = np.pad(mask, 1)
    a, b = np.argwhere(m)[0]
    first, here, came = (a, b), (a, b), 6
    ways = ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1))
    line = [first]
    while len(line) < 40000:
        for k in range(8):
            d = (came + 1 + k) % 8
            q = (here[0] + ways[d][0], here[1] + ways[d][1])
            if m[q]:
                came, here = (d + 4) % 8, q
                break
        if here == first:
            break
        line.append(here)
    return np.array(line, float) - 1


def fewer(p, much):
    """Only the points it needs so as to stay nearer than `much` to its line (Douglas and Peucker)."""
    keep, stack = np.zeros(len(p), bool), [(0, len(p) - 1)]
    keep[[0, -1]] = True
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        d = p[b] - p[a]
        long = np.hypot(*d)
        q = p[a + 1:b] - p[a]
        off = np.abs(d[0] * q[:, 1] - d[1] * q[:, 0]) / long if long > 0 else np.hypot(*q.T)
        k = int(np.argmax(off))
        if off[k] > much:
            keep[a + 1 + k] = True
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    return p[keep]


def risen(line, slope, cell=2.0 / 2048):
    """How high one piece stands over its own middle (metres), so that from each point to the next it climbs as the scan says: the least squares of all of them."""
    q = line * 2048
    low = np.floor(q.min(0)).astype(int) - 2
    size = np.ceil(q.max(0)).astype(int) + 3 - low
    im = Image.new("1", tuple(int(v) for v in size))
    ImageDraw.Draw(im).polygon([tuple(v) for v in q - low], fill=1, outline=1)
    own = np.asarray(im)
    number = np.where(own, np.cumsum(own).reshape(own.shape) - 1, -1)
    from_, to, climb = [], [], []
    for axis in (0, 1):
        a, b = (tuple(np.s_[k:] if axis == i and k else np.s_[:-1] if axis == i else np.s_[:] for i in (0, 1)) for k in (0, 1))
        both = own[a] & own[b]
        s = slope[axis][low[1]:low[1] + size[1], low[0]:low[0] + size[0]]
        from_.append(number[a][both])
        to.append(number[b][both])
        climb.append(0.5 * cell * (s[a] + s[b])[both])
    from_, to, climb = (np.concatenate(v) for v in (from_, to, climb))
    e, ones = np.arange(len(climb)), np.ones(len(climb))
    step = sparse.csr_matrix((np.concatenate([ones, -ones]), (np.concatenate([e, e]), np.concatenate([to, from_]))), shape=(len(climb), own.sum()))
    h = np.zeros(own.shape)
    h[own] = spsolve((step.T @ step + 1e-6 * sparse.eye(own.sum())).tocsc(), step.T @ climb)
    near = nd.distance_transform_edt(~own, return_distances=False, return_indices=True)
    return (*low, *size), (h - h[own].mean())[tuple(near)]


if __name__ == "__main__":
    kaynak = Path(sys.argv[1])
    there = np.asarray(Image.open(kaynak / "materials/leaves/Dead_Leaves_sk4namn_4K_Opacity.jpg").convert("L")) > 140
    colour = np.asarray(Image.open(kaynak / "materials/leaves/Dead_Leaves_sk4namn_4K_BaseColor.jpg").convert("RGB"))
    pale, light = colour.min(2) > 165, (colour / 255.0) ** 2.2 @ (0.2126, 0.7152, 0.0722)
    label, _ = nd.label(there)
    lines, seen = [], []
    for k, box in enumerate(nd.find_objects(label), 1):
        own = nd.binary_fill_holes(label[box] == k)
        size, (h, w) = own.sum(), own.shape
        if not 260 < size < 90000 or max(h, w) > 900 or box[0].start < 3 or box[1].start < 3 or box[0].stop > 4093 or box[1].stop > 4093:
            continue
        rim = own & ~nd.binary_erosion(own, iterations=5)
        if (pale[box] & rim).sum() > 0.06 * rim.sum():  # cut out with a white edge of the table it lay on
            continue
        if light[box][own].mean() > 0.17:  # dry and pale: on black water it looks like paper
            continue
        if any(abs(size - s) < 3 and {h, w} == {a, b} for s, a, b in seen):  # the scan repeats some, turned round
            continue
        seen.append((size, h, w))
        p = fewer(outline(own), 2.2)
        edge, (thin, long) = np.hypot(*(np.roll(p, -1, 0) - p).T), np.sqrt(np.linalg.eigvalsh(np.cov(p.T)))
        if max(h, w) < 92 and thin > 0.25 * long and np.sort(edge)[-3:].sum() > 0.40 * edge.sum():  # a crumb whose edge the cut-out made, not the leaf: a snip of paper
            continue
        lines.append(np.stack([(p[:, 1] + box[1].start + 0.5) / 4096, 1 - (p[:, 0] + box[0].start + 0.5) / 4096], 1))
    with Image.open(kaynak / "materials/leaves/Dead_Leaves_sk4namn_4K_Normal.jpg") as im:
        way = np.asarray(im.convert("RGB").resize((2048, 2048), Image.Resampling.BOX), np.float32)[::-1] / 127.5 - 1
    slope = [-way[..., k] / np.maximum(way[..., 2], 0.15) for k in (1, 0)]  # its green looks up: only so do the slopes make a surface
    boxes, heights = zip(*(risen(q, slope) for q in lines), strict=True)
    dosya.whole(kaynak / "su/yapraklar.npz", lambda to: np.savez_compressed(
        to, kenar=np.concatenate(lines).astype(np.float32), son=np.cumsum([len(q) for q in lines]), kutu=np.array(boxes, np.int32), boy=np.concatenate([h.ravel() for h in heights]).astype(np.float32)))
    print(len(lines), "parça,", sum(map(len, lines)), "köşe; 5 cm'den uzun", sum(float(np.ptp(q, axis=0).max()) > 0.025 for q in lines))
