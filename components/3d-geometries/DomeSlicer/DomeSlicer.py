import math
import traceback
import Rhino.Geometry as rg

tol = 0.01
msgs = []

# =========================================================
# RECIBIR CURVAS
# =========================================================

def clean_curve_list(data):
    result = []

    if data is None:
        return result

    try:
        items = list(data)
    except:
        items = [data]

    for i, item in enumerate(items):
        if item is None:
            continue

        if isinstance(item, rg.Curve):
            if item.IsValid:
                result.append(item)
            else:
                msgs.append("Curva {} inválida.".format(i))

        elif hasattr(item, "Value"):
            geometry = item.Value

            if isinstance(geometry, rg.Curve) and geometry.IsValid:
                result.append(geometry)
            else:
                msgs.append(
                    "Elemento {}: Value no contiene una curva válida.".format(i)
                )
        else:
            msgs.append(
                "Elemento {}: tipo recibido {}.".format(
                    i, type(item).__name__
                )
            )

    msgs.append("Curvas válidas recibidas: {}".format(len(result)))
    return result


# =========================================================
# AGRUPAR CURVAS POR NIVEL Z
# =========================================================
# Se agrupa en el ORDEN DE LLEGADA (con tolerancia) y recién después
# se ordenan los NIVELES por Z. Dentro de cada nivel se conserva el
# orden original [offset+, offset-, onda1, onda2] que entrega WallW.

def group_levels(curves):
    levels = []
    level_z = []

    for crv in curves:
        z = crv.GetBoundingBox(True).Min.Z
        found = False

        for i, reference_z in enumerate(level_z):
            if abs(z - reference_z) <= tol:
                levels[i].append(crv)
                found = True
                break

        if not found:
            levels.append([crv])
            level_z.append(z)

    order = sorted(range(len(levels)), key=lambda i: level_z[i])
    levels = [levels[i] for i in order]
    level_z = [level_z[i] for i in order]

    return levels, level_z


# =========================================================
# CONSTRUIR LOFTS
# =========================================================

def build_breps(levels):
    breps = []

    if not levels:
        msgs.append("ERROR: No se encontraron niveles.")
        return breps

    for i, level in enumerate(levels):
        msgs.append("Nivel {}: {} curvas".format(i, len(level)))

    # Todos los niveles deben tener la misma cantidad de curvas.
    counts = sorted(set(len(level) for level in levels))
    if len(counts) != 1:
        raise ValueError(
            "Los niveles tienen distinta cantidad de curvas: {}. "
            "Cada nivel debe traer las mismas curvas de WallW.".format(counts)
        )

    # Reunir las curvas correspondientes de cada nivel.
    for j, crv_list in enumerate(zip(*levels)):
        loft_curves = list(crv_list)

        if len(loft_curves) < 2:
            msgs.append(
                "Familia {}: insuficientes curvas para loft.".format(j)
            )
            continue

        # Control: largo de la curva de la familia en el primer y en
        # el último nivel. Si el orden de WallW se conserva, la familia
        # 2 y 3 (ondas) son claramente más largas que la 0 y 1.
        msgs.append(
            "Familia {}: largo primer nivel {:.1f} | último nivel {:.1f}".format(
                j,
                loft_curves[0].GetLength(),
                loft_curves[-1].GetLength()
            )
        )

        lofts = rg.Brep.CreateFromLoft(
            loft_curves,
            rg.Point3d.Unset,
            rg.Point3d.Unset,
            rg.LoftType.Normal,
            False
        )

        if lofts and len(lofts) > 0 and lofts[0] is not None:
            breps.append(lofts[0])
            msgs.append("Loft {} creado.".format(j))
        else:
            msgs.append("ERROR: No se pudo crear loft {}.".format(j))

    return breps


# =========================================================
# CORTAR BREPS EN CAPAS
# =========================================================

def slice_wall(breps, layer_height):
    contours = []

    for i, brep in enumerate(breps):
        if brep is None or not brep.IsValid:
            msgs.append("Brep {} inválido.".format(i))
            continue

        bb = brep.GetBoundingBox(True)

        # CORRECCION: la primera capa queda una altura de capa por
        # encima de la base (el nozzle no toca el piso). El 1e-6
        # absorbe el ruido numerico: una base en 0 y una en 1e-13
        # dan el mismo z0. Antes se usaba ceil(), que daba 0 o
        # layer_height segun ese ruido.
        z0 = (math.floor(bb.Min.Z / layer_height + 1e-6) + 1) * layer_height
        msgs.append("Brep {}: base Z={:.6f} -> primera capa z0={:.3f}".format(
            i, bb.Min.Z, z0))

        start = rg.Point3d(0, 0, z0)
        end = rg.Point3d(0, 0, bb.Max.Z)

        curves = rg.Brep.CreateContourCurves(
            brep,
            start,
            end,
            layer_height
        )

        if curves is None:
            curves = []

        valid_curves = [
            c for c in curves
            if c is not None and c.IsValid
        ]

        valid_curves.sort(
            key=lambda c: c.GetBoundingBox(True).Min.Z
        )

        contours.append(valid_curves)
        msgs.append("Brep {}: {} contornos.".format(i, len(valid_curves)))

    if not contours:
        msgs.append("ERROR: No se generaron contornos.")
        return []

    # Si los lofts no dieron la misma cantidad de contornos, se
    # recorta a la menor cantidad pero se avisa, porque las capas
    # finales quedan truncadas.
    counts = sorted(set(len(c) for c in contours))
    if len(counts) != 1:
        msgs.append(
            "AVISO: los lofts dieron distinta cantidad de contornos: {}. "
            "Se usa el mínimo.".format(counts)
        )

    n_layers = min(len(c) for c in contours)

    result = []
    for k in range(n_layers):
        for j in range(len(contours)):
            result.append(contours[j][k])

    msgs.append("Total de capas: {}".format(n_layers))
    msgs.append("Total de curvas: {}".format(len(result)))

    return result


# =========================================================
# EJECUCIÓN
# =========================================================

Layers = []
log = ""

try:
    if LayerHeight is None or LayerHeight <= 0:
        raise ValueError("LayerHeight debe ser mayor que cero.")

    msgs.append("LayerHeight recibido: {}".format(LayerHeight))

    curves = clean_curve_list(AllCurves)
    msgs.append("Curvas recibidas: {}".format(len(curves)))

    if not curves:
        raise ValueError("AllCurves no contiene curvas válidas.")

    # 1. Agrupar por nivel Z (conserva el orden dentro de cada nivel)
    levels, level_z = group_levels(curves)
    msgs.append("Niveles encontrados: {}".format(len(levels)))

    # 2. Crear lofts
    breps = build_breps(levels)
    msgs.append("Lofts generados: {}".format(len(breps)))

    if not breps:
        raise ValueError("No se pudieron generar los lofts.")

    # 3. Cortar en capas
    Layers = slice_wall(breps, LayerHeight)

except Exception as e:
    msgs.append("ERROR: {}".format(str(e)))
    msgs.append(traceback.format_exc())
    Layers = []

log = "\n".join(msgs)