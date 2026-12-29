//! A shape as convex parts that follow its skin: what is convex falls and touches quickly, and a forked branch must not lie on the air between its twigs.
use rapier3d::parry::query::PointQueryWithLocation;
use rapier3d::parry::shape::TriMesh;
use rapier3d::parry::transformation::try_convex_hull;
use rapier3d::prelude::*;
use std::error::Error;

type Tri = [Vector; 3];

const WAYS: usize = 96; // a hull is known by its outermost points in so many directions
const LOOKS: usize = 600; // on so many places of a hull it is measured how far it stands off the skin

struct Hull {
    v: Vec<Vector>,
    t: Vec<[u32; 3]>,
    holds: f32,
}

pub struct Part {
    pub v: Vec<Vector>,
    pub t: Vec<[u32; 3]>,
    pub off: f32,  // so far it stands off the skin,
    pub out: f32,  // and so far the skin stands out of it
    there: Vector,
    holds: f32,
    tris: Vec<Tri>,
}

/// The hull round some points, or none if they lie in one plane.
fn round(points: &[Vector]) -> Option<Hull> {
    if points.len() < 4 {
        return None;
    }
    let (v, t) = try_convex_hull(points).ok()?;
    let middle = v.iter().copied().sum::<Vector>() / v.len() as f32;
    let holds = t.iter().map(|f| {
        let [a, b, c] = f.map(|k| v[k as usize] - middle);
        a.dot(b.cross(c)).abs() / 6.0
    }).sum();
    (t.len() >= 4).then_some(Hull { v, t, holds })
}

/// The hull round some triangles, as a few ways see it: a little of what is round it leaves out.
fn hull(tris: &[Tri], ways: &[Vector]) -> Option<Hull> {
    let mut far = vec![(f32::MIN, Vector::ZERO); ways.len()];
    for p in tris.iter().flatten() {
        for (f, w) in far.iter_mut().zip(ways) {
            let d = p.dot(*w);
            if d > f.0 {
                *f = (d, *p);
            }
        }
    }
    let mut points: Vec<Vector> = Vec::with_capacity(far.len());
    for (d, p) in far {
        if d > f32::MIN && !points.contains(&p) {
            points.push(p);
        }
    }
    round(&points)
}

/// A hull's sides: which way each looks, and how far out it stands.
fn sides(hull: &Hull) -> Vec<(Vector, f32)> {
    let middle = hull.v.iter().copied().sum::<Vector>() / hull.v.len() as f32;
    hull.t.iter().filter_map(|f| {
        let [a, b, c] = f.map(|k| hull.v[k as usize]);
        let way = (b - a).cross(c - a).try_normalize()?;
        let way = if way.dot(a - middle) < 0.0 { -way } else { way };
        Some((way, way.dot(a)))
    }).collect()
}

/// Drawn again round the corners that stand out of it farthest, a few at a time, until none does by more than `over`. How far one still does.
fn grown(mut hull: Hull, tris: &[Tri], over: f32) -> (Hull, f32) {
    let mut turn = 0;
    loop {
        let sides = sides(&hull);
        let mut far = vec![(0.0, Vector::ZERO); sides.len()];
        for p in tris.iter().flatten() {
            for ((way, at), f) in sides.iter().zip(&mut far) {
                let d = way.dot(*p) - at;
                if d > f.0 {
                    *f = (d, *p);
                }
            }
        }
        far.sort_by(|a, b| b.0.total_cmp(&a.0));
        turn += 1;
        let left = far[0].0;
        let mut points = hull.v.clone();
        for (_, p) in far.iter().take_while(|f| f.0 > over.max(0.5 * left)) {
            if !points.contains(p) && points.len() < hull.v.len() + 12 {
                points.push(*p);
            }
        }
        match round(&points) {
            Some(more) if left > over && turn < 60 => hull = more,
            _ => return (hull, left),
        }
    }
}

/// The triangles on either side of a plane; those it goes through are cut.
fn cut(tris: &[Tri], way: Vector, at: f32) -> [Vec<Tri>; 2] {
    let mut out = [Vec::with_capacity(tris.len()), Vec::with_capacity(tris.len())];
    for t in tris {
        let s = t.map(|p| p.dot(way) - at);
        let low = s.iter().filter(|x| **x < 0.0).count();
        match low {
            3 => out[0].push(*t),
            0 => out[1].push(*t),
            _ => {
                let alone = usize::from(low == 2); // the side on which one corner lies by itself
                let first = (0..3).find(|&k| (s[k] < 0.0) == (alone == 0)).unwrap_or(0);
                let [(a, sa), (b, sb), (c, sc)] = [0, 1, 2].map(|k| (t[(first + k) % 3], s[(first + k) % 3]));
                let (p, q) = (a + (b - a) * (sa / (sa - sb)), a + (c - a) * (sa / (sa - sc)));
                out[alone].push([a, p, q]);
                out[1 - alone].extend([[p, b, c], [p, c, q]]);
            }
        }
    }
    out
}

/// How far a hull stands off the skin at most, and where. What of it lies inside the thing stands off nothing.
fn measured(tris: Vec<Tri>, hull: Hull, skin: &TriMesh, fine: f32, chance: &mut u32) -> Part {
    let mut next = || {
        *chance ^= *chance << 13;
        *chance ^= *chance >> 17;
        *chance ^= *chance << 5;
        *chance as f32 / u32::MAX as f32
    };
    let (Hull { v, t, holds }, out) = grown(hull, &tris, fine);
    let mut sum = 0.0;
    let share: Vec<f32> = t.iter().map(|f| {
        let [a, b, c] = f.map(|k| v[k as usize]);
        sum += (b - a).cross(c - a).length();
        sum
    }).collect();
    let (mut off, mut there) = (0.0, v[0]);
    for _ in 0..LOOKS {
        let r = next() * sum;
        let [a, b, c] = t[share.partition_point(|s| *s < r).min(t.len() - 1)].map(|k| v[k as usize]);
        let (mut i, mut j) = (next(), next());
        if i + j > 1.0 {
            (i, j) = (1.0 - i, 1.0 - j);
        }
        let x = a + (b - a) * i + (c - a) * j;
        let (on, (tri, _)) = skin.project_local_point_and_get_location(x, false);
        let away = x - on.point;
        let f = skin.triangle(tri);
        if away.length() > off && away.dot((f.b - f.a).cross(f.c - f.a)) > 0.0 {
            (off, there) = (away.length(), on.point);
        }
    }
    Part { v, t, off, out, there, holds, tris }
}

/// A shape in convex parts that stand off its skin by `fine` at most, or as near to that as `most` of them come. Always the worst one is cut in two, where the
/// two together take up the least room; never a slab into two slabs, for half a ring takes up as much room as the whole and only its quarters take up less.
pub fn apart(v: &[Vector], t: &[[u32; 3]], fine: f32, most: usize) -> Result<Vec<Part>, Box<dyn Error>> {
    let ways: Vec<Vector> = (0..WAYS).map(|k| {
        let h = 1.0 - 2.0 * (k as f32 + 0.5) / WAYS as f32;
        let (s, c) = (std::f32::consts::PI * (1.0 + 5f32.sqrt()) * (k as f32 + 0.5)).sin_cos();
        Vector::new((1.0 - h * h).sqrt() * c, (1.0 - h * h).sqrt() * s, h)
    }).collect();
    let skin = TriMesh::new(v.to_vec(), t.to_vec())?;
    let tris: Vec<Tri> = t.iter().map(|f| f.map(|k| v[k as usize])).collect();
    let mut chance = 2_463_534_242;
    let whole = hull(&tris, &ways).ok_or("a shape without any thickness")?;
    let mut out = vec![measured(tris, whole, &skin, fine, &mut chance)];
    let mut done = vec![false]; // too small to be cut any further
    while out.len() < most {
        let Some(i) = (0..out.len()).filter(|&k| !done[k] && out[k].off > fine).max_by(|&a, &b| out[a].off.total_cmp(&out[b].off)) else { break };
        let area = |t: &Tri| (t[1] - t[0]).cross(t[2] - t[0]).length();
        let sum = out[i].tris.iter().map(area).sum::<f32>().max(1e-12);
        let middle = out[i].tris.iter().map(|t| (t[0] + t[1] + t[2]) / 3.0 * (area(t) / sum)).sum::<Vector>();
        let mut spread = Matrix::ZERO;
        for t in &out[i].tris {
            let d = (t[0] + t[1] + t[2]) / 3.0 - middle;
            spread += Matrix::from_cols(d * d.x, d * d.y, d * d.z) * (area(t) / sum);
        }
        let own = SymmetricEigen::new(spread).eigenvectors;
        let sides = [own.x_axis, own.y_axis, own.z_axis].map(|way| {
            let (lo, hi) = out[i].v.iter().map(|p| p.dot(way)).fold((f32::MAX, f32::MIN), |(l, h), s| (l.min(s), h.max(s)));
            (way, lo, hi - lo)
        });
        let long = sides.iter().map(|s| s.2).fold(1e-9, f32::max);
        let mut best: Option<(f32, [Vec<Tri>; 2], [Hull; 2])> = None;
        for (way, lo, wide) in sides.into_iter().filter(|s| s.2 > 0.4 * long) {
            for at in (1..8).map(|k| k as f32 / 8.0).chain([(out[i].there.dot(way) - lo) / wide]).filter(|s| (0.02..0.98).contains(s)) {
                let two = cut(&out[i].tris, way, lo + at * wide);
                if let (Some(a), Some(b)) = (hull(&two[0], &ways), hull(&two[1], &ways)) {
                    let room = (a.holds + b.holds) / out[i].holds.max(1e-15) + 0.05 * (2.0 * at - 1.0).abs() + 0.05 * (1.0 - wide / long);
                    if best.as_ref().is_none_or(|k| room < k.0) {
                        best = Some((room, two, [a, b]));
                    }
                }
            }
        }
        if let Some((_, [one, other], [a, b])) = best {
            out[i] = measured(one, a, &skin, fine, &mut chance);
            out.push(measured(other, b, &skin, fine, &mut chance));
            done.push(false);
        } else {
            done[i] = true;
        }
    }
    Ok(out)
}

#[cfg(test)]
pub mod tests {
    use super::*;

    /// A ring in the plane z = 0: how far its middle line runs from the centre, and how thick it is.
    pub fn ring(wide: f32, thick: f32) -> (Vec<Vector>, Vec<[u32; 3]>) {
        let (n, m) = (48u32, 12u32);
        let turn = |k: u32, of: u32| (k as f32 / of as f32 * std::f32::consts::TAU).sin_cos();
        let v = (0..n * m).map(|k| {
            let ((s, c), (h, r)) = (turn(k / m, n), turn(k % m, m));
            Vector::new((wide + thick * r) * c, (wide + thick * r) * s, thick * h)
        }).collect();
        let t = (0..n * m).flat_map(|k| {
            let (i, j) = (k / m, k % m);
            let at = |i: u32, j: u32| (i % n) * m + j % m;
            [[at(i, j), at(i + 1, j), at(i + 1, j + 1)], [at(i, j), at(i + 1, j + 1), at(i, j + 1)]]
        }).collect();
        (v, t)
    }

    #[test]
    fn a_ring_keeps_its_hole() {
        let (v, t) = ring(0.20, 0.03);
        let parts = apart(&v, &t, 0.004, 256).unwrap();
        assert!(parts.iter().all(|p| p.off <= 0.004), "{:?}", parts.iter().map(|p| p.off).fold(0.0, f32::max));
        assert!(parts.iter().flat_map(|p| &p.v).all(|p| p.truncate().length() > 0.16));
    }

    #[test]
    fn nothing_of_a_round_stone_stands_out_of_its_parts() {
        let (v, t) = Ball::new(0.30).to_trimesh(48, 24);
        let v: Vec<Vector> = v.iter().map(|p| Vector::new(p.x, 0.8 * p.y, 0.6 * p.z)).collect();
        let parts = apart(&v, &t, 0.004, 256).unwrap();
        let all: Vec<_> = parts.iter().map(|q| sides(&Hull { v: q.v.clone(), t: q.t.clone(), holds: 0.0 })).collect();
        for p in &v {
            let out = all.iter().map(|q| q.iter().map(|(way, at)| way.dot(*p) - at).fold(f32::MIN, f32::max)).fold(f32::MAX, f32::min);
            assert!(out < 0.0041, "{p:?} stands out by {out}");
        }
        assert!(parts.iter().map(|q| q.v.len()).sum::<usize>() < 400);
    }

    #[test]
    fn a_cut_leaves_no_skin_out() {
        let (v, t) = ring(0.20, 0.03);
        let tris: Vec<Tri> = t.iter().map(|f| f.map(|k| v[k as usize])).collect();
        let area = |all: &[Tri]| all.iter().map(|t| (t[1] - t[0]).cross(t[2] - t[0]).length() / 2.0).sum::<f32>();
        let two = cut(&tris, Vector::new(0.6, 0.8, 0.0), 0.05);
        assert!((area(&two[0]) + area(&two[1]) - area(&tris)).abs() < 1e-4);
        assert!(two[0].iter().flatten().all(|p| p.dot(Vector::new(0.6, 0.8, 0.0)) < 0.05 + 1e-5));
    }
}
