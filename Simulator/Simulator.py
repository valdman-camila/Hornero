"""
COMPONENTE 5: Simulator
==========================================================================
PROPOSITO
Simula la impresion: dado un valor de avance (Progress, de 0 a 1), muestra
donde esta la boquilla, que parte del muro ya se imprimio, y un modelo
simplificado de la impresora (tipo portico / gantry) ubicado en esa
posicion. Moviendo el slider de Progress, la impresion se "anima".

Esta basado en la definicion de Grasshopper de Felix, con estos cambios:
  - Lo impreso se corta en los saltos sin imprimir (usando PrintFlag), en
    vez de unir todos los puntos en una sola polilinea. Los saltos se
    entregan en un output aparte (TravelPath).
  - Con Progress = 1, la boquilla queda en el ULTIMO punto (en la version
    original volvia al primero, porque List Item "daba la vuelta").
  - La viga llega hasta las columnas (en la original no las tocaba).
  - Se agrega el numero de capa actual y un chequeo de puntos fuera del
    volumen de impresion.

MODELO DE LA IMPRESORA (todas las medidas en mm)
  - Base:      placa fija de SizeX x SizeY, 10 mm de espesor, debajo de Z=0.
  - Columnas:  dos, a ambos lados de la cama (afuera, a 20 mm del borde).
               Siguen a la boquilla en X. Van del piso hasta SizeZ + 500.
  - Viga:      puente que une las columnas. Sigue a la boquilla en X y Z
               (sube a medida que sube la impresion).
  - Extrusor:  cuerpo del cabezal (caja) + boquilla (cilindro), ubicados
               exactamente en la posicion actual de la boquilla.

INPUTS
  FlatPoints - lista plana de Point3d, salida del Discretize
               (List Access, Type Hint: Point3d)
  PrintFlag  - lista plana de booleanos, salida del Discretize
               (List Access). Si no llega o su largo no coincide, se
               dibuja todo como impreso y se avisa en Debug.
  Progress   - avance de la simulacion, de 0 (inicio) a 1 (fin)
  SizeX      - ancho del volumen de impresion (mm)
  SizeY      - largo del volumen de impresion (mm)
  SizeZ      - altura del volumen de impresion (mm)

OUTPUTS
  Printer      - lista de Breps con el modelo de la impresora
                 (Type Hint: Brep). Conectar a un Preview con Swatch.
  PrintedPath  - lista de polilineas: lo ya impreso, cortado en los
                 saltos (Type Hint: Curve)
  TravelPath   - lista de lineas: los saltos sin imprimir hasta el punto
                 actual (Type Hint: Curve). Opcional de visualizar.
  Nozzle       - posicion actual de la boquilla (Type Hint: Point3d)
  CurrentLayer - numero de capa actual, empezando en 1 (Type Hint: int)
  Debug        - contadores de control y avisos
==========================================================================
"""

import Rhino.Geometry as rg

# ==========================================================================
# MEDIDAS DEL MODELO DE LA IMPRESORA (mm)
# Tomadas de la definicion de Felix. Agrupadas aca para poder ajustarlas
# facilmente sin tocar el resto del codigo.
# ==========================================================================
BASE_THICKNESS = 10        # espesor de la cama

COLUMN_WIDTH = 100         # ancho de cada columna (en X)
COLUMN_GAP = 20            # separacion entre la columna y el borde de la cama
COLUMN_DEPTH = 80          # profundidad de cada columna (en Y)
COLUMN_EXTRA_HEIGHT = 500  # cuanto sobresalen las columnas por encima de SizeZ

BEAM_WIDTH = 50            # ancho de la viga (en X)
BEAM_BOTTOM = 200          # altura de la cara inferior de la viga sobre la boquilla
BEAM_TOP = 400             # altura de la cara superior de la viga sobre la boquilla

HEAD_SIZE = 200            # lado del cuerpo del cabezal (en X e Y)
HEAD_BOTTOM = 100          # altura de la base del cabezal sobre la punta
HEAD_TOP = 500             # altura de la parte superior del cabezal sobre la punta

NOZZLE_RADIUS = 25         # radio de la boquilla
NOZZLE_LENGTH = 100        # largo de la boquilla (llega justo hasta el cabezal)

Z_ROUND = 3                # decimales para detectar cambio de capa por Z


# ==========================================================================
# OUTPUTS (valores por defecto)
# ==========================================================================
Printer = []
PrintedPath = []
TravelPath = []
Nozzle = None
CurrentLayer = None
Debug = ""


# ==========================================================================
# FUNCIONES AUXILIARES
# ==========================================================================
def to_bool(value):
    """Convierte un valor de PrintFlag a booleano de forma robusta, por si
    Grasshopper lo entrega como bool, numero o texto ("True"/"False")."""
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("true", "1")


def make_plane(x, y, z):
    """Plano paralelo al XY del mundo, con origen en (x, y, z). Se definen
    los ejes X e Y explicitamente para que las cajas no queden rotadas."""
    return rg.Plane(rg.Point3d(x, y, z), rg.Vector3d.XAxis, rg.Vector3d.YAxis)


def make_box(plane, x0, x1, y0, y1, z0, z1):
    """Caja definida por rangos RELATIVOS al origen del plano (igual que el
    componente Box de Grasshopper con dominios en X, Y, Z)."""
    box = rg.Box(plane,
                 rg.Interval(x0, x1),
                 rg.Interval(y0, y1),
                 rg.Interval(z0, z1))
    return box.ToBrep()


def make_polyline_curve(points):
    """Arma una curva polilinea a partir de una lista de puntos."""
    pl = rg.Polyline()
    for p in points:
        pl.Add(p)
    return rg.PolylineCurve(pl)


def build_printer(nozzle, size_x, size_y, size_z):
    """Arma el modelo de la impresora ubicado segun la posicion actual de
    la boquilla. Devuelve una lista de Breps."""
    nx, nz = nozzle.X, nozzle.Z
    parts = []

    # --- Base: fija, cubre toda la cama, justo debajo de Z = 0 ---
    parts.append(make_box(make_plane(0, 0, 0),
                          0, size_x,
                          0, size_y,
                          -BASE_THICKNESS, 0))

    # --- Columnas: siguen a la boquilla en X, quedan afuera de la cama ---
    column_height = size_z + COLUMN_EXTRA_HEIGHT
    half_col = COLUMN_WIDTH / 2.0

    # Columna 1: del lado de Y = 0
    parts.append(make_box(make_plane(nx, 0, 0),
                          -half_col, half_col,
                          -(COLUMN_GAP + COLUMN_DEPTH), -COLUMN_GAP,
                          0, column_height))

    # Columna 2: del lado de Y = SizeY
    parts.append(make_box(make_plane(nx, size_y, 0),
                          -half_col, half_col,
                          COLUMN_GAP, COLUMN_GAP + COLUMN_DEPTH,
                          0, column_height))

    # --- Viga: sigue a la boquilla en X y Z ---
    # Va de la cara exterior de una columna a la cara exterior de la otra,
    # para que apoye en ambas (en la version original iba de 0 a SizeY).
    half_beam = BEAM_WIDTH / 2.0
    beam_y0 = -(COLUMN_GAP + COLUMN_DEPTH)
    beam_y1 = size_y + COLUMN_GAP + COLUMN_DEPTH
    parts.append(make_box(make_plane(nx, 0, nz),
                          -half_beam, half_beam,
                          beam_y0, beam_y1,
                          BEAM_BOTTOM, BEAM_TOP))

    # --- Extrusor: cuerpo del cabezal + boquilla, en la posicion actual ---
    head_plane = make_plane(nozzle.X, nozzle.Y, nozzle.Z)
    half_head = HEAD_SIZE / 2.0
    parts.append(make_box(head_plane,
                          -half_head, half_head,
                          -half_head, half_head,
                          HEAD_BOTTOM, HEAD_TOP))

    nozzle_circle = rg.Circle(head_plane, NOZZLE_RADIUS)
    nozzle_cyl = rg.Cylinder(nozzle_circle, NOZZLE_LENGTH)
    parts.append(nozzle_cyl.ToBrep(True, True))  # con tapas arriba y abajo

    return parts


# ==========================================================================
# PROGRAMA PRINCIPAL
# ==========================================================================
if (FlatPoints is not None and Progress is not None
        and SizeX is not None and SizeY is not None and SizeZ is not None):

    pts = list(FlatPoints)
    n = len(pts)

    if n == 0:
        Debug = "ALERTA: FlatPoints llego vacio"
    else:
        warnings = []

        # --- 1. PrintFlag: validar; si no sirve, dibujar todo como impreso ---
        flags = list(PrintFlag) if PrintFlag is not None else []
        if len(flags) == n:
            prints = [to_bool(f) for f in flags]
        else:
            prints = [True] * n
            warnings.append(
                "PrintFlag no valido (len={} vs {} puntos): se dibuja todo como impreso"
                .format(len(flags), n))

        # --- 2. Indice actual a partir de Progress ---
        # Se usa (n - 1) para que Progress = 1 caiga en el ULTIMO punto.
        progress = max(0.0, min(1.0, float(Progress)))
        idx = int(round(progress * (n - 1)))

        # --- 3. Recorrer la trayectoria hasta el punto actual ---
        # - Cada vez que PrintFlag es False, se cierra la polilinea que se
        #   venia armando y se registra el salto como una linea aparte.
        # - De paso se cuenta la capa actual detectando cambios de Z.
        segment = []
        prev_z = None
        layer = 0

        for i in range(idx + 1):
            pt = pts[i]

            z = round(pt.Z, Z_ROUND)
            if z != prev_z:
                layer += 1
                prev_z = z

            if i == 0 or not prints[i]:
                # Se llega a este punto saltando: cerrar el tramo anterior
                if len(segment) >= 2:
                    PrintedPath.append(make_polyline_curve(segment))
                if i > 0:
                    TravelPath.append(rg.LineCurve(pts[i - 1], pt))
                segment = [pt]
            else:
                # Se llega imprimiendo: el punto continua el tramo actual
                segment.append(pt)

        # Agregar el tramo que se esta imprimiendo en este momento
        if len(segment) >= 2:
            PrintedPath.append(make_polyline_curve(segment))

        # --- 4. Posicion de la boquilla, capa actual y modelo ---
        Nozzle = pts[idx]
        CurrentLayer = layer
        Printer = build_printer(Nozzle, SizeX, SizeY, SizeZ)

        # --- 5. Chequeo: puntos fuera del volumen de impresion ---
        outside = 0
        for p in pts:
            if (p.X < 0 or p.X > SizeX or
                    p.Y < 0 or p.Y > SizeY or
                    p.Z < 0 or p.Z > SizeZ):
                outside += 1
        if outside > 0:
            warnings.append(
                "{} puntos fuera del volumen de impresion (0-{} x 0-{} x 0-{})"
                .format(outside, SizeX, SizeY, SizeZ))

        Debug = ("punto actual: {}/{} | capa actual: {} | tramos impresos: {} | "
                 "saltos: {} | piezas impresora: {}").format(
            idx + 1, n, CurrentLayer, len(PrintedPath), len(TravelPath), len(Printer))
        if warnings:
            Debug += " | AVISOS: " + " / ".join(warnings)
else:
    Debug = ("Falta algun input: FlatPoints={} Progress={} SizeX={} SizeY={} SizeZ={}").format(
        FlatPoints is not None, Progress is not None,
        SizeX is not None, SizeY is not None, SizeZ is not None)