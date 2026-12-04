# Simulator

Visualiza una trayectoria en secuencia: permite avanzar por los puntos, ver los tramos ya impresos, distinguir los traslados sin depósito y mostrar una representación simplificada de un pórtico de impresión. No simula la física del material ni valida colisiones o movimientos de una impresora real.

## Entradas

| Nombre | Tipo / acceso | Unidad | Descripción |
|---|---|---|---|
| `FlatPoints` | Lista de `Point3d` | mm | Puntos de la trayectoria, normalmente desde `Discretize`. Usa **List Access** y **Type Hint: Point3d**. |
| `PrintFlag` | Lista de booleanos | — | Indica si el tramo que llega a cada punto se imprime. Debe tener el mismo largo que `FlatPoints`. |
| `Progress` | Número | 0–1 | Avance de la simulación: `0` muestra el inicio y `1` el último punto. Los valores se limitan a ese intervalo. |
| `SizeX` | Número | mm | Ancho del volumen de impresión utilizado para dibujar la máquina y comprobar los puntos. |
| `SizeY` | Número | mm | Largo del volumen de impresión. |
| `SizeZ` | Número | mm | Altura del volumen de impresión. |

## Salidas

| Nombre | Tipo | Descripción |
|---|---|---|
| `Printer` | Lista de `Brep` | Modelo simplificado de cama, columnas, viga y cabezal. Puede conectarse a un `Custom Preview`. |
| `PrintedPath` | Lista de curvas | Recorrido impreso hasta el avance actual, separado en los saltos. |
| `TravelPath` | Lista de curvas | Saltos sin imprimir realizados hasta el punto actual. |
| `Nozzle` | `Point3d` | Posición actual de la boquilla. |
| `CurrentLayer` | Entero | Capa actual, contada a partir de los cambios en Z y empezando en 1. |
| `Debug` | Texto | Punto actual, capa, tramos, saltos y avisos. |

Si `PrintFlag` falta o no tiene el mismo largo que `FlatPoints`, el componente muestra todos los tramos como impresos y agrega un aviso a `Debug`. También informa cuántos puntos están fuera del volumen `0..SizeX`, `0..SizeY`, `0..SizeZ`.

## Uso

1. Conecta `FlatPoints` y `PrintFlag` desde `Discretize`.
2. Conecta un slider de `0` a `1` a `Progress`.
3. Define `SizeX`, `SizeY` y `SizeZ` para que correspondan al área que deseas representar.
4. Visualiza `PrintedPath`, `TravelPath`, `Nozzle` y `Printer`; usa `Debug` para revisar avisos.

La representación de la máquina es esquemática y usa dimensiones internas fijas para sus piezas. El chequeo de volumen es informativo: no cambia la trayectoria ni garantiza que una impresión real sea segura o viable.

## Archivos

| Archivo | Contenido |
|---|---|
| `Simulator.ghuser` | Componente de Grasshopper listo para instalar. |
| `Simulator.py` | Código fuente del componente. |
