# Discretize

Convierte las curvas de `Layers` (salida de `WallSlicer` o `DomeSlicer`) en una única secuencia plana de puntos. También produce las banderas paralelas que distinguen los tramos impresos de los traslados sin depósito.

## Entradas

| Nombre | Tipo / acceso | Unidad | Descripción |
|---|---|---|---|
| `Layers` | Curvas, lista | — | Curvas de corte de todas las capas. |
| `Tolerance` | Número | mm | Desviación máxima usada al convertir cada curva en polilínea. |
| `MinEdge` | Número | mm | Longitud mínima entre vértices consecutivos. |
| `MaxEdge` | Número | mm | Longitud máxima entre vértices consecutivos. |

## Salidas

| Nombre | Tipo | Descripción |
|---|---|---|
| `FlatPoints` | Lista de `Point3d` | Puntos de todas las polilíneas, en orden de recorrido. |
| `LayerNumber` | Lista de enteros | Número de capa de cada punto, empezando en 1. |
| `PrintFlag` | Lista de booleanos | `True` indica que se imprime el tramo que llega al punto; `False`, un traslado sin imprimir. |
| `Debug` | Texto | Cantidad de curvas, capas, puntos y saltos, además de las alturas Z encontradas. |

Las tres listas `FlatPoints`, `LayerNumber` y `PrintFlag` son planas, paralelas y del mismo largo. Para que Grasshopper transfiera correctamente la geometría, configura el **Type Hint** de `FlatPoints` como `Point3d` y el de `PrintFlag` como `bool`. Usa acceso **List** para las entradas y salidas de listas.

## Orden y banderas

El componente agrupa las curvas por la coordenada Z de su punto inicial (redondeada a tres decimales) y ordena las capas de abajo hacia arriba. Dentro de cada capa conserva el orden de entrada de las curvas. Por eso, los perfiles que llegan del slicer deben conservar el orden de sus familias de curvas.

El primer punto de cada curva recibe `PrintFlag = False`: se llega a él desde la curva anterior mediante un salto. Los puntos siguientes de esa curva reciben `True`.

## Uso

1. Conecta `Layers` a la salida del slicer.
2. Ajusta `Tolerance`, `MinEdge` y `MaxEdge` según el nivel de detalle y la máquina.
3. Conecta `FlatPoints` y `PrintFlag` a `GCodeWriter` o `Simulator`. `LayerNumber` puede usarse para inspección o visualización.

## Archivos

| Archivo | Contenido |
|---|---|
| `Discretize.ghuser` | Componente de Grasshopper listo para instalar. |
| `Discretize.py` | Código fuente del componente. |
