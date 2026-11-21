import Rhino.Geometry as rg
import rhinoscriptsyntax as rs
import math

tol = 0.01
AllCurves = []
SamplePoints = []


# --------------------------------------------------
# 1. Validad entradas y convertir GUID
# --------------------------------------------------

if (Crv is not None and D is not None and WG is not None
        and L is not None and R is not None):

    try:
        import System
        if isinstance(Crv, System.Guid):
            Crv = rs.coercecurve(Crv)
    except (NameError, ImportError):
        pass

    if Crv is not None and D > 0 and 0 < WG < D and L > 0:

        # --------------------------------------------------
        # 2. Obtener plano de la curva original
        # --------------------------------------------------

        success, plane = Crv.TryGetPlane(tol)

        if not success:
            plane = rg.Plane.WorldXY

        # --------------------------------------------------
        # 3. Generar los dos offsets exteriores
        # --------------------------------------------------

        outer1 = Crv.Offset(
            plane, D, tol,
            rg.CurveOffsetCornerStyle.Sharp
        )

        outer2 = Crv.Offset(
            plane, -D, tol,
            rg.CurveOffsetCornerStyle.Sharp
        )

        if outer1 and outer2 and len(outer1) == 1 and len(outer2) == 1:

            outer_a = outer1[0]
            outer_b = outer2[0]

            AllCurves.extend([outer_a, outer_b])

            # --------------------------------------------------
            # 4. Generar guias interiores auxiliares
            # --------------------------------------------------

            D_int = D - WG

            inner1 = Crv.Offset(
                plane, D_int, tol,
                rg.CurveOffsetCornerStyle.Sharp
            )

            inner2 = Crv.Offset(
                plane, -D_int, tol,
                rg.CurveOffsetCornerStyle.Sharp
            )

            if inner1 and inner2 and len(inner1) == 1 and len(inner2) == 1:

                guide_a = inner1[0]
                guide_b = inner2[0]

                # --------------------------------------------------
                # 5. Alinear orientacion de las guias
                # --------------------------------------------------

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

                guide_a = orient_like(guide_a, Crv)
                guide_b = orient_like(guide_b, Crv)

                # --------------------------------------------------
                # 6.  Obtener distancia recorrida
                # --------------------------------------------------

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

                # --------------------------------------------------
                # 7. Buscar conexion perpendicular
                # --------------------------------------------------

                def perpendicular_connection(source, target, t, plane):

                    p = source.PointAt(t)
                    tangent = source.TangentAt(t)

                    normal = rg.Vector3d.CrossProduct(
                        plane.Normal, tangent
                    )

                    if not normal.Unitize():
                        return None

                    bbox_a = source.GetBoundingBox(True)
                    bbox_b = target.GetBoundingBox(True)

                    span = max(
                        bbox_a.Diagonal.Length,
                        bbox_b.Diagonal.Length
                    ) * 2.0

                    line = rg.LineCurve(
                        p - normal * span,
                        p + normal * span
                    )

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

                    connector = rg.LineCurve(
                        p, best_event.PointB
                    )

                    return connector, best_event.ParameterB

                # --------------------------------------------------
                # 8. Construir Zigzag para circulos
                # --------------------------------------------------

                def build_circular_zigzag(
                        curve_a, curve_b, base_circle,
                        reference, L, R):

                    center = base_circle.Center
                    circle_plane = base_circle.Plane

                    # Radios de las dos guias interiores
                    radius_a = curve_a.PointAtStart.DistanceTo(center)
                    radius_b = curve_b.PointAtStart.DistanceTo(center)

                    if radius_a <= tol or radius_b <= tol:
                        return None

                    # Radio promedio para calcular la cantidad
                    # uniforme de avances.
                    average_radius = (radius_a + radius_b) / 2.0

                    # Cantidad de avances sobre cada guia.
                    # Cada guia recorre la mitad de la circunferencia.
                    n_advances = max(
                        2,
                        int(round(math.pi * average_radius / L))
                    )

                    # Incremento angular comun para ambas guias.
                    angle_step = math.pi / n_advances

                    # Determinar angulo inicial.
                    start_vector = reference.PointAtStart - center

                    start_x = start_vector * circle_plane.XAxis
                    start_y = start_vector * circle_plane.YAxis

                    start_angle = math.atan2(start_y, start_x)

                    # Determinar el sentido de recorrido de la curva.
                    expected_tangent = (
                        -circle_plane.XAxis * math.sin(start_angle)
                        + circle_plane.YAxis * math.cos(start_angle)
                    )

                    reference_tangent = reference.TangentAt(
                        reference.Domain.T0
                    )

                    direction = 1.0

                    if expected_tangent * reference_tangent < 0:
                        direction = -1.0

                    # ----------------------------------------------
                    # Funcion para obtener puntos sobre cada guia
                    # ----------------------------------------------

                    def circle_point(radius, angle):

                        return (
                            center
                            + circle_plane.XAxis * (radius * math.cos(angle))
                            + circle_plane.YAxis * (radius * math.sin(angle))
                        )

                    # ----------------------------------------------
                    # Construir segmentos del zigzag
                    # ----------------------------------------------

                    segments = []

                    total_steps = 2 * n_advances

                    for i in range(total_steps):

                        angle0 = (
                            start_angle
                            + direction * angle_step * i
                        )

                        angle1 = (
                            start_angle
                            + direction * angle_step * (i + 1)
                        )

                        angle_mid = (angle0 + angle1) / 2.0

                        # Alternar entre las dos guias.
                        if i % 2 == 0:

                            current_radius = radius_a
                            target_radius = radius_b

                        else:

                            current_radius = radius_b
                            target_radius = radius_a

                        # Puntos inicial, medio y final del arco.
                        p0 = circle_point(current_radius, angle0)
                        pm = circle_point(current_radius, angle_mid)

                        # En el ultimo paso usamos exactamente el punto inicial para cerrar el recorrido.
                        if i == total_steps - 1:
                            angle1 = start_angle

                        p1 = circle_point(current_radius, angle1)

                        # Crear arco circular longitudinal.
                        arc = rg.Arc(p0, pm, p1)

                        if not arc.IsValid:
                            return None

                        arc_curve = rg.ArcCurve(arc)
                        segments.append(arc_curve)

                        # Conexion radial hacia la otra guia.
                        connector_start = p1

                        connector_end = circle_point(
                            target_radius, angle1
                        )

                        connector = rg.LineCurve(
                            connector_start,
                            connector_end
                        )

                        segments.append(connector)

                    # ----------------------------------------------
                    # Unir todos los segmentos
                    # ----------------------------------------------

                    joined = rg.Curve.JoinCurves(segments, tol)

                    if not joined or len(joined) != 1:
                        return None

                    path = joined[0]

                    # Comprobar y corregir posibles pequeñas
                    # diferencias numericas en el cierre.
                    if not path.IsClosed:

                        gap = path.PointAtStart.DistanceTo(
                            path.PointAtEnd
                        )

                        if gap <= tol * 10.0:
                            path.MakeClosed(tol)

                    if not path.IsClosed:
                        return None

                    # ----------------------------------------------
                    # Redondear esquinas con R
                    # ----------------------------------------------

                    if R > 0:

                        rounded = rg.Curve.CreateFilletCornersCurve(
                            path,
                            R,
                            tol,
                            math.radians(1.0)
                        )

                        if rounded is not None and rounded.IsClosed:
                            return rounded

                    return path

                # --------------------------------------------------
                # 9. Construir Zigzag para curvas abiertas
                # --------------------------------------------------

                def build_zigzag(curve_a, curve_b, L, start_on_a, plane):

                    segments = []

                    current = curve_a if start_on_a else curve_b
                    target = curve_b if start_on_a else curve_a

                    current_distance = 0.0

                    while current_distance < current.GetLength() - tol:

                        total_length = current.GetLength()

                        next_distance = min(
                            current_distance + L,
                            total_length
                        )

                        t_start = parameter_at_length(
                            current, current_distance
                        )

                        t_end = parameter_at_length(
                            current, next_distance
                        )

                        if t_start is None or t_end is None:
                            return None

                        # Tramo longitudinal sobre el offset actual.
                        longitudinal = current.Trim(t_start, t_end)

                        if longitudinal is not None:
                            segments.append(longitudinal)

                        # Si llegamos al final, terminamos.
                        if next_distance >= total_length - tol:
                            break

                        # Conexion perpendicular con la otra guia.
                        result = perpendicular_connection(
                            current, target, t_end, plane
                        )

                        if result is None:
                            return None

                        connector, target_parameter = result
                        segments.append(connector)

                        # Cambiar de guia y continuar desde
                        # el punto de interseccion.
                        target_distance = target.GetLength(
                            rg.Interval(
                                target.Domain.T0,
                                target_parameter
                            )
                        )

                        current_distance = target_distance

                        previous = current
                        current = target
                        target = previous

                    # Unir los segmentos.
                    joined = rg.Curve.JoinCurves(segments, tol)

                    if not joined or len(joined) != 1:
                        return None

                    path = joined[0]

                    # Redondear esquinas.
                    if R > 0:

                        rounded = rg.Curve.CreateFilletCornersCurve(
                            path,
                            R,
                            tol,
                            math.radians(1.0)
                        )

                        if rounded is not None:
                            return rounded

                    return path

                # --------------------------------------------------
                # 10. Construir el cordon interior
                # --------------------------------------------------

                circle_success = False
                base_circle = None

                if Crv.IsClosed:
                    circle_success, base_circle = Crv.TryGetCircle(tol)

                if circle_success:

                    # Nueva rama para circulos.
                    zigzag = build_circular_zigzag(
                        guide_a,
                        guide_b,
                        base_circle,
                        Crv,
                        L,
                        R
                    )

                else:

                    # Rama original para curvas abiertas
                    # y curvas cerradas que no sean circulos.
                    zigzag = build_zigzag(
                        guide_a,
                        guide_b,
                        L,
                        True,
                        plane
                    )

                if zigzag is not None:
                    AllCurves.append(zigzag)
