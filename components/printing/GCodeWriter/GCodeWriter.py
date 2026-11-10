
"""
COMPONENTE 4: GCode Writer
==========================================================================
PROPOSITO
Recibe FlatPoints + PrintFlag (listas planas en paralelo, salida del
componente 3) y genera el G-code final. Abre una ventana interactiva
para elegir dónde guardar el archivo .txt.

LOGICA
  - Para cada punto, PrintFlag decide el tipo de movimiento:
      True  -> G1 (movimiento imprimiendo, deposita material)
      False -> G0 (traslado rapido sin imprimir)
    Esto cubre tanto el salto entre curvas dentro de una misma capa
    como el salto de una capa a la siguiente.
  - Los movimientos G0 posteriores al primero incorporan una elevacion
    adicional en Z definida por el usuario mediante ZLift.
  - Los traslados se realizan en tres etapas:
      1. Subir verticalmente desde la Z del punto anterior.
      2. Desplazarse horizontalmente en X e Y.
      3. Bajar verticalmente hasta la Z del punto de destino.
  - El numero de capa (para los comentarios del G-code) se calcula ACA
    MISMO a partir de la coordenada Z de cada punto.
  - Si PrintFlag no llega o su largo no coincide con FlatPoints, NO se
    genera G-code.
  - SEGURIDAD: todo lo que depende de la maquina (homing, cebado, altura
    segura, estacionamiento, area util, desplazamiento) es OPCIONAL y
    esta APAGADO por defecto. Si no se conecta ningun input opcional, el
    G-code no incluye ningun comando especifico de la impresora. Cada
    usuario debe activar lo que su maquina soporta, con sus valores.
  - Si se indican BedX / BedY / BedZ y la pieza se sale del area, NO se
    genera G-code y Debug explica cual eje falla. El area util se
    considera de 0 a BedX, de 0 a BedY y de 0 a BedZ.
  - Si Write es True y hay G-code generado, se abre un cuadro de dialogo
    para guardar. Se debe conectar EXCLUSIVAMENTE un Button.

INPUTS OBLIGATORIOS
  FlatPoints     - lista plana de Point3d (List Access, Type Hint: Point3d)
  PrintFlag      - lista plana de booleanos (List Access, Type Hint: bool)
  PrintSpeed     - velocidad de impresion, en mm/min
  TravelSpeed    - velocidad de traslado sin imprimir, en mm/min
  ExtrusionPerMM - mm de extrusion por mm recorrido imprimiendo.
                   Poner 0 para generar G-code sin eje E.
  ZLift          - elevacion adicional en Z para los movimientos G0.
                   El primer movimiento conserva su Z original.
  Write          - True para abrir la ventana de guardado (Item Access,
                   Type Hint: bool). CONECTAR SOLO UN COMPONENTE BUTTON.

INPUTS OPCIONALES (todos apagados si no se conectan)
  Home           - bool. True agrega G28 (homing) al inicio. Solo usar en
                   maquinas con finales de carrera. Por defecto: False.
  SafeZ          - altura (mm) a la que sube despues del homing, a la
                   velocidad de TravelSpeed. Solo aplica con Home=True.
                   Por defecto: no sube.
  PrimeLength    - mm de extrusion para cebar. 0 = sin cebado. Solo
                   aplica con extrusion. El cebado se hace en la posicion
                   actual del cabezal. Por defecto: 0.
  PrimeSpeed     - velocidad del cebado en mm/min. Por defecto: 200.
  ParkAtEnd      - bool. True agrega al final G28 X0 Y0 (estacionar) y M84
                   (apagar motores). Por defecto: False.
  BedX, BedY, BedZ - area util de la impresora en mm. Por defecto: no se
                   verifica el area.
  Margin         - distancia de la pieza al origen, en X e Y. Por
                   defecto: la pieza NO se desplaza.

OUTPUTS
  GCodeText - string con el G-code completo (Type Hint: str)
  FilePath  - ruta completa del archivo guardado, o vacio si no se guardo
  Debug     - contadores de control, avisos y resultado del guardado
==========================================================================
"""

import os
import rhinoscriptsyntax as rs
from Rhino.Geometry import Point3d

Debug = ""
GCodeText = ""
FilePath = ""
lines = []


def to_bool(value):
    """Convierte el valor de PrintFlag a booleano de forma robusta."""
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("true", "1")


def get_input(name, default):
    """Lee un input opcional. Si el componente no lo tiene o llega vacio,
    devuelve el valor por defecto."""
    value = globals().get(name)
    return default if value is None else value


if FlatPoints is not None and PrintSpeed is not None and TravelSpeed is not None:

    pts = list(FlatPoints)
    flags = list(PrintFlag) if PrintFlag is not None else []

    if len(pts) == 0:
        Debug = "ALERTA: FlatPoints llego vacio"

    elif len(flags) != len(pts):
        Debug = (
            "ALERTA: largos distintos -> len(FlatPoints)={} | "
            "len(PrintFlag)={}. Revisar conexion y Access (List) de PrintFlag."
        ).format(len(pts), len(flags))

    else:
        extrusion_per_mm = ExtrusionPerMM if ExtrusionPerMM is not None else 0
        use_extrusion = extrusion_per_mm > 0

        # Elevacion adicional definida por el usuario
        z_lift = ZLift if ZLift is not None else 0.0

        # --- Configuracion opcional de la impresora ---
        home = to_bool(get_input("Home", False))
        safe_z = get_input("SafeZ", None)
        prime_length = float(get_input("PrimeLength", 0.0))
        prime_speed = float(get_input("PrimeSpeed", 200.0))
        park_at_end = to_bool(get_input("ParkAtEnd", False))
        bed_x = get_input("BedX", None)
        bed_y = get_input("BedY", None)
        bed_z = get_input("BedZ", None)
        margin = get_input("Margin", None)

        do_prime = use_extrusion and prime_length > 0
        do_lift = home and safe_z is not None

        avisos = []
        if bed_x is None and bed_y is None and bed_z is None:
            avisos.append("area de la impresora NO verificada (BedX/BedY/BedZ sin conectar)")
        if prime_length > 0 and not use_extrusion:
            avisos.append("PrimeLength ignorado porque ExtrusionPerMM es 0")
        if safe_z is not None and not home:
            avisos.append("SafeZ ignorado porque Home no esta en True")

        # --- Colocar la pieza dentro del area ---
        dx = 0.0
        dy = 0.0
        if margin is not None:
            dx = margin - min(p.X for p in pts)
            dy = margin - min(p.Y for p in pts)
            pts = [Point3d(p.X + dx, p.Y + dy, p.Z) for p in pts]

        min_x = min(p.X for p in pts)
        max_x = max(p.X for p in pts)
        min_y = min(p.Y for p in pts)
        max_y = max(p.Y for p in pts)
        min_z = min(p.Z for p in pts)
        max_z = max(p.Z for p in pts)
        top_z = max_z + max(z_lift, 0.0)

        # --- Verificar limites del area ---
        problemas = []
        if bed_x is not None and (min_x < 0 or max_x > bed_x):
            problemas.append("X [{:.1f}, {:.1f}] fuera de 0-{:.1f}".format(
                min_x, max_x, bed_x))
        if bed_y is not None and (min_y < 0 or max_y > bed_y):
            problemas.append("Y [{:.1f}, {:.1f}] fuera de 0-{:.1f}".format(
                min_y, max_y, bed_y))
        if bed_z is not None and (min_z < 0 or top_z > bed_z):
            problemas.append("Z [{:.1f}, {:.1f}] fuera de 0-{:.1f} "
                             "(incluye ZLift)".format(min_z, top_z, bed_z))
        if bed_z is not None and do_lift and safe_z > bed_z:
            problemas.append("SafeZ={:.1f} supera BedZ={:.1f}".format(
                safe_z, bed_z))

        if problemas:
            Debug = ("ALERTA: la pieza no entra en el area -> " +
                     " | ".join(problemas) +
                     ". No se genero G-code. Revisar Margin, BedX/BedY/BedZ "
                     "o la posicion de la pieza en Rhino.")

        else:
            z_round = 3

            total_e = 0.0
            prev_point = None
            prev_z = None
            layer_num = 0
            print_moves = 0
            travel_moves = 0

            # --- Encabezado ---
            lines.append("; Generado automaticamente - Plug-in Hornero")
            lines.append(";MINX:{:.3f}".format(min_x))
            lines.append(";MINY:{:.3f}".format(min_y))
            lines.append(";MINZ:{:.3f}".format(min_z))
            lines.append(";MAXX:{:.3f}".format(max_x))
            lines.append(";MAXY:{:.3f}".format(max_y))
            lines.append(";MAXZ:{:.3f}".format(max_z))
            lines.append("G21 ; unidades en milimetros")
            lines.append("G90 ; posicionamiento absoluto")

            if use_extrusion:
                lines.append("M82 ; extrusion absoluta")

            if home:
                lines.append("G28 ; home")

            if do_lift:
                lines.append("G1 Z{:.1f} F{:.0f} ; subir a la altura segura".format(
                    safe_z, TravelSpeed))

            if do_prime:
                lines.append("; Prime extruder")
                lines.append("G92 E0 ; poner a cero el extrusor")
                lines.append("G1 F{:.0f} E{:.2f}".format(prime_speed, prime_length))
                lines.append("G92 E0")

            for pt, flag in zip(pts, flags):

                # Detectar cambio de capa por Z
                z = round(pt.Z, z_round)

                if z != prev_z:
                    layer_num += 1
                    lines.append("; --- Capa {} (Z={}) ---".format(layer_num, z))

                prints = to_bool(flag)

                # --- Movimiento sin imprimir: G0 ---
                if prev_point is None:
                    # Primer movimiento: ir directamente a la posicion inicial
                    lines.append("G0 X{:.3f} Y{:.3f} Z{:.3f} F{:.0f}".format(
                        pt.X, pt.Y, pt.Z, TravelSpeed
                    ))

                    travel_moves += 1

                elif not prints:
                    # 1. Subir verticalmente desde la Z del punto anterior
                    travel_z = prev_point.Z + z_lift

                    if z_lift != 0:
                        lines.append("G0 Z{:.3f} F{:.0f}".format(
                            travel_z, TravelSpeed
                        ))

                    # 2. Desplazarse horizontalmente en X e Y
                    lines.append("G0 X{:.3f} Y{:.3f} F{:.0f}".format(
                        pt.X, pt.Y, TravelSpeed
                    ))

                    # 3. Bajar verticalmente hasta la Z del punto de destino
                    if z_lift != 0 or prev_point.Z != pt.Z:
                        lines.append("G0 Z{:.3f} F{:.0f}".format(
                            pt.Z, TravelSpeed
                        ))

                    travel_moves += 1

                # --- Movimiento imprimiendo: G1 ---
                else:
                    dist = prev_point.DistanceTo(pt)

                    if use_extrusion:
                        total_e += dist * extrusion_per_mm

                        lines.append(
                            "G1 X{:.3f} Y{:.3f} Z{:.3f} F{:.0f} E{:.4f}".format(
                                pt.X, pt.Y, pt.Z, PrintSpeed, total_e
                            )
                        )

                    else:
                        lines.append("G1 X{:.3f} Y{:.3f} Z{:.3f} F{:.0f}".format(
                            pt.X, pt.Y, pt.Z, PrintSpeed
                        ))

                    print_moves += 1

                prev_point = pt
                prev_z = z

            # --- Cierre ---
            lines.append("; --- Fin de impresion ---")
            lines.append("M400 ; esperar a que terminen los movimientos")

            if park_at_end:
                lines.append("G28 X0 Y0 ; estacionar el cabezal")
                lines.append("M84 ; apagar motores")

            GCodeText = "\n".join(lines)

            Debug = (
                "capas: {} | puntos: {} | movimientos G1 (imprime): {} | "
                "movimientos G0 (saltos): {} | ZLift: {:.3f} mm | "
                "usa extrusion: {} | E final: {:.2f} | "
                "homing: {} | altura segura: {} | cebado: {:.1f} | "
                "estacionar al final: {} | "
                "desplazamiento: dX={:.2f} dY={:.2f} | "
                "area pieza: X[{:.1f}, {:.1f}] Y[{:.1f}, {:.1f}] Z[{:.1f}, {:.1f}]"
            ).format(
                layer_num,
                len(pts),
                print_moves,
                travel_moves,
                z_lift,
                use_extrusion,
                total_e,
                home,
                "{:.1f}".format(safe_z) if do_lift else "no",
                prime_length if do_prime else 0.0,
                park_at_end,
                dx, dy,
                min_x, max_x, min_y, max_y, min_z, top_z
            )

            if avisos:
                Debug += " | AVISOS: " + "; ".join(avisos)

else:
    Debug = (
        "Falta algun input: FlatPoints={} PrintSpeed={} TravelSpeed={}"
    ).format(
        FlatPoints is not None,
        PrintSpeed is not None,
        TravelSpeed is not None
    )


# --- Generar archivo y guardarlo ---
if GCodeText != "" and Write:

    out_path = rs.SaveFileName(
        title="Guardar G-Code de Hornero",
        filter="Text Files (*.txt)|*.txt||",
        filename="hornero_gcode.txt"
    )

    if out_path:
        try:
            with open(out_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(GCodeText + "\n")

            FilePath = out_path
            Debug += " | Guardado en: {}".format(out_path)

        except Exception as e:
            Debug += " | ERROR al guardar: {}".format(e)

    else:
        Debug += " | Operacion de guardado cancelada."
