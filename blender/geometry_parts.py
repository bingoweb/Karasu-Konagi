"""Metre-based reusable closed mesh components; no house dimensions or layout."""
import math
from random import Random


def positive(*values):
    if not all(math.isfinite(value) and value > 0 for value in values):
        raise ValueError("Dimensions must be finite and positive")


def rubble_stone(width, height, depth, *, seed=0):
    """Rough, nonrectangular stone in XY with depth along Z.

    Its envelope fits the supplied dimensions. Lay out mortar joints separately.
    """
    positive(width, height, depth)
    rng = Random(seed)
    w, h = width/2, height/2
    clip = min(width,height)*0.22
    k = [rng.uniform(0.45,1.0)*clip for _ in range(8)]
    rim = [(-w+k[0],-h),(w-k[1],-h),(w,-h+k[2]),(w,h-k[3]),
           (w-k[4],h),(-w+k[5],h),(-w,h-k[6]),(-w,-h+k[7])]
    # Three rings: slightly recessed back, irregular body, worn exposed face.
    rings = [(0.91,-depth/2),(1.0,-depth*0.23),(0.90,depth/2)]
    vertices = []
    for scale,z in rings:
        for x,y in rim:
            jitter = rng.uniform(-0.07,0)*depth if z > 0 else 0
            vertices.append((x*scale,y*scale,z+jitter))
    n = len(rim)
    faces = [tuple(reversed(range(n))), tuple(range(2*n,3*n))]
    for ring in range(2):
        off = ring*n
        faces.extend((off+i,off+(i+1)%n,off+n+(i+1)%n,off+n+i) for i in range(n))
    return vertices,faces


def curved_tile(length, wide_end, narrow_end, thickness, crown, *, segments=12, concave=False):
    """Tapered curved ceramic shell, length along Y; both surfaces and edges closed.

    The arc is a circular segment. Thickness is measured along Z. Placement,
    overlaps and rotation belong to the roof layout, not this component.
    """
    positive(length,wide_end,narrow_end,thickness,crown)
    if not 4 <= segments <= 64 or narrow_end > wide_end or crown >= narrow_end/2 or thickness >= crown:
        raise ValueError("Invalid tile section or taper")
    top = []
    for y,width in ((0,wide_end),(length,narrow_end)):
        radius = width**2/(8*crown)+crown/2
        alpha = math.asin(width/(2*radius))
        baseline = radius*math.cos(alpha)
        for i in range(segments+1):
            angle = -alpha+2*alpha*i/segments
            z = radius*math.cos(angle)-baseline
            top.append((radius*math.sin(angle),y,-z if concave else z))
    n = segments+1
    layer = len(top)
    vertices = top+[(x,y,z-thickness) for x,y,z in top]
    faces = []
    for i in range(segments):
        face = (i,i+1,n+i+1,n+i)
        faces.extend((face,tuple(j+layer for j in reversed(face))))
    perimeter = tuple(range(n))+tuple(range(2*n-1,n-1,-1))
    for a,b in zip(perimeter,perimeter[1:]+perimeter[:1]):
        faces.append((b,a,a+layer,b+layer))
    return vertices,faces
