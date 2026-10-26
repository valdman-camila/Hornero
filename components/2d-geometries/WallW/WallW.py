import Rhino.Geometry as rg
import ghpythonlib.components as ghcomp
import rhinoscriptsyntax as rs

tol = 0.01
AllCurves = []

if Crv is not None and D is not None and S is not None:

    # 1. Limpieza de Guid por seguridad
    try:
        import System
        if isinstance(Crv, System.Guid):
            Crv = rs.coercecurve(Crv)
    except (NameError, ImportError):
        pass

    # 2. Obtener plano de la curva
    success, plane = Crv.TryGetPlane(tol)
    if not success:
        plane = rg.Plane.WorldXY
        success = True

    if success:
        # =========================================
        # 3. GENERAR LOS OFFSETS (Cordones Principales)
        # =========================================
        off1 = Crv.Offset(plane, D, tol, rg.CurveOffsetCornerStyle.Sharp)
        off2 = Crv.Offset(plane, -D, tol, rg.CurveOffsetCornerStyle.Sharp)

        temp_offsets = []
        if off1: temp_offsets.extend(off1)
        if off2: temp_offsets.extend(off2)

        # Agregamos los offsets principales a la lista final de salida
        AllCurves.extend(temp_offsets)

        # =========================================
        # 4. CALCULAR N Y DIVIDIR PARA LAS ONDAS
        # =========================================
        if S > 0 and len(temp_offsets) >= 2:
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

            # =========================================
            # 5. WEAVE / DISPATCH DE PUNTOS
            # =========================================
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

                # =========================================
                # 6. CURVAS INTERPOLADAS (Ondas interiores)
                # =========================================
                if len(curve1_pts) > 1:
                    c1 = rg.Curve.CreateInterpolatedCurve(curve1_pts, 3)
                    if c1 is not None:
                        AllCurves.append(c1)

                if len(curve2_pts) > 1:
                    c2 = rg.Curve.CreateInterpolatedCurve(curve2_pts, 3)
                    if c2 is not None:
                        AllCurves.append(c2)