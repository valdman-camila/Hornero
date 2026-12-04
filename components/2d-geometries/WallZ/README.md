# WallZ

Componente del grupo **2D Geometries**. Genera tres curvas por perfil: dos cordones exteriores y un cordón interior en zigzag. Acepta perfiles abiertos y circulares, y también puede procesar perfiles a distintas alturas Z.

## Entradas y salidas

| Nombre | Tipo / acceso | Unidad | Descripción |
|---|---|---|---|
| `Crv` | Curva o lista de curvas | mm | Perfil planar que define el eje del muro. Para varios niveles, cada perfil debe estar a una altura Z distinta. |
| `D` | Número | mm | Distancia de los cordones exteriores al eje. Debe ser mayor que cero. |
| `WG` | Número | mm | Separación nominal entre los cordones exteriores y las guías del zigzag. Debe cumplir `0 < WG < D`. |
| `L` | Número | mm | Longitud objetivo de cada tramo longitudinal. Debe ser mayor que cero. |
| `R` | Número | mm | Radio de redondeo de las esquinas. Si se omite o vale cero, no se aplica redondeo. |
| `AllCurves` | Lista de curvas | mm | Tres curvas por perfil: offset positivo, offset negativo y zigzag interior. Los grupos se devuelven nivel por nivel. |

## Funcionamiento

Los cordones exteriores se generan con offsets a `+D` y `-D`. Dos guías interiores se ubican a una distancia `D - WG` del eje. El componente conecta alternativamente ambas guías para formar el zigzag y aplica el redondeo `R` cuando es posible.

En perfiles abiertos, `L` define la longitud de los tramos longitudinales; las conexiones se buscan aproximadamente perpendiculares entre las guías. En círculos reconocidos, el componente ajusta el número de avances para que el patrón sea uniforme y cierre el recorrido, por lo que la longitud efectiva de los arcos puede diferir de `L`.

Con varios perfiles, los ordena por Z y ajusta `L` proporcionalmente a la longitud de cada perfil. Cada nivel debe estar a una altura distinta. El orden de salida por perfil es:

1. Offset `+D`.
2. Offset `-D`.
3. Zigzag interior.

Mantén ese orden en todos los niveles para que el slicer empareje las mismas familias al construir lofts.

## Uso

1. Prepara perfiles planos en milímetros; para una forma variable en altura, crea perfiles a distintas cotas Z.
2. Conecta el perfil o la lista de perfiles a `Crv`.
3. Ajusta `D`, `WG`, `L` y `R`. Verifica que `WG < D` y que los offsets no colapsen.
4. Conecta las tres curvas de un nivel a `WallSlicer` para generar un muro de sección constante. Para una forma que varía en altura, prepara varios perfiles a cotas Z distintas y conecta las curvas de todos los niveles, en el mismo orden, a `DomeSlicer`.

Revisa el resultado geométrico antes de generar G-code. Radios grandes o separaciones incompatibles con el tamaño de los tramos pueden impedir el redondeo o distorsionar el zigzag.

## Archivos

| Archivo | Contenido |
|---|---|
| `WallZ.ghuser` | Componente de Grasshopper listo para instalar. |
| `WallZ.py` | Código fuente del componente. |
