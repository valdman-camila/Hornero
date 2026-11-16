# Slicer

Componente del grupo **3D Geometries** de Hornero. Toma las curvas generadas por WallW o WallZ y las extruye para convertirlas en la superficie del muro. El efecto que genera es el de "levantar" verticalmente las curvas bidimensionales.

## Entradas y salidas

| Parámetro | Nombre | Tipo | Unidad | Descripción |
|-----------|--------|------|--------|-------------|
| Entrada | `WallHeight` | Número | mm | Cuanto se extruyen las curvas recibidas. Determina que tan "alto" es el muro. Si el valor es 100mm, cada curva se extruye 100mm hacia arriba |
| Entrada | `LayerHeight` | Número | mm | Determina la separación entre cada capa generada por la extrusión. |
| Entrada | `AllCurves` | Lista de curvas planas | - | Es el output de WallW o WallZ |
| Salida | `Layers` | Lista de capas | - | Incluye las trayectorias de cada capa |


## Cómo funciona

1. Toma las curvas generadas por WallW o WallZ (`AllCurves`).
2. Crea un vector vertical de magnitud `WallHeight`
3. Extruye cada curva.
4. Genera planos horizontales en intervalos de `LayerHeight`.
5. Intersecta cada plano con todas las superficies extruidas.
6. Almacena las curvas resultantes en `Layers`.


## Archivos

| Archivo       | Contenido                                           |
|---------------|-----------------------------------------------------|
| `WallSlicer.ghuser` | Componente listo para instalar                      |
| `WallSlicer.py`     | Copia del código para leerlo en el repositorio      |
