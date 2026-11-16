import Rhino.Geometry as rg
import ghpythonlib.components as ghcomp
import rhinoscriptsyntax as rs
import math

tol = 0.01
AllCurves = []


# =========================================================
# FUNCIONES AUXILIARES 
# =========================================================

def sample_circle(center, plane, radius, start_angle, count):
    points = []

    for i in range(count):
        angle = start_angle + 2.0 * math.pi * i / count

        x = radius * math.cos(angle)
        y = radius * math.sin(angle)

        point = center + plane.XAxis * x + plane.YAxis * y
        points.append(point)

    return points


def create_periodic_wave(points, plane, start_angle, count,
                         CPD=0.15):

    segments = []

    for i in range(count):
        p0 = points[i]
        p3 = points[(i + 1) % count]

        # Angulos de los extremos 
        angle0 = start_angle + 2.0 * math.pi * i / count
        angle1 = start_angle + 2.0 * math.pi * (i + 1) / count

        # Tangentes 
        tangent0 = (
            -plane.XAxis * math.sin(angle0)
            + plane.YAxis * math.cos(angle0)
        )

        tangent1 = (
            -plane.XAxis * math.sin(angle1)
            + plane.YAxis * math.cos(angle1)
        )

        tangent0.Unitize()
        tangent1.Unitize()

        # Determinamos que tanto se alejan los puntos P1 y P2 de los extremos (Bezier)
        chord_length = p0.DistanceTo(p3)
        handle = chord_length * CPD

        p1 = p0 + tangent0 * handle
        p2 = p3 - tangent1 * handle

        bezier = rg.BezierCurve([p0, p1, p2, p3])

        if bezier is not None:
            segments.append(bezier.ToNurbsCurve())

    if not segments:
        return None

    joined = rg.Curve.JoinCurves(segments, tol)

    if joined and len(joined) > 0:
        return joined[0]

    return None


# =========================================================
# FUNCION PRINCIPAL
# =========================================================

if Crv is not None and D is not None and S is not None:

    # 1. Limpieza de Guid por seguridad
    try:
        import System
        if isinstance(Crv, System.Guid):
            Crv = rs.coercecurve(Crv)
    except (NameError, ImportError):
        pass

    # 2. Obtiene plano de la curva
    success, plane = Crv.TryGetPlane(tol)

    if not success:
        plane = rg.Plane.WorldXY
        success = True

    if success:

        # =========================================
        # 3. GENERAR OFFSETS
        # =========================================

        off1 = Crv.Offset(
            plane, D, tol,
            rg.CurveOffsetCornerStyle.Sharp
        )

        off2 = Crv.Offset(
            plane, -D, tol,
            rg.CurveOffsetCornerStyle.Sharp
        )

        temp_offsets = []

        if off1:
            temp_offsets.extend(off1)

        if off2:
            temp_offsets.extend(off2)

        AllCurves.extend(temp_offsets)

        # =========================================
        # 4. PROCESAR OFFSETS
        # =========================================

        if S > 0 and len(temp_offsets) >= 2:

            # =====================================
            # CASO 1: CURVA CIRCULAR CERRADA
            # =====================================

            if Crv.IsClosed and CPD is not None:

                circle_success, circle = Crv.TryGetCircle(tol)

                if circle_success:

                    center = circle.Center
                    circle_plane = circle.Plane

                    radius1 = temp_offsets[0].PointAtStart.DistanceTo(center)
                    radius2 = temp_offsets[1].PointAtStart.DistanceTo(center)

                    length1 = temp_offsets[0].GetLength()
                    length2 = temp_offsets[1].GetLength()

                    # Cantidad par de divisiones
                    average_length = (length1 + length2) / 2.0

                    n_seg = max(
                        4,
                        int(round(average_length / (2.0 * S))) * 2
                    )

                    # Angulo inicial de la curva original
                    start_vector = Crv.PointAtStart - center

                    start_x = start_vector * circle_plane.XAxis
                    start_y = start_vector * circle_plane.YAxis

                    start_angle = math.atan2(start_y, start_x)

                    # Distribucion de puntos sobre ambos offsets
                    pts1 = sample_circle(
                        center, circle_plane,
                        radius1, start_angle, n_seg
                    )

                    pts2 = sample_circle(
                        center, circle_plane,
                        radius2, start_angle, n_seg
                    )

                    # Weave / Dispatch ciclico
                    curve1_pts = []
                    curve2_pts = []

                    for i in range(n_seg):

                        if i % 2 == 0:
                            curve1_pts.append(pts1[i])
                            curve2_pts.append(pts2[i])

                        else:
                            curve1_pts.append(pts2[i])
                            curve2_pts.append(pts1[i])

                    # Generar ondas mediante segmentos Bezier
                    c1 = create_periodic_wave(
                        curve1_pts,
                        circle_plane,
                        start_angle,
                        n_seg,
                        CPD
                    )

                    c2 = create_periodic_wave(
                        curve2_pts,
                        circle_plane,
                        start_angle,
                        n_seg,
                        CPD
                    )

                    if c1 is not None:
                        AllCurves.append(c1)

                    if c2 is not None:
                        AllCurves.append(c2)

            # =====================================
            # CURVA ABIERTA
            # =====================================

            else:

                R = Crv.GetLength() / S
                n_seg = int(round(R))
                n_seg = max(1, n_seg)

                params1 = temp_offsets[0].DivideByCount(n_seg, True)
                params2 = temp_offsets[1].DivideByCount(n_seg, True)

                pts1 = []
                pts2 = []

                if params1:
                    for t in params1:
                        pts1.append(temp_offsets[0].PointAt(t))

                if params2:
                    for t in params2:
                        pts2.append(temp_offsets[1].PointAt(t))

                # =================================
                # WEAVE / DISPATCH DE PUNTOS
                # =================================

                if pts1 and pts2:

                    curve1_pts = []
                    curve2_pts = []

                    n = min(len(pts1), len(pts2))

                    for i in range(n):

                        if i % 2 == 0:
                            curve1_pts.append(pts1[i])
                            curve2_pts.append(pts2[i])

                        else:
                            curve1_pts.append(pts2[i])
                            curve2_pts.append(pts1[i])

                    # =================================
                    # CURVAS INTERPOLADAS
                    # =================================

                    if len(curve1_pts) > 1:
                        c1 = rg.Curve.CreateInterpolatedCurve(
                            curve1_pts, 3
                        )

                        if c1 is not None:
                            AllCurves.append(c1)

                    if len(curve2_pts) > 1:
                        c2 = rg.Curve.CreateInterpolatedCurve(
                            curve2_pts, 3
                        )

                        if c2 is not None:
                            AllCurves.append(c2)
