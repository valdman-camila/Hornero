# WallSlicer

Componente del grupo **3D Geometries** que recibe un solo nivel de curvas, las extruye verticalmente y obtiene las trayectorias de impresión mediante cortes horizontales. Se utiliza para generar un muro de sección constante.

## Entradas y salidas

| Nombre | Tipo / acceso | Unidad | Descripción |
|---|---|---|---|
| `AllCurves` | Lista de curvas | — | Curvas planas de un único nivel, normalmente la salida de `WallW` o `WallZ`. Todas deben pertenecer a la misma cota Z. |
| `WallHeight` | Número | mm | Altura total de extrusión del muro. |
| `LayerHeight` | Número | mm | Separación vertical entre los planos de corte. Debe ser mayor que cero. |
| `Layers` | Lista de curvas | — | Contornos horizontales resultantes, listos para conectar a `Discretize`. |

## Cómo funciona

1. Extruye cada curva de `AllCurves` verticalmente según `WallHeight`.
2. Coloca planos horizontales separados por `LayerHeight`, desde una capa por encima de la base hasta la altura del muro.
3. Intersecta esos planos con las superficies extruidas y reúne las curvas resultantes en `Layers`.

`AllCurves` debe contener un solo nivel: no conectes aquí perfiles de varias alturas. Para una geometría cuya forma cambia a lo largo de Z, utiliza `DomeSlicer`.

## Uso

1. Genera un solo conjunto de curvas de sección con `WallW` o `WallZ`.
2. Conecta ese conjunto a `AllCurves` y define `WallHeight` y `LayerHeight` en milímetros.
3. Conecta `Layers` a `Discretize`.

## Archivos

| Archivo | Contenido |
|---|---|
| `WallSlicer.ghuser` | Componente de Grasshopper listo para instalar. |
| `WallSlicer.py` | Copia del código fuente disponible en el repositorio. |
