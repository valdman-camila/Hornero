# WallW / Muro

Componente del grupo **2D Geometries** de Hornero. A partir de una curva que actúa como eje del muro, genera los **cuatro cordones** que se imprimen en cada capa: exterior, interior y dos de relleno.

## Entradas y salidas

| Parámetro | Nombre | Tipo  | Unidad | Descripción                                   |
|-----------|--------|-------|--------|-----------------------------------------------|
| Entrada   | `Crv`  | Curva | -      | Curva que representa el eje del muro          |
| Entrada   | `D`    | Número| mm     | Espesor del muro                              |
| Entrada   | `S`    | Número| mm     | Largo de onda del relleno                     |
| Salida    | `AllCurves` | Lista de 4 curvas planares | - | Exterior, Interior, Relleno 1 y Relleno 2 |


## Cómo funciona

1. Toma la curva eje (`Crv`).
2. Construye el cordón **exterior** y el **interior** a ambos lados del eje,
   separados según el espesor `D`.
3. Construye **dos cordones de relleno** ondulados entre ambos bordes, con el
   largo de onda `S`.
4. Devuelve las cuatro curvas, en este orden:

| Índice | Cordón     |
|--------|------------|
| 0      | Exterior   |
| 1      | Interior   |
| 2      | Relleno 1  |
| 3      | Relleno 2  |



## Preparar la curva: unidades y escala

Hornero interpreta **todo en milímetros**: la longitud de la curva y los
parámetros `D` y `S`. Si se dibuja en otra unidad, el muro sale del tamaño
equivocado. Por ejemplo, una curva de 300 unidades dibujada en un archivo en
centímetros se lee como 300 mm, no como 300 cm.

### Opción 1 (recomendada): trabajar en milímetros desde el inicio

1. En Rhino: **File → Properties → Units** y elegir **Millimeters**.
2. Dibujar la curva con las herramientas de Rhino (`Polyline`, `Curve`,
   `Arc`, `Circle`, etc.), preferentemente en la vista **Top**.
3. Asignarla al parámetro `Crv`.

### Opción 2: convertir una curva existente a milímetros

Escalar por el factor para convertirla a milímetros:

| Unidad de la curva | Factor |
|--------------------|--------|
| Centímetros        | 10     |
| Metros             | 1000   |
| Pulgadas           | 25.4   |

Dos formas de hacerlo:

- **En Rhino:** comando `Scale`, con el origen como punto base y el factor
  de la tabla.
- **En Grasshopper:** componente `Scale` (pestaña **Transform**), con la
  curva como `Geometry`, el origen como `Center` y el factor como `Factor`.
  Conectar su salida a `Crv`.

### Elegir el tamaño de la pieza

El tamaño del muro lo define la curva, así que para cambiar la escala de la
pieza hay que escalar la curva. Para una **prueba corta** (por ejemplo, la primera
impresión de verificación), se puede usar un factor menor a 1: con 0.1 la pieza mide
una décima parte. Tener en cuenta que `D` y `S` se mantienen en milímetros
reales, por lo que al achicar mucho la curva conviene achicarlos también.

### Controlar el resultado

Antes de seguir, comprobar que el tamaño es el esperado:

1. Conectar la curva al componente `Length` (pestaña **Curve → Analysis**) y
   mirar el valor en un panel.

## Cómo usarlo

1. Preparar la curva en milímetros (sección anterior) y asignarla a `Crv`.
2. Conectar sliders a `D` y `S`.
3. Conectar `AllCurves` a un panel: tienen que aparecer 4 curvas planares.
4. Para continuar el recorrido, conectar `AllCurves` al componente `Slicer`
   (grupo **Trajectories**), que las extruye y las corta en capas.


## Archivos

| Archivo       | Contenido                                           |
|---------------|-----------------------------------------------------|
| `WallW.ghuser` | Componente listo para instalar                      |
| `wallW.py`     | Copia del código para leerlo en el repositorio      |



# WallZ / Muro Zigzag

Componente del grupo **2D Geometries** de Hornero. A partir de una curva que actúa como eje del muro, genera **tres cordones**: dos exteriores y uno interior con un patrón de zigzag cuadrado.

A diferencia de WallW, que utiliza dos cordones de relleno ondulados, WallZ genera un único cordón interior cuyos tramos longitudinales siguen la dirección de los offsets exteriores y se conectan mediante segmentos aproximadamente perpendiculares, generando un "zigzag".

## Entradas y salidas

| Parámetro | Nombre | Tipo | Unidad | Descripción |
|-----------|--------|------|--------|-------------|
| Entrada | `Crv` | Curva | - | Curva que representa el eje del muro. |
| Entrada | `D` | Número | mm | Distancia de los offsets exteriores respecto del eje. |
| Entrada | `WG` | Número | mm | Separación entre los cordones exteriores y el zigzag interior (*Wall Gap*). |
| Entrada | `L` | Número | mm | Longitud aproximada de cada tramo longitudinal antes de realizar una conexión. |
| Entrada | `R` | Número | mm | Radio de redondeo de las esquinas del zigzag. Suaviza las esquinas. |
| Salida | `AllCurves` | Lista de 3 curvas planares | - | Offset exterior positivo, offset exterior negativo y zigzag interior. |

## Cómo funciona

1. Toma la curva eje (`Crv`).
2. Construye los dos cordones exteriores mediante offsets a distancias `+D` y `-D`.
3. Calcula dos guías interiores auxiliares, desplazadas hacia el eje una distancia `WG` respecto de los offsets exteriores. Estas guías no forman parte de la geometría final.
4. Construye un único cordón interior alternando tramos longitudinales sobre ambas guías y conexiones transversales aproximadamente perpendiculares.
5. Redondea las esquinas del zigzag utilizando el radio `R`.
6. Devuelve las tres curvas, en este orden:

| Índice | Cordón |
|--------|--------|
| 0 | Offset exterior positivo |
| 1 | Offset exterior negativo |
| 2 | Zigzag interior |

## Parámetros geométricos

La posición de las guías interiores se determina mediante:

\[
D_{\text{int}} = D-WG
\]

Por ejemplo, si `D = 200 mm` y `WG = 30 mm`, las guías interiores se ubican a 170 mm del eje original. Esto genera una separación nominal de 30 mm respecto de los offsets exteriores.

| Parámetro | Efecto sobre la geometría |
|-----------|---------------------------|
| `D` | Controla el ancho total del muro. |
| `WG` | Controla la separación entre el zigzag y los cordones exteriores. |
| `L` | Controla la longitud de los tramos longitudinales. Valores mayores producen menos conexiones diagonales. |
| `R` | Controla el suavizado de las esquinas. |

**Importante:** `WG` debe ser mayor que cero y menor que `D`. Además, conviene elegir un valor de `R` que permita redondear las esquinas sin que el zigzag entre en contacto con los cordones exteriores.

## Preparar la curva: unidades y escala

Hornero interpreta **todo en milímetros**: la longitud de la curva y los parámetros `D`, `WG`, `L` y `R`. Si se dibuja en otra unidad, el muro sale del tamaño equivocado.

### Opción 1 (recomendada): trabajar en milímetros desde el inicio

1. En Rhino: **File → Properties → Units** y elegir **Millimeters**.
2. Dibujar la curva con las herramientas de Rhino (`Polyline`, `Curve`, `Arc`, `Circle`, etc.), preferentemente en la vista **Top**.
3. Asignarla al parámetro `Crv`.

### Opción 2: convertir una curva existente a milímetros

Escalar por el factor para convertirla a milímetros:

| Unidad de la curva | Factor |
|--------------------|--------|
| Centímetros | 10 |
| Metros | 1000 |
| Pulgadas | 25.4 |

Dos formas de hacerlo:

- **En Rhino:** comando `Scale`, con el origen como punto base y el factor de la tabla.
- **En Grasshopper:** componente `Scale` (pestaña **Transform**), con la curva como `Geometry`, el origen como `Center` y el factor como `Factor`. Conectar su salida a `Crv`.

### Elegir el tamaño de la pieza

El tamaño del muro lo define la curva, así que para cambiar la escala de la pieza hay que escalar la curva. Para una prueba corta, se puede utilizar un factor menor a 1.

Tener en cuenta que `D`, `WG`, `L` y `R` se mantienen en milímetros reales, por lo que al achicar mucho la curva conviene reducirlos proporcionalmente.

### Controlar el resultado

Antes de seguir, comprobar que el tamaño es el esperado:

1. Conectar la curva al componente `Length` (pestaña **Curve → Analysis**) y mirar el valor en un panel.

## Cómo usarlo

1. Preparar la curva en milímetros y asignarla a `Crv`.
2. Conectar sliders a `D`, `WG`, `L` y `R`.
3. Conectar `AllCurves` a un panel: tienen que aparecer **3 curvas planares**.
4. Verificar que el zigzag mantenga la separación respecto de los dos cordones exteriores.
5. Para continuar el recorrido, conectar `AllCurves` al componente `Slicer` (grupo **Trajectories**), que las extruye y las corta en capas.

## Archivos

| Archivo | Contenido |
|---------|-----------|
| `WallZ.ghuser` | Componente listo para instalar. |
| `wallZ.py` | Copia del código para leerlo en el repositorio. |

