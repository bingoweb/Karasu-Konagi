use super::*;
use parts::tests::ring;

/// A ground that rises along x by so much a metre.
fn slope(rise: f32) -> Heap {
    let v = [(-4.0, -4.0), (4.0, -4.0), (4.0, 4.0), (-4.0, 4.0)].map(|(x, y): (f32, f32)| Vector::new(x, y, rise * x)).to_vec();
    Heap::new(v, vec![[0, 1, 2], [0, 2, 3]], 0.7).unwrap()
}

fn drop(heap: &mut Heap, shape: SharedShape, pose: Pose) {
    let weight = shape.mass_properties(700.0);
    heap.add(shape, weight, pose, false);
}

#[test]
fn a_box_holds_on_a_slope_until_its_friction_gives_way() {
    for (rise, stays) in [(0.5, true), (0.9, false)] {
        let mut heap = slope(rise);
        drop(&mut heap, SharedShape::cuboid(0.2, 0.2, 0.05), Pose::from_parts(Vector::new(0.0, 0.0, 0.1), Rotation::from_rotation_y(-rise.atan())));
        heap.settle(4.0);
        assert_eq!(heap.bodies[0].since >= SURE && !heap.bodies[0].lost, stays, "rise {rise}");
    }
}

#[test]
fn what_lies_has_caught_a_little_beyond_its_friction() {
    // a stick: under a broad flat box the engine's friction is a tenth weaker than it was asked to be
    for (rise, stays) in [(0.715, true), (0.77, false)] {
        let mut heap = slope(rise);
        drop(&mut heap, SharedShape::cuboid(0.4, 0.02, 0.02), Pose::from_parts(Vector::new(0.0, 0.0, 0.1), Rotation::from_rotation_y(-rise.atan())));
        for _ in 0..20 {
            heap.pass(9.0);
        }
        heap.hold(0, true); // what slides goes on sliding there: it has to have come to rest once
        heap.settle(4.0);
        assert_eq!(heap.bodies[0].since >= SURE && !heap.bodies[0].lost, stays, "rise {rise}");
    }
}

#[test]
fn the_first_thing_is_let_down_to_the_ground() {
    let mut heap = slope(0.0);
    let shape = SharedShape::cuboid(0.4, 0.02, 0.02);
    heap.add(shape.clone(), shape.mass_properties(700.0), Pose::from_translation(Vector::new(0.0, 0.0, 1.0)), false);
    assert!(heap.pose(0).translation.z < 0.03, "{}", heap.pose(0).translation.z);
}

#[test]
fn a_log_rolls_only_where_the_slope_beats_the_mud() {
    for (rise, stays) in [(0.7 * MUD / 0.05, true), (1.4 * MUD / 0.05, false)] {
        let mut heap = slope(rise);
        drop(&mut heap, SharedShape::cylinder(0.3, 0.05), Pose::from_translation(Vector::new(0.0, 0.0, 0.2)));
        for _ in 0..40 {
            heap.pass(9.0);
        }
        let box_ = heap.world.contact_pairs().map(ContactPair::total_impulse_magnitude).sum::<f32>() / heap.world.bodies.get(heap.bodies[0].handle).unwrap().mass() / 9.81 / STEP;
        assert!((0.7..1.3).contains(&box_), "it presses {box_} times its weight");
        let from = heap.pose(0);
        for _ in 0..80 {
            heap.pass(9.0);
        }
        let far = (heap.pose(0).translation - from.translation).length();
        assert_eq!(far < 0.004, stays, "rise {rise}: {far}");
    }
}

#[test]
fn a_ring_falls_round_a_peg() {
    let mut heap = slope(0.0);
    heap.world.insert_collider(ColliderBuilder::cuboid(0.05, 0.05, 0.10).friction(0.7).build(), None);
    let (v, t) = ring(0.20, 0.03);
    drop(&mut heap, compound(&apart(&v, &t, 0.004, 256).unwrap(), Vector::ONE).unwrap(), Pose::from_parts(Vector::new(0.02, 0.0, 0.1), Rotation::from_rotation_x(0.2)));
    heap.settle(4.0);
    assert!(heap.bodies[0].since >= SURE);
    let lies = heap.pose(0);
    assert!((lies.translation.z - 0.03).abs() < 0.006 && lies.translation.truncate().length() < 0.13, "{lies:?}");
}

#[test]
fn what_begins_under_the_ground_lies_on_it_and_not_under_what_stands_there() {
    // the open ground, and on it a block that reaches half a metre under it
    let (mut v, mut t) = ([(-4.0, -4.0), (4.0, -4.0), (4.0, 4.0), (-4.0, 4.0)].map(|(x, y): (f32, f32)| Vector::new(x, y, 0.0)).to_vec(), vec![[0, 1, 2], [0, 2, 3]]);
    let (block, sides) = Cuboid::new(Vector::new(0.5, 0.5, 0.5)).to_trimesh();
    v.extend(block);
    t.extend(sides.iter().map(|f| f.map(|k| k + 4)));
    for (x, begins, lies) in [(2.0, -3.0, 0.05), (0.0, -3.0, 0.55), (0.0, 0.2, 0.55), (0.0, 0.9, 0.55), (2.0, 0.3, 0.05)] {
        let mut heap = Heap::new(v.clone(), t.clone(), 0.7).unwrap();
        drop(&mut heap, SharedShape::cuboid(0.1, 0.1, 0.05), Pose::from_translation(Vector::new(x, 0.01, begins)));
        heap.settle(4.0);
        assert!(heap.bodies[0].since >= SURE);
        assert!((heap.pose(0).translation.z - lies).abs() < 0.003, "x {x}, from {begins}: {}", heap.pose(0).translation.z);
    }
}

#[test]
fn a_stick_lies_across_another() {
    let mut heap = slope(0.0);
    for (turn, z) in [(0.0, 0.1), (1.4, 0.4)] {
        drop(&mut heap, SharedShape::cuboid(0.4, 0.02, 0.02), Pose::from_parts(Vector::new(0.0, 0.0, z), Rotation::from_rotation_z(turn)));
    }
    heap.settle(4.0);
    assert!(heap.bodies.iter().all(|b| b.since >= SURE));
    assert!((heap.pose(0).translation.z - 0.02).abs() < 0.003);
    assert!((0.03..0.07).contains(&heap.pose(1).translation.z), "{}", heap.pose(1).translation.z);
}

#[test]
fn round_stones_lie_skin_on_skin() {
    let half = Vector::new(0.30, 0.24, 0.18);
    let (v, t) = Ball::new(1.0).to_trimesh(48, 24);
    let v: Vec<Vector> = v.iter().map(|p| *p * half).collect();
    let shape = compound(&apart(&v, &t, 0.004, 256).unwrap(), Vector::ONE).unwrap();
    let mut heap = slope(0.0);
    for (x, z) in [(0.0, 0.25), (0.35, 0.7)] {
        drop(&mut heap, shape.clone(), Pose::from_translation(Vector::new(x, 0.05, z)));
    }
    heap.settle(10.0);
    assert!(heap.bodies.iter().all(|b| b.since >= SURE));
    let [first, second] = [0, 1].map(|k| heap.pose(k));
    let low = |at: Pose| v.iter().map(|p| (at * *p).z).fold(f32::MAX, f32::min);
    assert!(low(first).abs() < 0.005, "{} over the ground", low(first));
    // how far the second's skin stands in the first, an egg of known shape
    let deep = v.iter().map(|p| (1.0 - ((first.inverse() * (second * *p)) / half).length()) * half.z).fold(f32::MIN, f32::max);
    assert!(deep < 0.009, "{deep} into each other");
    assert!(low(second) < 0.005 && low(second) > -0.005 || deep > -0.02, "it hangs");
}
