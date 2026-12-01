import math
import traceback
import Rhino.Geometry as rg

tol = 0.01
msgs = []
n_segs = []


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

    # Resolver referencias Guid de Rhino
    try:
        import Rhino
        import System

        if isinstance(c, System.Guid):
            obj = Rhino.RhinoDoc.ActiveDoc.Objects.FindId(c)

            if obj is not None and isinstance(obj.Geometry, rg.Curve):
                return obj.Geometry.DuplicateCurve()
    except:
        pass

    try:
        import rhinoscriptsyntax as rs
        curve = rs.coercecurve(c)

        if curve is not None:
            return curve.DuplicateCurve()
    except:
        pass

    return None


def sample_circle(center, plane, radius, start_angle, count):

    points = []

    for i in range(count):
        angle = start_angle + 2.0 * math.pi * i / count
        x = radius * math.cos(angle)
        y = radius * math.sin(angle)

        points.append(
            center + plane.XAxis * x + plane.YAxis * y
        )

    return points


def create_periodic_wave(points, plane, start_angle, count, cpd=0.15):

    segments = []

    for i in range(count):

        p0 = points[i]
        p3 = points[(i + 1) % count]

        angle0 = start_angle + 2.0 * math.pi * i / count
        angle1 = start_angle + 2.0 * math.pi * (i + 1) / count

        tangent0 = -plane.XAxis * math.sin(angle0) + plane.YAxis * math.cos(angle0)
        tangent1 = -plane.XAxis * math.sin(angle1) + plane.YAxis * math.cos(angle1)

        tangent0.Unitize()
        tangent1.Unitize()

        handle = p0.DistanceTo(p3) * cpd

        p1 = p0 + tangent0 * handle
        p2 = p3 - tangent1 * handle

        bezier = rg.BezierCurve([p0, p1, p2, p3])

        if bezier is not None:
            segments.append(bezier.ToNurbsCurve())

    if not segments:
        return None

    joined = rg.Curve.JoinCurves(segments, tol)

    if not joined or len(joined) == 0:
        return None

    if len(joined) > 1:
        msgs.append(
            "WARNING: JoinCurves returned %d pieces for the wave" % len(joined)
        )

    c = joined[0]

    if not c.IsClosed:
        msgs.append("WARNING: circular wave did not close")

    return c


def weave(pts1, pts2):

    a, b = [], []

    for i in range(min(len(pts1), len(pts2))):

        if i % 2 == 0:
            a.append(pts1[i])
            b.append(pts2[i])
        else:
            a.append(pts2[i])
            b.append(pts1[i])

    return a, b


def waves_circle(crv, o1, o2, s, cpd):

    circ_tol = max(tol, 1e-4 * crv.GetLength())

    ok, circle = crv.TryGetCircle(circ_tol)

    if not ok:
        msgs.append(
            "WARNING: closed curve not recognized as a circle, "
            "falling back to waves_open"
        )
        return None

    center = circle.Center
    cplane = circle.Plane

    radius1 = o1.PointAtStart.DistanceTo(center)
    radius2 = o2.PointAtStart.DistanceTo(center)

    avg_len = (o1.GetLength() + o2.GetLength()) / 2.0

    n_seg = max(4, int(round(avg_len / (2.0 * s))) * 2)

    n_segs.append(n_seg)

    sv = crv.PointAtStart - center

    start_angle = math.atan2(
        sv * cplane.YAxis,
        sv * cplane.XAxis
    )

    pts1 = sample_circle(center, cplane, radius1, start_angle, n_seg)
    pts2 = sample_circle(center, cplane, radius2, start_angle, n_seg)

    p1, p2 = weave(pts1, pts2)

    c1 = create_periodic_wave(p1, cplane, start_angle, n_seg, cpd)
    c2 = create_periodic_wave(p2, cplane, start_angle, n_seg, cpd)

    if c1 is None or c2 is None:
        return None

    return c1, c2


def waves_open(crv, o1, o2, s):

    closed = crv.IsClosed and o1.IsClosed and o2.IsClosed

    n_seg = max(1, int(round(crv.GetLength() / s)))

    # En curvas cerradas el número de segmentos tiene que ser par
    # para que el tejido alternado cierre.
    if closed:
        n_seg = max(2, n_seg)
        if n_seg % 2:
            n_seg += 1

    n_segs.append(n_seg)

    params1 = o1.DivideByCount(n_seg, True)
    params2 = o2.DivideByCount(n_seg, True)

    if params1 is None or params2 is None:
        return None

    pts1 = [o1.PointAt(t) for t in params1]
    pts2 = [o2.PointAt(t) for t in params2]

    if closed:
        # Quitar el punto repetido al final, si existe.
        if pts1[0].DistanceTo(pts1[-1]) < tol:
            pts1 = pts1[:-1]
        if pts2[0].DistanceTo(pts2[-1]) < tol:
            pts2 = pts2[:-1]

    p1, p2 = weave(pts1, pts2)

    if len(p1) < 2:
        return None

    if closed:
        c1 = rg.Curve.CreateInterpolatedCurve(
            p1, 3, rg.CurveKnotStyle.ChordPeriodic
        )
        c2 = rg.Curve.CreateInterpolatedCurve(
            p2, 3, rg.CurveKnotStyle.ChordPeriodic
        )
    else:
        c1 = rg.Curve.CreateInterpolatedCurve(p1, 3)
        c2 = rg.Curve.CreateInterpolatedCurve(p2, 3)

    if c1 is None or c2 is None:
        return None

    return c1, c2


def bead_curves(crv, D, s, cpd):

    ok, plane = crv.TryGetPlane(tol)

    if not ok:
        plane = rg.Plane.WorldXY
    elif crv.IsClosed and plane.Normal.Z < 0:
        plane.Flip()

    off1 = crv.Offset(
        plane, D, tol,
        rg.CurveOffsetCornerStyle.Sharp
    )

    off2 = crv.Offset(
        plane, -D, tol,
        rg.CurveOffsetCornerStyle.Sharp
    )

    if off1 and len(off1) > 1:
        msgs.append("WARNING: offset +D returned %d curves" % len(off1))
    if off2 and len(off2) > 1:
        msgs.append("WARNING: offset -D returned %d curves" % len(off2))

    o1 = off1[0] if off1 else None
    o2 = off2[0] if off2 else None

    if o1 is None or o2 is None or s <= 0:
        return None

    if crv.IsClosed and (not o1.IsClosed or not o2.IsClosed):
        msgs.append(
            "WARNING: open offset on a closed curve "
            "(D=%s may be too large)" % D
        )

    waves = None

    if crv.IsClosed and cpd is not None:
        waves = waves_circle(crv, o1, o2, s, cpd)

    if waves is None:
        waves = waves_open(crv, o1, o2, s)

    if waves is None:
        return None

    return [o1, o2, waves[0], waves[1]]


# =========================================================
# CONSTRUCCIÓN DEL MURO / DOMO
# =========================================================

def build_wall(curves, D, S, cpd):

    if len(curves) == 1:
        msgs.append("Single level: output for WallSlicer")

    curves = sorted(
        curves,
        key=lambda c: c.GetBoundingBox(True).Min.Z
    )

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

    levels = []

    for i, c in enumerate(curves):

        adjusted_s = S * lengths[i] / avg

        w = bead_curves(c, D, adjusted_s, cpd)

        if w is None:
            msgs.append(
                "ERROR: failed to generate level %d" % i
            )
            return None

        levels.append(w)

    if len(set(n_segs)) > 1:
        msgs.append(
            "WARNING: different number of segments per level: %s" % n_segs
        )

    # Aplanar nivel por nivel, conservando el orden original.
    all_curves = []

    for level in levels:

        for crv in level:

            duplicated = crv.DuplicateCurve()

            if duplicated is not None and duplicated.IsValid:
                all_curves.append(duplicated)
            else:
                msgs.append("WARNING: a curve could not be duplicated.")

    msgs.append("Levels generated: %d" % len(levels))
    msgs.append("Geometric curves generated: %d" % len(all_curves))

    return all_curves


# =========================================================
# EJECUCIÓN
# =========================================================

AllCurves = []
Debug = ""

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

    if len(curves) < 1:

        msgs.append("ERROR: at least 1 curve is required")

    elif D is None or S is None or D <= 0 or S <= 0:

        msgs.append("ERROR: D and S must be greater than 0")

    else:

        cpd_value = CPD if CPD is not None and CPD > 0 else None

        result = build_wall(curves, D, S, cpd_value)

        if result is not None:

            # Entregar exclusivamente geometría Curve.
            AllCurves = [
                c.DuplicateCurve()
                for c in result
                if isinstance(c, rg.Curve) and c.IsValid
            ]

            msgs.append(
                "Curves assigned to AllCurves: %d" % len(AllCurves)
            )

            if len(AllCurves) != len(result):
                msgs.append(
                    "WARNING: some curves did not reach the output."
                )

            if AllCurves:
                msgs.append("OK: geometric output generated.")

except Exception:

    msgs.append("EXCEPTION:")
    msgs.append(traceback.format_exc())

Debug = "\n".join(msgs)