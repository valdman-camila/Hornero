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
  - El numero de capa (para los comentarios del G-code) se calcula ACA
    MISMO a partir de la coordenada Z de cada punto, en vez de depender
    de la lista LayerNumber del componente 3. Asi, si alguna lista
    paralela no llega bien (problema que ya tuvimos), los comentarios
    de capa siguen siendo correctos.
  - Si PrintFlag no llega o su largo no coincide con FlatPoints, NO se
    genera G-code: se avisa en Debug, para no producir un archivo
    incorrecto en silencio.
  - Si Write es True y hay G-code generado, se abre un cuadro de dialogo
    para guardar. Se debe conectar EXCLUSIVAMENTE un Button, para evitar 
    que el cuadro salte constantemente.

INPUTS
  FlatPoints     - lista plana de Point3d (List Access, Type Hint: Point3d)
  PrintFlag      - lista plana de booleanos (List Access, Type Hint: bool
                   si la opcion esta disponible)
  PrintSpeed     - velocidad de impresion, en mm/min
  TravelSpeed    - velocidad de traslado sin imprimir, en mm/min
  ExtrusionPerMM - mm de extrusion por mm recorrido imprimiendo.
                   Poner 0 para generar G-code sin eje E.
  Write          - True para abrir la ventana de guardado (Item Access, 
                   Type Hint: bool). CONECTAR SOLO UN COMPONENTE BUTTON.

OUTPUTS
  GCodeText - string con el G-code completo (Type Hint: str)
  FilePath  - ruta completa del archivo guardado, o vacio si no se guardo
  Debug     - contadores de control y resultado del guardado
==========================================================================
"""

import os
import rhinoscriptsyntax as rs

Debug = ""
GCodeText = ""
FilePath = ""
lines = []

def to_bool(value):
    """Convierte el valor de PrintFlag a booleano de forma robusta, por si
    Grasshopper lo entrega como bool, numero o texto ("True"/"False")."""
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("true", "1")

if FlatPoints is not None and PrintSpeed is not None and TravelSpeed is not None:

    pts = list(FlatPoints)
    flags = list(PrintFlag) if PrintFlag is not None else []

    if len(pts) == 0:
        Debug = "ALERTA: FlatPoints llego vacio"
    elif len(flags) != len(pts):
        # Chequeo de seguridad: sin un PrintFlag por punto no se puede
        # saber que tramos imprimen, asi que no se genera nada.
        Debug = ("ALERTA: largos distintos -> len(FlatPoints)={} | len(PrintFlag)={}. "
                 "Revisar conexion y Access (List) de PrintFlag.").format(len(pts), len(flags))
    else:
        extrusion_per_mm = ExtrusionPerMM if ExtrusionPerMM is not None else 0
        use_extrusion = extrusion_per_mm > 0
        z_round = 3  # mismo redondeo que en el componente 3

        total_e = 0.0
        prev_point = None
        prev_z = None
        layer_num = 0
        print_moves = 0
        travel_moves = 0

        # --- Encabezado ---
        lines.append("; Generado automaticamente - Plug-in Hornero")
        lines.append("G21 ; unidades en milimetros")
        lines.append("G90 ; posicionamiento absoluto")
        if use_extrusion:
            lines.append("M82 ; extrusion absoluta")

        for pt, flag in zip(pts, flags):
            # Detectar cambio de capa por Z, para numerar en los comentarios
            z = round(pt.Z, z_round)
            if z != prev_z:
                layer_num += 1
                lines.append("; --- Capa {} (Z={}) ---".format(layer_num, z))

            prints = to_bool(flag)

            # El primer punto de todo el recorrido nunca imprime (no hay de donde venir)
            if prev_point is None or not prints:
                # Salto sin imprimir: entre curvas, entre capas o al inicio
                lines.append("G0 X{:.3f} Y{:.3f} Z{:.3f} F{:.0f}".format(
                    pt.X, pt.Y, pt.Z, TravelSpeed))
                travel_moves += 1
            else:
                # Tramo que forma parte de una curva: imprime
                dist = prev_point.DistanceTo(pt)
                if use_extrusion:
                    total_e += dist * extrusion_per_mm
                    lines.append("G1 X{:.3f} Y{:.3f} Z{:.3f} F{:.0f} E{:.4f}".format(
                        pt.X, pt.Y, pt.Z, PrintSpeed, total_e))
                else:
                    lines.append("G1 X{:.3f} Y{:.3f} Z{:.3f} F{:.0f}".format(
                        pt.X, pt.Y, pt.Z, PrintSpeed))
                print_moves += 1

            prev_point = pt
            prev_z = z

        # --- Cierre ---
        lines.append("; --- Fin de impresion ---")
        lines.append("M400 ; esperar a que terminen los movimientos")

        GCodeText = "\n".join(lines)

        Debug = ("capas: {} | puntos: {} | movimientos G1 (imprime): {} | "
                 "movimientos G0 (saltos): {} | usa extrusion: {} | E final: {:.2f}").format(
            layer_num, len(pts), print_moves, travel_moves, use_extrusion, total_e)
else:
    Debug = "Falta algun input: FlatPoints={} PrintSpeed={} TravelSpeed={}".format(
        FlatPoints is not None, PrintSpeed is not None, TravelSpeed is not None)

# --- Generar archivo y guardarlo ---
if GCodeText != "" and Write:
    # Abre la ventana de Rhino para elegir ruta y nombre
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