"""
COMPONENTE 3: Discretize
==========================================================================
PROPOSITO
Toma las curvas de corte generadas por el componente 2 (Slicer) - que
vienen como una lista PLANA de curvas de todas las alturas mezcladas - y:

  1. Las agrupa por capa, usando la coordenada Z de cada curva (cada
     curva de corte es horizontal y plana, entonces todos sus puntos
     comparten la misma altura Z).
  2. Ordena esas capas de abajo hacia arriba.
  3. Discretiza cada curva en una polilinea (usando Tolerance, MinEdge,
     MaxEdge, igual que haria el componente nativo "ToPoly") y junta
     todos los puntos en una unica lista plana, respetando el orden:
     capa por capa (de abajo hacia arriba) y, dentro de cada capa, en el
     orden en que llegan las curvas (offset+ -> offset- -> onda1 -> onda2).
  4. Para cada punto, registra en listas paralelas:
       - a que capa pertenece (LayerNumber)
       - si el tramo que LLEGA a ese punto imprime o no (PrintFlag)

REGLA DE PrintFlag
  - El PRIMER punto de cada curva tiene PrintFlag = False: la boquilla
    llega ahi saltando desde el final de la curva anterior (o desde la
    capa anterior), y ese salto NO debe depositar material.
  - Todos los demas puntos de la curva tienen PrintFlag = True: el tramo
    que los conecta con el punto anterior es parte de la curva, y si se
    imprime.

NOTA TECNICA IMPORTANTE
Las salidas son LISTAS PLANAS en paralelo (mismo largo, mismo orden),
no listas anidadas ni arboles, porque se confirmo que pasar estructuras
anidadas entre componentes Python separados (CPython3, Rhino 8) no es
confiable: la informacion se pierde sin tirar error.

Para que 'FlatPoints' se vea en Rhino y cruce bien al siguiente
componente, hay que declarar su Type Hint como Point3d (clic derecho
sobre el nombre del output -> Type Hint -> Point3d).

INPUTS
  Layers    - lista de curvas (List Access), output del componente 2
  Tolerance - distancia maxima entre la curva original y la polilinea
  MinEdge   - largo minimo entre puntos consecutivos de la polilinea
  MaxEdge   - largo maximo entre puntos consecutivos de la polilinea

OUTPUTS
  FlatPoints  - lista plana de Point3d, todos los puntos en orden
  LayerNumber - lista plana de enteros (empieza en 1): capa de cada punto
  PrintFlag   - lista plana de booleanos: True = el tramo que llega a ese
                punto imprime, False = es un salto sin imprimir
  Debug       - texto con contadores de control
==========================================================================
"""

import Rhino.Geometry as rg
import rhinoscriptsyntax as rs
import System
import math

Debug = ""
FlatPoints = []   # todos los puntos, en orden de recorrido
LayerNumber = []  # capa de cada punto (1, 1, 1, ..., 2, 2, ...)
PrintFlag = []    # True = imprime al llegar a este punto, False = salto


def parse_curves(input_data):
    """Normaliza el input a una lista de curvas de Rhino, convirtiendo
    Guids a Curve si hace falta (por si Grasshopper pasa referencias en
    vez de geometria directa)."""
    if input_data is None:
        return []
    if isinstance(input_data, (System.Guid, rg.Curve)):
        items = [input_data]
    else:
        items = input_data

    clean_curves = []
    for item in items:
        if item is not None:
            if isinstance(item, System.Guid):
                crv = rs.coercecurve(item)
            else:
                crv = item
            if crv is not None and isinstance(crv, rg.Curve):
                clean_curves.append(crv)
    return clean_curves


if Layers is not None and Tolerance is not None and MinEdge is not None and MaxEdge is not None:

    curves_list = parse_curves(Layers)
    angle_tol = math.radians(5)
    z_round = 3  # decimales para agrupar por Z sin problemas de precision flotante

    # 1. Agrupar las curvas por altura Z real (no por orden de llegada,
    #    que no esta garantizado despues de pasar por varios componentes)
    groups = {}  # z_redondeada -> lista de curvas de esa capa
    for crv in curves_list:
        if crv is None:
            continue
        z = round(crv.PointAtStart.Z, z_round)
        groups.setdefault(z, []).append(crv)

    # 2. Ordenar las alturas de abajo hacia arriba
    sorted_z = sorted(groups.keys())

    # 3 y 4. Discretizar cada curva y registrar capa + si imprime
    jumps = 0  # cantidad de saltos sin imprimir (para el Debug)
    for layer_idx, z in enumerate(sorted_z):
        layer_num = layer_idx + 1  # numeracion legible: la primera capa es la 1

        for crv in groups[z]:
            poly = crv.ToPolyline(Tolerance, angle_tol, MinEdge, MaxEdge)
            if poly is None:
                continue
            pline = poly.TryGetPolyline()[1]
            if pline is None:
                continue

            for i, pt in enumerate(pline):
                FlatPoints.append(pt)
                LayerNumber.append(layer_num)
                # Primer punto de la curva -> se llega saltando (no imprime)
                # Resto de los puntos -> se llega recorriendo la curva (imprime)
                is_first_of_curve = (i == 0)
                PrintFlag.append(not is_first_of_curve)
                if is_first_of_curve:
                    jumps += 1

    Debug = ("curvas: {} | capas: {} | puntos totales: {} | saltos sin imprimir: {} | "
             "valores Z: {}").format(
        len(curves_list), len(groups), len(FlatPoints), jumps, sorted_z)
else:
    Debug = "Falta algun input: Layers={} Tolerance={} MinEdge={} MaxEdge={}".format(
        Layers is not None, Tolerance is not None, MinEdge is not None, MaxEdge is not None)