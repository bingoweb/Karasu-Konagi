//! Lets things fall in their own shape and lie where they come to rest: driftwood, stones, twigs.
//!
//! `dusur <in> <out>`, both little-endian, written and read by `blender/kaba/dusur.py`.
//! in: density, friction, how near the parts of a shape must follow its skin (metres), the most parts, the seconds a thing may go on moving; the ground as points
//! and triangles; the shapes likewise, their skins closed; the things: which shape, its size along x, y and z, its turn as x y z w, its place, and whether it lies there already.
//! out: for each thing its turn, its place, and whether it came to rest.
mod parts;
#[cfg(test)]
mod tests;

use parts::{Part, apart};
use rapier3d::parry::query::{PointQueryWithLocation, Ray, RayCast, ShapeCastOptions};
use rapier3d::parry::shape::{ConvexPolyhedron, TriMesh, TriMeshFlags};
use rapier3d::prelude::*;
use std::{env, error::Error, fs, thread, time::Instant};

type Res<T> = Result<T, Box<dyn Error>>;

const STEP: f32 = 1.0 / 240.0;
const LOOK: usize = 6; // after so many steps it is looked who still moves,
const SHORT: f32 = LOOK as f32 * STEP; // which is after so many seconds
const LIES: f32 = 0.0015; // a thing lies when nothing of it has gone farther than this
const CALM: f32 = 0.4; // for so many seconds while they come down one after another,
const SURE: f32 = 1.0; // and all of them together for so many before the heap is believed
const SKIN: f32 = 0.0005; // so far every surface keeps the others off: where two never cut each other it is always plain which way they push
const WAVES: (f32, f32, f32) = (4.0, 0.17, 1.3); // for so many seconds the waves shake them, as if the ground were tipped so far (radians) round and round so often a second, less and less
const MUD: f32 = 0.005; // where it presses the wet ground gives way, and holds back what would roll over it by an arm so long;
const WOOD: f32 = 0.0015; // soaked bark on bark by so long a one
const GRIP: f32 = 0.03; // a push of so small a share of its weight does not get a thing going: what is rough has caught. Reckoned without it, a heap creeps on for ever

struct Reader(Vec<u8>, usize);

impl Reader {
    fn four(&mut self) -> Res<[u8; 4]> {
        let four = self.0.get(self.1..self.1 + 4).ok_or("the file ends too early")?;
        self.1 += 4;
        Ok(four.try_into()?)
    }

    fn whole(&mut self) -> Res<u32> {
        Ok(u32::from_le_bytes(self.four()?))
    }

    fn real(&mut self) -> Res<f32> {
        let x = f32::from_le_bytes(self.four()?);
        if x.is_finite() { Ok(x) } else { Err("a number that is none".into()) }
    }

    fn place(&mut self) -> Res<Vector> {
        Ok(Vector::new(self.real()?, self.real()?, self.real()?))
    }

    fn mesh(&mut self) -> Res<(Vec<Vector>, Vec<[u32; 3]>)> {
        let (points, faces) = (self.whole()?, self.whole()?);
        let v = (0..points).map(|_| self.place()).collect::<Res<Vec<_>>>()?;
        let t = (0..faces).map(|_| Ok([self.whole()?, self.whole()?, self.whole()?])).collect::<Res<Vec<_>>>()?;
        if t.iter().flatten().any(|&k| k >= points) { Err("a triangle on a point that is not there".into()) } else { Ok((v, t)) }
    }
}

struct Thing {
    shape: usize,
    size: Vector,
    pose: Pose,
    lies: bool,
}

struct Body {
    handle: RigidBodyHandle,
    middle: Vector,
    reach: f32,
    ends: Vec<Vector>, // its outermost points on all sides
    here: Pose, // where it was when it was last looked at,
    was: Pose,  // and where it has lain since it moved for the last time
    since: f32,
    held: bool,
    lost: bool,
}

impl Body {
    /// How far any of it has come from one pose to another. By its ends, not by the ball round it: a stick that turns a little about itself has gone nowhere.
    fn went(&self, from: &Pose, to: &Pose) -> f32 {
        self.ends.iter().map(|e| (*to * *e - *from * *e).length()).fold(0.0, f32::max)
    }
}

fn ends(shape: &SharedShape) -> Vec<Vector> {
    let one = [(Pose::IDENTITY, shape.clone())];
    let parts = shape.as_compound().map_or(&one[..], |c| c.shapes());
    (0..27).filter(|k| *k != 13).filter_map(|k| {
        let way = Vector::new((k % 3) as f32 - 1.0, (k / 3 % 3) as f32 - 1.0, (k / 9) as f32 - 1.0);
        parts.iter().filter_map(|(at, s)| Some(*at * s.as_support_map()?.local_support_point(at.rotation.inverse() * way))).max_by(|a, b| a.dot(way).total_cmp(&b.dot(way)))
    }).collect()
}

struct Heap {
    world: PhysicsWorld,
    ground: ColliderHandle,
    floor: TriMesh,
    low: f32,
    rub: f32,
    bodies: Vec<Body>,
}

impl Heap {
    fn new(v: Vec<Vector>, t: Vec<[u32; 3]>, rub: f32) -> Res<Self> {
        let mut world = PhysicsWorld::new();
        world.gravity = Vector::new(0.0, 0.0, -9.81);
        let how = &mut world.integration_parameters;
        (how.dt, how.length_unit, how.num_solver_iterations, how.friction_model) = (STEP, 0.1, 8, FrictionModel::Coulomb);
        how.max_ccd_substeps = 0; // to it everything made of thin parts is always fast: it swept them all in every step, four fifths of the whole time
        // Out of all points with nearly the same normal it would solve four, and take the outermost, touching or not: what lay on others sank and crept for ever.
        how.contact_clustering = false;
        (how.normalized_prediction_distance, how.normalized_contact_recycle_distance) = (0.02, 0.01); // of the length unit: 2 mm and 1 mm
        let floor = TriMesh::with_flags(v, t, TriMeshFlags::FIX_INTERNAL_EDGES)?;
        let ground = world.insert_collider(ColliderBuilder::new(SharedShape::new(floor.clone())).friction(rub).contact_skin(SKIN).build(), None);
        world.step(); // before its first step the world finds nothing, and what was let down first fell from as high as it is wide
        Ok(Self { world, ground, low: floor.local_aabb().mins.z - 1.0, floor, rub, bodies: Vec::new() })
    }

    fn pose(&self, k: usize) -> Pose {
        self.world.bodies.get(self.bodies[k].handle).map_or(Pose::IDENTITY, |b| *b.position())
    }

    /// Lets it go, or holds it fast where it is: what lies need not be reckoned while others come down.
    fn hold(&mut self, k: usize, fast: bool) {
        let was = self.pose(k);
        let b = &mut self.bodies[k];
        (b.here, b.was, b.since, b.held) = (was, was, 0.0, fast);
        if let Some(o) = self.world.bodies.get_mut(b.handle) {
            o.set_body_type(if fast { RigidBodyType::Fixed } else { RigidBodyType::Dynamic }, true);
        }
    }

    /// Nothing rolls on for ever: a torque as strong as what presses, round the middle of where it touches, and never more than stops it.
    fn hold_back(&mut self) {
        for b in self.bodies.iter().filter(|b| !b.held) {
            let Some(o) = self.world.bodies.get(b.handle) else { continue };
            let turn = o.angvel();
            let Some(&own) = o.colliders().first().filter(|_| turn.length() > 1e-6) else { continue };
            let (mut arm, mut press, mut touch) = (0.0, 0.0, Vector::ZERO);
            for p in self.world.contact_pairs_with(own) {
                let gives = if p.collider1 == self.ground || p.collider2 == self.ground { MUD } else { WOOD };
                for c in p.solver_manifolds().iter().flat_map(|m| &m.points) {
                    arm += gives * c.data.impulse;
                    press += c.data.impulse;
                    touch += if p.collider1 == own { c.data.solver_dp1 } else { c.data.solver_dp2 } * c.data.impulse;
                }
            }
            if press > 0.0 {
                let (way, touch) = (turn.normalize(), touch / press);
                let heavy = 1.0 / way.dot(o.mass_properties().effective_world_inv_inertia * way) + o.mass() * touch.reject_from_normalized(way).length_squared();
                let less = -turn * (arm / (heavy * turn.length())).min(1.0);
                let (go, turn) = (o.linvel() + less.cross(-touch), turn + less);
                if let Some(o) = self.world.bodies.get_mut(b.handle) {
                    o.set_linvel(go, false);
                    o.set_angvel(turn, false);
                }
            }
        }
    }

    /// A short while passes; who has lain still for so many seconds is held fast from then on.
    fn pass(&mut self, calm: f32) {
        for _ in 0..LOOK {
            self.world.step();
            self.hold_back();
        }
        for k in 0..self.bodies.len() {
            if self.bodies[k].held {
                continue;
            }
            let mut now = self.pose(k);
            let b = &mut self.bodies[k];
            if b.went(&b.here, &now) < 0.5 * GRIP * 9.81 * SHORT * SHORT {
                now = b.here;
                if let Some(o) = self.world.bodies.get_mut(b.handle) {
                    o.set_position(now, false);
                    o.set_linvel(Vector::ZERO, false);
                    o.set_angvel(Vector::ZERO, false);
                }
            }
            b.here = now;
            if b.went(&b.was, &now) > LIES {
                (b.was, b.since) = (now, 0.0);
            } else {
                b.since += SHORT;
            }
            b.lost = now.translation.z < self.low; // past the edge of the ground
            if b.lost || b.since >= calm {
                self.hold(k, true);
            }
        }
    }

    fn free(&mut self) {
        for k in (0..self.bodies.len()).filter(|&k| !self.bodies[k].lost).collect::<Vec<_>>() {
            self.hold(k, false);
        }
    }

    /// So far a place has to be lifted to be out of the ground: inside of it, or under it, more of the ground's faces above look up than down.
    fn buried(&self, p: Vector) -> f32 {
        let (mut over, mut high) = (Vec::new(), 0.0);
        while let Some(hit) = self.floor.cast_local_ray_and_get_normal(&Ray::new(p + Vector::Z * high, Vector::Z), f32::MAX, false) {
            high += hit.time_of_impact + 1e-4;
            let f = self.floor.triangle(hit.subshape);
            over.push((high, if (f.b - f.a).cross(f.c - f.a).z > 0.0 { 1 } else { -1 }));
        }
        let mut left: i32 = over.iter().map(|o| o.1).sum();
        over.iter().take_while(|o| {
            let inside = left > 0;
            left -= o.1;
            inside
        }).last().map_or(0.0, |o| o.0)
    }

    /// One more thing: from its place it is lifted until it touches neither ground nor anybody, and let down until it all but touches.
    fn add(&mut self, shape: SharedShape, weight: MassProperties, mut pose: Pose, lies: bool) {
        let (ball, ends) = (shape.compute_local_bounding_sphere(), ends(&shape));
        if !lies {
            pose.translation.z += self.buried(pose * ball.center);
            let r = ball.radius + 0.003;
            // whoever still falls near there comes to rest first
            let (here, mut waited) = (pose * ball.center, 0.0);
            while waited < 8.0 && (0..self.bodies.len()).any(|k| !self.bodies[k].held && (self.pose(k) * self.bodies[k].middle - here).truncate().length() < r + self.bodies[k].reach + 0.3) {
                self.pass(CALM);
                waited += SHORT;
            }
            let others: Vec<(Vector, f32)> = (0..self.bodies.len()).map(|k| (self.pose(k) * self.bodies[k].middle, self.bodies[k].reach)).collect();
            let mut p = pose * ball.center;
            for _ in 0..60 {
                let was = p;
                let (on, (tri, _)) = self.floor.project_local_point_and_get_location(p, false);
                let f = self.floor.triangle(tri);
                let (up, away) = ((f.b - f.a).cross(f.c - f.a).normalize_or(Vector::Z), p - on.point);
                if away.dot(up) < 0.0 {
                    p = on.point + up * r;
                } else if away.length() < r {
                    p = on.point + away.normalize_or(up) * r;
                }
                for (c, reach) in &others {
                    let near = r + reach;
                    if (p - *c).length() < near {
                        p.z = c.z + (near * near - (p - *c).truncate().length_squared()).max(0.0).sqrt() + 0.001;
                    }
                }
                if (p - was).length() < 1e-5 {
                    break;
                }
            }
            pose.translation += p - pose * ball.center;
            let down = ShapeCastOptions { max_time_of_impact: 6.0, target_distance: 0.003, ..Default::default() };
            if let Some((_, hit)) = self.world.query_pipeline().cast_shape(&pose, -Vector::Z, &*shape, down) {
                pose.translation.z -= hit.time_of_impact.max(0.0);
            }
        }
        let body = RigidBodyBuilder::dynamic().pose(pose).additional_mass_properties(weight).linear_damping(0.1).angular_damping(1.0).can_sleep(false).build();
        let (handle, _) = self.world.insert(body, ColliderBuilder::new(shape).density(0.0).friction(self.rub).restitution(0.05).contact_skin(SKIN).build());
        self.bodies.push(Body { handle, middle: ball.center, reach: ball.radius, ends, here: pose, was: pose, since: 0.0, held: false, lost: false });
        if lies {
            self.hold(self.bodies.len() - 1, true); // it may lie on one that is still to be added
        } else {
            self.pass(CALM);
        }
    }

    /// The lake has laid them there, and its waves have shaken off all that hung by a hair.
    fn shake(&mut self) {
        self.free();
        let (long, tip, often) = WAVES;
        let (down, mut t) = (self.world.gravity, 0.0);
        while t < long {
            let ((s, c), (n, e)) = ((tip * (1.0 - t / long)).sin_cos(), (std::f32::consts::TAU * often * t).sin_cos());
            self.world.gravity = Vector::new(s * e, s * n, -c) * down.length();
            self.pass(f32::MAX);
            t += SHORT;
        }
        self.world.gravity = down;
    }

    /// All are let go together, and nobody is held fast before all of them lie still at once: who is held while others still move may lose what he lies on and
    /// hang there. Who still moves after `longest` seconds never comes to rest.
    fn settle(&mut self, longest: f32) {
        self.free();
        let mut time = 0.0;
        while time < longest && self.bodies.iter().any(|b| !b.lost && b.since < SURE) {
            self.pass(f32::MAX);
            time += SHORT;
        }
        println!("DUSUR {time:.1} s sonra kıpırdayan {}, düşüp giden {}", self.bodies.iter().filter(|b| !b.lost && b.since < SURE).count(), self.bodies.iter().filter(|b| b.lost).count());
    }
}

/// A shape's parts in one thing's own size.
fn compound(parts: &[Part], size: Vector) -> Res<SharedShape> {
    Ok(SharedShape::compound(parts.iter().map(|p| {
        let v: Vec<Vector> = p.v.iter().map(|q| *q * size).collect();
        let c = ConvexPolyhedron::from_convex_mesh(v.clone(), &p.t).or_else(|| ConvexPolyhedron::from_convex_hull(&v)).ok_or("a part that is no solid")?;
        Ok((Pose::IDENTITY, SharedShape::new(c)))
    }).collect::<Res<Vec<_>>>()?))
}

fn main() -> Res<()> {
    let names: Vec<String> = env::args().skip(1).collect();
    let [from, to] = names.as_slice() else { return Err("dusur <in> <out>".into()) };
    let begun = Instant::now();
    let mut f = Reader(fs::read(from)?, 0);
    let (dense, rub, fine, most, longest) = (f.real()?, f.real()?, f.real()?, f.whole()? as usize, f.real()?);
    let (ground_v, ground_t) = f.mesh()?;
    let shapes = (0..f.whole()?).map(|_| f.mesh()).collect::<Res<Vec<_>>>()?;
    let things = (0..f.whole()?).map(|_| {
        let (shape, size) = (f.whole()? as usize, f.place()?);
        let turn = Rotation::from_xyzw(f.real()?, f.real()?, f.real()?, f.real()?).normalize();
        let pose = Pose::from_parts(f.place()?, turn);
        if shape < shapes.len() { Ok(Thing { shape, size, pose, lies: f.whole()? > 0 }) } else { Err("a shape that is not there".into()) }
    }).collect::<Res<Vec<_>>>()?;

    let big: Vec<f32> = (0..shapes.len()).map(|k| things.iter().filter(|o| o.shape == k).map(|o| o.size.abs().max_element()).fold(1e-6, f32::max)).collect();
    let parts = thread::scope(|s| {
        let all: Vec<_> = shapes.iter().zip(&big).map(|((v, t), big)| s.spawn(move || apart(v, t, fine / big, most).map_err(|e| e.to_string()))).collect();
        all.into_iter().map(|h| h.join().map_err(|_| "a thread broke off".to_string())?).collect::<Result<Vec<_>, String>>()
    })?;
    let most_of = |what: fn(&Part) -> f32| parts.iter().zip(&big).map(|(p, big)| 1000.0 * big * p.iter().map(what).fold(0.0, f32::max)).fold(0.0, f32::max);
    println!("DUSUR {} biçim, en çok {} parça, derisinden en çok {:.1} mm uzak, derisi en çok {:.1} mm dışarıda, {:.1} s", parts.len(), parts.iter().map(Vec::len).max().unwrap_or(0),
        most_of(|q| q.off), most_of(|q| q.out), begun.elapsed().as_secs_f32());

    let mut heap = Heap::new(ground_v, ground_t, rub)?;
    for o in &things {
        let (v, t) = &shapes[o.shape];
        let weight = MassProperties::from_trimesh(dense, &v.iter().map(|p| *p * o.size).collect::<Vec<_>>(), t);
        if weight.mass() <= 0.0 || !weight.mass().is_finite() {
            return Err("a thing without weight: its skin is open or inside out".into());
        }
        heap.add(compound(&parts[o.shape], o.size)?, weight, o.pose, o.lies);
    }
    println!("DUSUR {} parça indi, {:.1} s", things.len(), begun.elapsed().as_secs_f32());
    if things.iter().any(|o| !o.lies) {
        heap.shake();
        println!("DUSUR dalgalar sarstı, {:.1} s", begun.elapsed().as_secs_f32());
    }
    heap.settle(longest);
    let mut out: Vec<u8> = Vec::new();
    for (k, b) in heap.bodies.iter().enumerate() {
        let now = heap.pose(k);
        let (q, p) = (now.rotation, now.translation);
        for x in [q.x, q.y, q.z, q.w, p.x, p.y, p.z, f32::from(u8::from(b.since >= SURE && !b.lost))] {
            out.extend(x.to_le_bytes());
        }
    }
    fs::write(to, out)?;
    println!("DUSUR bitti, {:.1} s", begun.elapsed().as_secs_f32());
    Ok(())
}
