# GCodeWriter

Genera G-code a partir de las listas planas `FlatPoints` y `PrintFlag`, normalmente producidas por `Discretize`. El texto también se entrega en `GCodeText`; al activar `Write`, se abre un diálogo para guardar un archivo `.txt`.

## Entradas

| Nombre | Tipo / acceso | Unidad | Descripción |
|---|---|---|---|
| `FlatPoints` | Lista de `Point3d` | mm | Puntos de la trayectoria, en orden. Configura **List Access** y **Type Hint: Point3d**. |
| `PrintFlag` | Lista de booleanos | — | Bandera por punto: `True` imprime el tramo que llega a él; `False` realiza un traslado. Configura **List Access** y **Type Hint: bool**. Debe tener el mismo largo que `FlatPoints`. |
| `PrintSpeed` | Número | mm/min | Velocidad de los movimientos de impresión (`G1`). |
| `TravelSpeed` | Número | mm/min | Velocidad de los movimientos de traslado (`G0`). |
| `ExtrusionPerMM` | Número | mm/mm | Extrusión por milímetro recorrido. Si es cero, no se emiten comandos del eje E. |
| `ZLift` | Número | mm | Elevación adicional durante los traslados entre curvas. El primer movimiento no aplica esta elevación. |
| `Write` | Booleano | — | Al activarse, abre el diálogo de guardado si se generó G-code. Conecta un componente **Button** (acceso **Item**) para iniciar la acción. |

## Entradas opcionales

Si no se conectan, se usan los valores predeterminados indicados.

| Nombre | Predeterminado | Descripción |
|---|---:|---|
| `Home` | `False` | Agrega `G28` al inicio. Actívalo solo si la máquina admite homing y tiene finales de carrera configurados. |
| `SafeZ` | Sin movimiento adicional | Altura segura después del homing; solo se utiliza cuando `Home` es `True`. |
| `PrimeLength` | `0` mm | Longitud de cebado del extrusor, antes del recorrido y en la posición actual. Solo se usa si `ExtrusionPerMM` es mayor que cero. |
| `PrimeSpeed` | `200` mm/min | Velocidad del cebado. |
| `ParkAtEnd` | `False` | Agrega `G28 X0 Y0` y `M84` al final. Verifica que estos comandos sean adecuados para tu máquina. |
| `BedX`, `BedY`, `BedZ` | Sin verificación | Límites máximos del área útil, en mm. Si se conectan, el componente impide generar G-code cuando la pieza queda fuera de `0..BedX`, `0..BedY` o `0..BedZ`. |
| `Margin` | Sin desplazamiento | Traslada la trayectoria en X e Y para que sus coordenadas mínimas queden en este margen respecto del origen. |

## Salidas

| Nombre | Tipo | Descripción |
|---|---|---|
| `GCodeText` | Texto | G-code generado. Incluye unidades en mm (`G21`) y posicionamiento absoluto (`G90`); añade `M82` si se usa extrusión. |
| `FilePath` | Texto | Ruta del archivo guardado; queda vacío si no se guardó. |
| `Debug` | Texto | Conteos, dimensiones, avisos y resultado de la operación de guardado. |

Cada `PrintFlag` determina el movimiento al punto correspondiente: `True` produce un `G1`; `False`, un `G0`. Si las listas están vacías o no tienen el mismo largo, no se genera G-code. El componente calcula el número de capa a partir de los cambios en Z.

## Uso y precauciones

1. Conecta `FlatPoints` y `PrintFlag` desde `Discretize` y confirma que ambas listas tengan el mismo largo.
2. Define velocidades, `ExtrusionPerMM` y `ZLift` según la impresora y el material.
3. Para comprobar los límites, conecta `BedX`, `BedY` y `BedZ`. El componente no verifica esos límites si no se proporcionan.
4. Revisa `GCodeText` y los avisos de `Debug` antes de guardar. Comprueba el archivo con el software de la máquina y realiza una prueba segura antes de imprimir.

Los comandos de homing, cebado, estacionamiento y altura segura dependen de la máquina. Aunque varias opciones están desactivadas por defecto, el código generado sigue siendo una salida genérica y no un perfil validado para un firmware específico. Verifica siempre los comandos, límites, origen, velocidades y extrusión antes de ejecutar el archivo.

## Archivos

| Archivo | Contenido |
|---|---|
| `GCodeWriter.ghuser` | Componente de Grasshopper listo para instalar. |
| `GCodeWriter.py` | Código fuente del componente. |