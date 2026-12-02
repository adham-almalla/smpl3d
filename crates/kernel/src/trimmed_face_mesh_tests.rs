//! Tessellation of trimmed loft faces after a boolean: no triangle may leave the face.

use std::f64::consts::FRAC_PI_2;

use smpl3d_geom::{Loop2, Plane, Region2, Seg2, Vec2, Vec3};
use truck_modeling::{self as mt, SearchNearestParameter};

use crate::*;

/// Counter-clockwise rounded rectangle centred on the origin.
fn rounded(w: f64, h: f64, r: f64) -> Loop2 {
    let (x, y) = (w / 2.0, h / 2.0);
    let arc = |cx: f64, cy: f64, start: f64| Seg2::Arc { center: Vec2::new(cx, cy), radius: r, start, sweep: FRAC_PI_2 };
    Loop2 {
        segs: vec![
            arc(x - r, -y + r, -FRAC_PI_2),
            Seg2::Line { a: Vec2::new(x, -y + r), b: Vec2::new(x, y - r) },
            arc(x - r, y - r, 0.0),
            Seg2::Line { a: Vec2::new(x - r, y), b: Vec2::new(-x + r, y) },
            arc(-x + r, y - r, FRAC_PI_2),
            Seg2::Line { a: Vec2::new(-x, y - r), b: Vec2::new(-x, -y + r) },
            arc(-x + r, -y + r, 2.0 * FRAC_PI_2),
            Seg2::Line { a: Vec2::new(-x + r, -y), b: Vec2::new(x - r, -y) },
        ],
    }
}

/// The down tube of a bicycle frame: rounded-rectangle sections lofted along a bend.
fn tube() -> Body {
    let s = |o: [f64; 3], y: [f64; 3], w: f64, h: f64, r: f64| {
        (Plane::new(Vec3::new(o[0], o[1], o[2]), Vec3::Y, Vec3::new(y[0], y[1], y[2])).unwrap(), rounded(w, h, r))
    };
    loft(&[
        s([8.0, 0.0, 3.0], [-0.178, 0.0, 0.984], 38.0, 36.0, 10.8),
        s([80.0, 0.0, 16.0], [-0.211, 0.0, 0.977], 60.0, 52.0, 15.6),
        s([175.0, 0.0, 40.0], [-0.596, 0.0, 0.803], 76.0, 66.0, 19.8),
        s([314.248, 0.0, 271.657], [-0.857, 0.0, 0.515], 74.0, 66.0, 19.8),
        s([422.553, 0.0, 451.835], [-0.857, 0.0, 0.515], 66.0, 60.0, 18.0),
        s([484.441, 0.0, 554.793], [-0.857, 0.0, 0.515], 46.0, 44.0, 13.2),
    ])
    .unwrap()
}

/// Each face's mesh area, and how far its triangles' centroids lie off its surface at most.
fn per_face(body: &Body, mesh: &smpl3d_geom::Mesh) -> Vec<(f64, f64)> {
    use mt::ParametricSurface;
    let faces: Vec<&mt::Face> = body.solid.face_iter().collect();
    let mut out = vec![(0.0, 0.0f64); faces.len()];
    for (t, &f) in mesh.triangles.iter().zip(&mesh.tri_face) {
        let ([a, b, c], Some(face), Some(slot)) = (mesh.tri(t).unwrap(), faces.get(f as usize), out.get_mut(f as usize)) else { continue };
        slot.0 += (b - a).cross(c - a).len() / 2.0;
        let g = (a + b + c) / 3.0;
        let surface = face.oriented_surface();
        let (u, v) = surface.search_nearest_parameter(mt::Point3::new(g.x, g.y, g.z), None, 50).unwrap();
        slot.1 = slot.1.max(crate::body::from_p3(surface.subs(u, v)).dist(g));
    }
    out
}

/// A lofted tube whose side faces are ruled across (straight section edges) and long along
/// the loft, joined to a cylinder that trims their ends: the display mesh of a trimmed side
/// fanned one trimming node to boundary nodes hundreds of millimetres away (Delaunay in raw
/// parameters on a strip stretched twentyfold), a flat sheet off the surface.
#[test]
fn trimmed_ruled_loft_faces_mesh_on_their_surfaces() {
    let tube = tube();
    let shell = cylinder(Vec3::new(0.0, -36.5, 0.0), Vec3::Y, 23.0, 73.0).unwrap();
    let joined = boolean(&tube, &shell, BoolOp::Union).unwrap().unwrap();
    let tol = (joined.size() * 1e-3).max(1e-3);
    let display = per_face(&joined, &joined.reference_display_mesh_angular(tol, DISPLAY_ANGLE).unwrap());
    let fine = per_face(&joined, &joined.tessellate(tol / 8.0).unwrap());
    for (fi, ((area, off), (fine_area, _))) in display.iter().zip(&fine).enumerate() {
        // A centroid sags at most about the chord tolerance (the bad sheet was 7 mm off at 0.6).
        assert!(*off < 2.0 * tol, "face {fi}: a triangle lies {off:.2} mm off the surface (tolerance {tol:.2})");
        // Covered once: the area of a much finer mesh (the bad face had two and a half times it).
        assert!((area - fine_area).abs() < 0.02 * fine_area, "face {fi}: mesh area {area:.0} mm², finer mesh {fine_area:.0} mm²");
    }
}

/// #4031: a join whose new face has a boundary segment crossing another in the triangulation's
/// parameters (a sketch point far out, inside the command cap) never reaches the triangulator's
/// assertion: it builds while the boolean's own precision holds, and fails cleanly beyond.
#[test]
fn a_crossing_boundary_segment_does_not_trip_the_triangulator() {
    use std::sync::Arc;
    use std::sync::atomic::{AtomicUsize, Ordering};
    // The mesher runs on worker threads: count the assertion by its message.
    let count = Arc::new(AtomicUsize::new(0));
    let c2 = count.clone();
    let prev = std::panic::take_hook();
    std::panic::set_hook(Box::new(move |info| {
        if info.to_string().contains("previous_region") {
            c2.fetch_add(1, Ordering::SeqCst);
        }
    }));
    let mut volumes = Vec::new();
    for far in [1e6, 3e6, 9.9e8] {
        let block = box_solid(Vec3::ZERO, Vec3::new(40.0, 20.0, 10.0)).unwrap();
        let outer = Loop2::polygon(&[Vec2::new(0.0, 0.0), Vec2::new(40.0, 0.0), Vec2::new(40.0, far), Vec2::new(0.0, 20.0)]);
        let sliver = extrude(&Plane::XY, &[Region2 { outer, holes: vec![] }], 0.0, 10.0).unwrap().remove(0);
        volumes.push(boolean(&block, &sliver, BoolOp::Union).ok().flatten().and_then(|b| measure(&b).ok()).map(|m| m.volume));
    }
    std::panic::set_hook(prev);
    assert_eq!(count.load(Ordering::SeqCst), 0, "the triangulator's assertion fired");
    // The sliver holds the block: its volume is the union's, (40 * (far + 20) / 2) * 10.
    for (far, v) in [(1e6, volumes[0]), (3e6, volumes[1])] {
        let exact = 40.0 * (far + 20.0) / 2.0 * 10.0;
        assert!(v.is_some_and(|v| (v - exact).abs() < 1e-9 * exact), "far {far}: {v:?}");
    }
}

/// A thread's flank as some CAD systems write it to STEP: one cubic spline along the helix over
/// eleven turns (a span per radian), straight across the flank, trimmed inside its domain at
/// both ends and both sides. The trim loop's first point is the corner at the start of the helix.
fn helical_flank() -> (mt::Shell, [(f64, f64); 2]) {
    use mt::{BoundedCurve, Cut};
    use std::f64::consts::TAU;
    let (turns, inner, outer, pitch) = (11.0, 3.76, 4.05, 0.5);
    let n = (turns * TAU).ceil() as usize + 3;
    let span = turns * TAU / (n - 3) as f64;
    let mut knots = vec![0.0; 4];
    knots.extend((1..n - 3).map(|i| i as f64 * span));
    knots.extend([(n - 3) as f64 * span; 4]);
    let end = (n - 3) as f64 * span;
    let at = |i: usize, r: f64, rise: f64| {
        let t = (i as f64 - 1.0) * span;
        mt::Point3::new(r * t.cos(), pitch * t / TAU + rise, r * t.sin())
    };
    let rows: Vec<Vec<mt::Point3>> = (0..n).map(|i| vec![at(i, inner, 0.0), at(i, outer, 0.15)]).collect();
    let surface = mt::BSplineSurface::new((mt::KnotVec::from(knots.clone()), mt::KnotVec::bezier_knot(1)), rows.clone());
    let (u, v) = ((0.3, end - 1.8), (0.1, 0.9));
    // The spline is straight across, so a row of blended controls is the helix at `v`.
    let along = |v: f64| {
        let mut c = mt::BSplineCurve::new(mt::KnotVec::from(knots.clone()), rows.iter().map(|r| r[0] + (r[1] - r[0]) * v).collect());
        let _ = c.cut(u.1);
        c.cut(u.0)
    };
    let (low, high) = (along(v.0), along(v.1));
    let (p00, p10, p01, p11) = (low.front(), low.back(), high.front(), high.back());
    let [w00, w10, w01, w11] = [p00, p10, p01, p11].map(mt::Vertex::new);
    let wire: mt::Wire = vec![
        mt::Edge::new(&w00, &w10, mt::Curve::BSplineCurve(low)),
        mt::Edge::new(&w10, &w11, mt::Curve::Line(mt::Line(p10, p11))),
        mt::Edge::new(&w01, &w11, mt::Curve::BSplineCurve(high)).inverse(),
        mt::Edge::new(&w00, &w01, mt::Curve::Line(mt::Line(p00, p01))).inverse(),
    ]
    .into();
    let face = mt::Face::new(vec![wire], mt::Surface::BSplineSurface(surface));
    (vec![face].into(), [u, v])
}

/// The unhinted search for the first point of the flank's trim loop settled a turn away and off
/// the spline's domain; the walk round the loop came back to the right place, and the loop, not
/// closing, was closed round the whole domain as if across a periodic seam. The face's mesh
/// filled the spline's continuation: imported thread nuts reached hundreds of metres across, with
/// negative volumes.
#[test]
fn a_helical_flank_trimmed_inside_its_spline_meshes_within_its_trim() {
    use mt::ParametricSurface;
    use truck_meshalgo::prelude::*;
    let (shell, [u, v]) = helical_flank();
    let meshed = shell.robust_triangulation_within(Deflection { display: true, ..Deflection::chord(0.05) });
    let pm = meshed.face_iter().next().and_then(|f| f.surface()).expect("the flank is meshed");
    for p in pm.uv_coords() {
        assert!(p.x > u.0 - 1e-6 && p.x < u.1 + 1e-6 && p.y > v.0 - 1e-6 && p.y < v.1 + 1e-6, "({}, {}) outside the trim {u:?} x {v:?}", p.x, p.y);
    }
    // The trimmed area, by the midpoint rule across the trim.
    let surface = shell.face_iter().next().map(|f| f.surface()).expect("one face");
    let (nu, nv) = (4000, 4);
    let (du, dv) = ((u.1 - u.0) / nu as f64, (v.1 - v.0) / nv as f64);
    let exact: f64 = (0..nu)
        .flat_map(|i| (0..nv).map(move |j| (u.0 + (i as f64 + 0.5) * du, v.0 + (j as f64 + 0.5) * dv)))
        .map(|(s, t)| surface.uder(s, t).cross(surface.vder(s, t)).magnitude() * du * dv)
        .sum();
    let mut area = 0.0;
    for t in pm.faces().triangle_iter() {
        let [a, b, c] = [t[0].pos, t[1].pos, t[2].pos].map(|i| pm.positions()[i]);
        area += (b - a).cross(c - a).magnitude() / 2.0;
    }
    assert!((area - exact).abs() < 0.01 * exact, "mesh area {area} vs {exact}");
}

/// A face meshed off its spline's domain (the flank above, before its trim loop was walked
/// right) is left out of a body's mesh rather than blowing up its bounds; one meshed on its
/// domain is kept.
#[test]
fn a_face_meshed_off_its_spline_is_left_out() {
    use truck_meshalgo::prelude::*;
    let (shell, _) = helical_flank();
    let surface = shell.face_iter().next().map(|f| f.surface()).expect("one face");
    let meshed = shell.robust_triangulation_within(Deflection { display: true, ..Deflection::chord(0.05) });
    let pm = meshed.face_iter().next().and_then(|f| f.surface()).expect("the flank is meshed");
    assert!(!crate::body::runs_off_its_surface(&pm, &surface));
    let mut far = pm.clone();
    let p = far.positions()[0];
    far.positions_mut()[0] = mt::Point3::new(p.x + 1e5, p.y, p.z + 2e5);
    assert!(crate::body::runs_off_its_surface(&far, &surface));
    // A plane's mesh is never taken for a continuation, however far it reaches.
    let plane = mt::Surface::Plane(mt::Plane::new(mt::Point3::origin(), mt::Point3::new(1.0, 0.0, 0.0), mt::Point3::new(0.0, 1.0, 0.0)));
    assert!(!crate::body::runs_off_its_surface(&far, &plane));
}
