# Discretize

Componente del grupo **printing** de Hornero. Discretiza cada curva del componente Slicer en una poliínea, y genera una lista `PrintFlag` que indica que tramos la impresora debe imprimir. Esta lista luego debe ser procesada por el componente GCodeWriter. 

## Entradas y salidas

| Parámetro | Nombre | Tipo | Unidad | Descripción |
|-----------|--------|------|--------|-------------|
| Entrada | `Layers` | Lista de capas | - | Incluye las trayectorias de cada capa. Es el output del Slicer. |
| Entrada | `Tolerance` | Número | mm | Es la distancia maxima entre la curva original y la polilinea. |
| Entrada | `MinEdge` | Número | mm | Es el largo minimo entre puntos consecutivos de la polilinea |
| Entrada | `MaxEdge` | Número | mm | Es el largo máximo entre puntos consecutivos de la polilinea |
| Salida | `FlatPoints` | Lista plana de Point3d | - | Son todos los puntos en orden |
| Salida | `LayerNumber` | Lista plana de enteros (empieza en "1") | - | Es la capa de cada punto |
| Salida | `PrintFlag` | Lista plana de booleanos | - | Indica si el tramo que llega a ese punto se imprime (True) o si es un salto (False) |
| Salida | `Debug` | Texto | - | Registra un conteo de las curvas, capas, puntos totales, saltos y coordenadas z de cada curva |


## Cómo funciona

1. Toma las curvas de corte generadas por el componente Slicer. Estas vienen como una lista plana de curvas de todas las alturas mezcladas
2. Las agrupa por capa, usando la coordenada Z de cada curva (cada curva de corte es horizontal y plana, entonces todos sus puntos comparten la misma altura Z).
3. Ordena esas capas de abajo hacia arriba.
4. Discretiza cada curva en una polilinea (usando Tolerance, MinEdge, MaxEdge, igual que haria el componente nativo "ToPoly") y junta todos los puntos en una unica lista plana, respetando el orden: capa por capa (de abajo hacia arriba) y, dentro de cada capa, en el orden en que llegan las curvas (offset+ -> offset- -> onda1 -> onda2).
5. Para cada punto, registra en listas paralelas:
- a que capa pertenece (`LayerNumber`)
- si el tramo que llega a ese punto imprime o no (`PrintFlag`)

## Regla de PrintFlag
- El **primer** punto de cada curva tiene PrintFlag = False: la boquilla llega ahi saltando desde el final de la curva anterior (o desde la capa anterior), y ese salto NO debe depositar material.
- Todos los demas puntos de la curva tienen PrintFlag = True: el tramo que los conecta con el punto anterior es parte de la curva, y si se imprime.

## Nota importante
Las salidas son **listas planas** en paralelo (mismo largo, mismo orden), no listas anidadas ni arboles, porque se confirmo que pasar estructuras anidadas entre componentes Python separados (CPython3, Rhino 8) no es confiable: la informacion se pierde sin tirar error.

Para que 'FlatPoints' se vea en Rhino y cruce bien al siguiente componente, hay que declarar su Type Hint como Point3d (clic derecho sobre el nombre del output -> Type Hint -> Point3d).


## Archivos

| Archivo       | Contenido                                           |
|---------------|-----------------------------------------------------|
| `Discretize.ghuser` | Componente listo para instalar                      |
| `Discretize.py`     | Copia del código para leerlo en el repositorio      |