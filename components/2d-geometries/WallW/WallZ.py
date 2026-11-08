import Rhino.Geometry as rg
import rhinoscriptsyntax as rs
import math

tol = 0.01
AllCurves = []
SamplePoints = []

# --------------------------------------------------
# 1. Validar entradas y convertir GUID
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

            # Solo estos dos offsets se incorporan al resultado.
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
                # 6. Obtener parametro a una distancia recorrida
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

                    # Direccion perpendicular a la tangente,
                    # dentro del plano de trabajo.
                    normal = rg.Vector3d.CrossProduct(
                        plane.Normal, tangent
                    )

                    if not normal.Unitize():
                        return None

                    # Linea suficientemente larga para atravesar
                    # el espacio entre las dos guias.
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

                    # Elegir la interseccion mas cercana al punto inicial.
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
                # 8. Construir una unica curva zigzag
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

                    # --------------------------------------------------
                    # 9. Unir los segmentos
                    # --------------------------------------------------

                    joined = rg.Curve.JoinCurves(segments, tol)

                    if not joined or len(joined) != 1:
                        return None

                    path = joined[0]

                    # --------------------------------------------------
                    # 10. Redondear esquinas
                    # --------------------------------------------------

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
                # 11. Construir el cordon interior
                # --------------------------------------------------

                zigzag = build_zigzag(
                    guide_a,
                    guide_b,
                    L,
                    True,
                    plane
                )

                if zigzag is not None:
                    AllCurves.append(zigzag)
