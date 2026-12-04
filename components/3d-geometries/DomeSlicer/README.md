# DomeSlicer

Componente del grupo **3D Geometries** para generar contornos por capas a partir de perfiles que cambian de forma con la altura, por ejemplo, perfiles de un domo. Su implementación construye lofts entre familias de curvas correspondientes y corta esas superficies horizontalmente; no crea la geometría del domo por sí sola.

## Entradas y salidas

| Nombre | Tipo / acceso | Unidad | Descripción |
|---|---|---|---|
| `AllCurves` | Lista de curvas | — | Perfiles de todos los niveles. Cada nivel debe aportar la misma cantidad de curvas y conservar el mismo orden de familias. |
| `LayerHeight` | Número | mm | Separación vertical entre contornos consecutivos. Debe ser mayor que cero. |
| `Layers` | Lista de curvas | — | Contornos resultantes, en orden de altura y familia. |

## Funcionamiento

1. Agrupa los perfiles por altura Z, con una tolerancia de 0,01 mm, y ordena los niveles de abajo hacia arriba.
2. Empareja por índice las curvas de cada nivel y construye un loft por familia.
3. Genera contornos horizontales a intervalos `LayerHeight`, empezando en la primera cota de capa por encima de la base.
4. Devuelve los contornos en una lista plana.

Se necesitan al menos dos niveles para construir cada loft. Todos los niveles deben tener la misma cantidad de curvas y mantener el mismo orden. Si las superficies generan cantidades distintas de contornos, el componente usa la cantidad común más corta.

## Uso

1. Diseña los perfiles del domo a distintas alturas Z con la misma cantidad de familias de curvas en cada nivel.
2. Conecta los perfiles ordenados a `AllCurves` y configura `LayerHeight` en milímetros.
3. Conecta `Layers` a `Discretize`.

A diferencia de `WallSlicer`, que extruye un único nivel, `DomeSlicer` construye lofts entre perfiles de varios niveles. Mantén la misma cantidad y el mismo orden de curvas en todos los niveles para que el emparejamiento sea correcto.

## Archivos

| Archivo | Contenido |
|---|---|
| `DomeSlicer.ghuser` | Componente de Grasshopper listo para instalar. |
| `DomeSlicer.py` | Código fuente del componente. |
