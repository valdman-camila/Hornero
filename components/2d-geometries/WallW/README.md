# WallW

Componente del grupo **2D Geometries**. Genera cuatro curvas por perfil: dos offsets exteriores y dos cordones interiores ondulados. Puede procesar un perfil o una lista de perfiles a distintas alturas Z.

## Entradas y salidas

| Nombre | Tipo / acceso | Unidad | Descripción |
|---|---|---|---|
| `Crv` | Curva o lista de curvas | mm | Perfil planar que define el eje del muro. Los perfiles de varios niveles deben estar a distintas alturas Z. |
| `D` | Número | mm | Distancia de offset a cada lado del eje. Debe ser mayor que cero. |
| `S` | Número | mm | Separación objetivo de los puntos que controlan las ondas. Debe ser mayor que cero. |
| `CPD` | Número | — | Factor de longitud de los manejadores Bézier para perfiles circulares. Valores positivos activan el procedimiento especial de círculos; se sugiere comenzar en `0.15`. |
| `AllCurves` | Lista de curvas | mm | Cuatro curvas por perfil: offset positivo, offset negativo y las dos ondas interiores. Los grupos se devuelven nivel por nivel. |

## Funcionamiento

Para cada perfil, el componente crea offsets a `+D` y `-D`, distribuye puntos según `S` y alterna los puntos de ambos offsets para construir las ondas interiores. En perfiles circulares reconocidos como círculos, si `CPD` es positivo, genera segmentos Bézier cúbicos y los une en dos recorridos cerrados. En otros perfiles cerrados, usa curvas interpoladas periódicas.

Con varios perfiles, los ordena por Z y ajusta la separación de puntos de cada nivel en proporción a su longitud. Cada nivel debe estar a una altura Z distinta. Mantiene el siguiente orden para cada perfil:

1. Offset `+D`.
2. Offset `-D`.
3. Onda interior 1.
4. Onda interior 2.

Conserva este orden al conectar perfiles al slicer para que pueda emparejar correctamente cada familia.

## Uso

1. Trabaja en milímetros y dibuja perfiles planos. Para una forma que varía en altura, prepara varios perfiles a cotas Z diferentes.
2. Conecta el perfil o la lista de perfiles a `Crv`.
3. Ajusta `D` y `S`. Para círculos, conecta un valor positivo a `CPD` (por ejemplo, `0.15`).
4. Conecta las cuatro curvas de un nivel a `WallSlicer` para generar un muro de sección constante. Para una forma que varía en altura, prepara varios perfiles a cotas Z distintas y conecta las curvas de todos los niveles, en el mismo orden, a `DomeSlicer`.

El tamaño de la geometría y los parámetros deben estar en la misma unidad. Si el documento está en centímetros o metros, conviértelo a milímetros antes de generar trayectorias. El offset puede fallar o dividirse si `D` es demasiado grande para la forma; revisa las curvas resultantes antes de continuar.

## Archivos

| Archivo | Contenido |
|---|---|
| `WallW.ghuser` | Componente de Grasshopper listo para instalar. |
| `WallW.py` | Código fuente del componente. |
