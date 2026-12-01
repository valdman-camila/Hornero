import math
import traceback
import Rhino.Geometry as rg
import rhinoscriptsyntax as rs
import System

tol = 0.01
msgs = []
zig_counts = []

AllCurves = []
SamplePoints = []
Debug = ""


# =========================================================
# FUNCIONES AUXILIARES
# =========================================================

def to_curve(c):
    if c is None:
        return None

    if isinstance(c, rg.Curve):
        return c.DuplicateCurve()

    if hasattr(c, "Value"):
        value = c.Value
        if isinstance(value, rg.Curve):
            return value.DuplicateCurve()

    try:
        import Rhino
        if isinstance(c, System.Guid):
            obj = Rhino.RhinoDoc.ActiveDoc.Objects.FindId(c)
            if obj is not None and isinstance(obj.Geometry, rg.Curve):
                return obj.Geometry.DuplicateCurve()
    except:
        pass

    try:
        curve = rs.coercecurve(c)
        if curve is not None:
            return curve.DuplicateCurve()
    except:
        pass

    return None


def orient_like(curve, reference):
    c = curve.DuplicateCurve()

    same_direction = (
        c.PointAtStart.DistanceTo(reference.PointAtStart)
        + c.PointAtEnd.DistanceTo(reference.PointAtEnd)
    )
    reverse_direction = (
        c.PointAtStart.DistanceTo(reference.PointAtEnd)
        + c.PointAtEnd.DistanceTo(reference.PointAtStart)
    )

    if reverse_direction < same_direction:
        c.Reverse()

    return c


def parameter_at_length(curve, distance):
    total_length = curve.GetLength()

    if distance <= tol:
        return curve.Domain.T0
    if distance >= total_length - tol:
        return curve.Domain.T1

    success, t = curve.LengthParameter(distance)
    if success:
        return t
    return None


def perpendicular_connection(source, target, t, plane):
    p = source.PointAt(t)
    tangent = source.TangentAt(t)

    normal = rg.Vector3d.CrossProduct(plane.Normal, tangent)
    if not normal.Unitize():
        return None

    bbox_a = source.GetBoundingBox(True)
    bbox_b = target.GetBoundingBox(True)
    span = max(bbox_a.Diagonal.Length, bbox_b.Diagonal.Length) * 2.0

    line = rg.LineCurve(p - normal * span, p + normal * span)

    intersections = rg.Intersect.Intersection.CurveCurve(
        line, target, tol, tol
    )

    if intersections is None or intersections.Count == 0:
        return None

    best_event = None
    best_distance = float("inf")

    for event in intersections:
        d = p.DistanceTo(event.PointA)
        if d < best_distance:
            best_distance = d
            best_event = event

    if best_event is None:
        return None

    connector = rg.LineCurve(p, best_event.PointB)
    return connector, best_event.ParameterB


def apply_fillet(path, R, must_close):
    if R is not None and R > 0:
        rounded = rg.Curve.CreateFilletCornersCurve(
            path, R, tol, math.radians(1.0)
        )
        if rounded is not None and (not must_close or rounded.IsClosed):
            return rounded
    return path


# =========================================================
# ZIGZAG CIRCULAR
# =========================================================

def build_circular_zigzag(curve_a, curve_b, base_circle, reference,
                          n_advances, R):

    center = base_circle.Center
    circle_plane = base_circle.Plane

    radius_a = curve_a.PointAtStart.DistanceTo(center)
    radius_b = curve_b.PointAtStart.DistanceTo(center)

    if radius_a <= tol or radius_b <= tol:
        return None

    angle_step = math.pi / n_advances

    start_vector = reference.PointAtStart - center
    start_x = start_vector * circle_plane.XAxis
    start_y = start_vector * circle_plane.YAxis
    start_angle = math.atan2(start_y, start_x)

    expected_tangent = (
        -circle_plane.XAxis * math.sin(start_angle)
        + circle_plane.YAxis * math.cos(start_angle)
    )
    reference_tangent = reference.TangentAt(reference.Domain.T0)

    direction = 1.0
    if expected_tangent * reference_tangent < 0:
        direction = -1.0

    def circle_point(radius, angle):
        return (
            center
            + circle_plane.XAxis * (radius * math.cos(angle))
            + circle_plane.YAxis * (radius * math.sin(angle))
        )

    segments = []
    total_steps = 2 * n_advances

    for i in range(total_steps):

        angle0 = start_angle + direction * angle_step * i
        angle1 = start_angle + direction * angle_step * (i + 1)
        angle_mid = (angle0 + angle1) / 2.0

        if i % 2 == 0:
            current_radius = radius_a
            target_radius = radius_b
        else:
            current_radius = radius_b
            target_radius = radius_a

        p0 = circle_point(current_radius, angle0)
        pm = circle_point(current_radius, angle_mid)

        # Último paso: usar exactamente el ángulo inicial para cerrar.
        if i == total_steps - 1:
            angle1 = start_angle

        p1 = circle_point(current_radius, angle1)

        arc = rg.Arc(p0, pm, p1)
        if not arc.IsValid:
            return None

        segments.append(rg.ArcCurve(arc))

        connector_end = circle_point(target_radius, angle1)
        segments.append(rg.LineCurve(p1, connector_end))

    joined = rg.Curve.JoinCurves(segments, tol)

    if not joined or len(joined) != 1:
        msgs.append("WARNING: circular zigzag did not join into a single curve")
        return None

    path = joined[0]

    if not path.IsClosed:
        gap = path.PointAtStart.DistanceTo(path.PointAtEnd)
        if gap <= tol * 10.0:
            path.MakeClosed(tol)

    if not path.IsClosed:
        msgs.append("WARNING: circular zigzag did not close")
        return None

    return apply_fillet(path, R, True)


# =========================================================
# ZIGZAG ABIERTO
# =========================================================

def build_zigzag(curve_a, curve_b, L, start_on_a, plane, R):

    segments = []

    current = curve_a if start_on_a else curve_b
    target = curve_b if start_on_a else curve_a

    current_distance = 0.0

    max_iter = int(current.GetLength() / L) * 4 + 10
    it = 0

    while current_distance < current.GetLength() - tol:

        it += 1
        if it > max_iter:
            msgs.append("WARNING: open zigzag stopped by iteration limit")
            return None

        total_length = current.GetLength()
        next_distance = min(current_distance + L, total_length)

        t_start = parameter_at_length(current, current_distance)
        t_end = parameter_at_length(current, next_distance)

        if t_start is None or t_end is None:
            return None

        longitudinal = current.Trim(t_start, t_end)
        if longitudinal is not None:
            segments.append(longitudinal)

        if next_distance >= total_length - tol:
            break

        result = perpendicular_connection(current, target, t_end, plane)
        if result is None:
            return None

        connector, target_parameter = result
        segments.append(connector)

        target_distance = target.GetLength(
            rg.Interval(target.Domain.T0, target_parameter)
        )

        current_distance = target_distance

        previous = current
        current = target
        target = previous

    joined = rg.Curve.JoinCurves(segments, tol)

    if not joined or len(joined) != 1:
        msgs.append("WARNING: open zigzag did not join into a single curve")
        return None

    return apply_fillet(joined[0], R, False)


# =========================================================
# UN NIVEL: 2 offsets exteriores + zigzag
# =========================================================

def wall_level(crv, D, WG, L_i, R, n_adv):

    ok, plane = crv.TryGetPlane(tol)

    if not ok:
        plane = rg.Plane.WorldXY
    elif crv.IsClosed and plane.Normal.Z < 0:
        plane.Flip()

    outer1 = crv.Offset(plane, D, tol, rg.CurveOffsetCornerStyle.Sharp)
    outer2 = crv.Offset(plane, -D, tol, rg.CurveOffsetCornerStyle.Sharp)

    if not outer1 or not outer2 or len(outer1) != 1 or len(outer2) != 1:
        msgs.append("ERROR: could not generate the outer offsets")
        return None

    outer_a = outer1[0]
    outer_b = outer2[0]

    D_int = D - WG

    inner1 = crv.Offset(plane, D_int, tol, rg.CurveOffsetCornerStyle.Sharp)
    inner2 = crv.Offset(plane, -D_int, tol, rg.CurveOffsetCornerStyle.Sharp)

    if not inner1 or not inner2 or len(inner1) != 1 or len(inner2) != 1:
        msgs.append("ERROR: could not generate the inner guides")
        return None

    guide_a = orient_like(inner1[0], crv)
    guide_b = orient_like(inner2[0], crv)

    circle_success = False
    base_circle = None

    if crv.IsClosed:
        circ_tol = max(tol, 1e-4 * crv.GetLength())
        circle_success, base_circle = crv.TryGetCircle(circ_tol)
        if not circle_success:
            msgs.append(
                "WARNING: closed curve not recognized as a circle, "
                "using the open zigzag"
            )

    if circle_success:
        zigzag = build_circular_zigzag(
            guide_a, guide_b, base_circle, crv, n_adv, R
        )
        zig_counts.append(n_adv)
    else:
        zigzag = build_zigzag(guide_a, guide_b, L_i, True, plane, R)
        zig_counts.append(int(math.ceil(crv.GetLength() / L_i)))

    if zigzag is None:
        msgs.append("ERROR: could not generate the zigzag")
        return None

    return [outer_a, outer_b, zigzag]


# =========================================================
# CONSTRUCCIÓN DEL MURO / DOMO
# =========================================================

def build_wall(curves, D, WG, L, R):

    if len(curves) == 1:
        msgs.append("Single level: output for WallSlicer")

    curves = sorted(curves, key=lambda c: c.GetBoundingBox(True).Min.Z)

    for i in range(1, len(curves)):
        z0 = curves[i - 1].GetBoundingBox(True).Min.Z
        z1 = curves[i].GetBoundingBox(True).Min.Z
        if abs(z1 - z0) <= tol:
            msgs.append(
                "ERROR: two profiles are at the same height Z=%s" % z1
            )
            return None

    lengths = [c.GetLength() for c in curves]
    avg = sum(lengths) / len(lengths)

    # Misma cantidad de avances en todos los niveles circulares.
    n_adv = max(2, int(round(avg / (2.0 * L))))

    levels = []

    for i, c in enumerate(curves):

        L_i = L * lengths[i] / avg

        level = wall_level(c, D, WG, L_i, R, n_adv)

        if level is None:
            msgs.append("ERROR: failed to generate level %d" % i)
            return None

        levels.append(level)

    if len(set(zig_counts)) > 1:
        msgs.append(
            "WARNING: different number of segments per level: %s" % zig_counts
        )

    all_curves = []

    for level in levels:
        for crv in level:
            dup = crv.DuplicateCurve()
            if dup is not None and dup.IsValid:
                all_curves.append(dup)
            else:
                msgs.append("WARNING: a curve could not be duplicated.")

    msgs.append("Levels generated: %d" % len(levels))
    msgs.append("Curves generated: %d" % len(all_curves))

    return all_curves


# =========================================================
# EJECUCIÓN
# =========================================================

try:

    try:
        input_items = list(Crv)
    except:
        input_items = [Crv] if Crv is not None else []

    curves = []

    for i, item in enumerate(input_items):

        c = to_curve(item)

        if c is not None and c.IsValid:

            # Orientación consistente (antihoraria respecto de Z)
            # para que los offsets caigan del mismo lado en cada nivel.
            if c.IsClosed:
                ori = c.ClosedCurveOrientation(rg.Vector3d.ZAxis)
                if ori == rg.CurveOrientation.Clockwise:
                    c.Reverse()

            curves.append(c)
        else:
            msgs.append(
                "Input Crv {}: could not be converted to a curve.".format(i)
            )

    msgs.append("Valid input profiles: %d" % len(curves))

    R_value = R if R is not None else 0

    if len(curves) < 1:
        msgs.append("ERROR: at least 1 curve is required")

    elif D is None or WG is None or L is None:
        msgs.append("ERROR: D, WG or L is missing")

    elif D <= 0 or L <= 0 or WG <= 0 or WG >= D:
        msgs.append("ERROR: D > 0, L > 0 and 0 < WG < D are required")

    else:

        result = build_wall(curves, D, WG, L, R_value)

        if result is not None:

            AllCurves = [
                c.DuplicateCurve()
                for c in result
                if isinstance(c, rg.Curve) and c.IsValid
            ]

            msgs.append("Curves assigned to AllCurves: %d" % len(AllCurves))

            if len(AllCurves) != len(result):
                msgs.append("WARNING: some curves did not reach the output.")

            if AllCurves:
                msgs.append("OK: geometric output generated.")

except Exception:
    msgs.append("EXCEPTION:")
    msgs.append(traceback.format_exc())

Debug = "\n".join(msgs)