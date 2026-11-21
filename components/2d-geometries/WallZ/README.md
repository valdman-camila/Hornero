# WallZ / Muro Zigzag

Componente del grupo **2D Geometries** de Hornero. A partir de una curva que actúa como eje del muro, genera **tres cordones**: dos exteriores y uno interior con un patrón de zigzag cuadrado.

A diferencia de WallW, que utiliza dos cordones de relleno ondulados, WallZ genera un único cordón interior cuyos tramos longitudinales siguen la dirección de los offsets exteriores y se conectan mediante segmentos aproximadamente perpendiculares, generando un patrón de zigzag.

El componente admite curvas abiertas y círculos, cada uno requiriendo un procedimiento específico para constuir el cordón interior.

## Entradas y salidas

| Parámetro | Nombre | Tipo | Unidad | Descripción |
|-----------|--------|------|--------|-------------|
| Entrada | `Crv` | Curva | - | Curva planar que define el eje del muro. Admite curvas abiertas y círculos. |
| Entrada | `D` | Número | mm | Distancia de los offsets exteriores respecto del eje. |
| Entrada | `WG` | Número | mm | Separación nominal entre los cordones exteriores y las guías del zigzag interior (*Wall Gap*). |
| Entrada | `L` | Número | mm | Longitud deseada de cada tramo longitudinal antes de realizar una conexión. En círculos se ajusta (se toma un valor cercano) para priorizar la uniformidad y permitir el cierre del recorrido. |
| Entrada | `R` | Número | mm | Radio de redondeo de las esquinas del zigzag. |
| Salida | `AllCurves` | Lista de 3 curvas planares | - | Offset exterior positivo, offset exterior negativo y zigzag interior. |

## Cómo funciona

1. Toma la curva eje (`Crv`).
2. Construye los dos cordones exteriores mediante offsets a distancias `+D` y `-D`.
3. Calcula dos guías interiores auxiliares, desplazadas hacia el eje una distancia `WG` respecto de los offsets exteriores. Estas guías no forman parte de la geometría final, su rol es "guiar" el cordón interior.
4. Construye un único cordón interior alternando tramos longitudinales sobre ambas guías y conexiones transversales aproximadamente perpendiculares.
5. Redondea las esquinas del zigzag utilizando el radio `R`. Con `R` = 0, las conexiones serían perpendiculares.
6. Devuelve las tres curvas, en este orden:

| Índice | Cordón |
|--------|--------|
| 0 | Offset exterior positivo |
| 1 | Offset exterior negativo |
| 2 | Zigzag interior |

### Generación de curvas abiertas

Cuando recibe una curva abierta, sigue este procedimiento:

1. Alinea la orientación de las dos guías interiores con la curva original.
2. Comienza el recorrido sobre una de las guías.
3. Avanza una distancia `L` siguiendo la guía actual.
4. Busca una conexión perpendicular hacia la otra guía.
5. Alterna entre ambas guías, repitiendo el procedimiento hasta alcanzar el extremo del recorrido.
6. Une los segmentos generados y redondea las esquinas utilizando `R`.

El resultado es una única curva interior abierta con un patrón de zigzag.

### Generación de círculos

Cuando recibe un círculo, utiliza un procedimiento específico para construir un zigzag circular continuo y cerrado:

1. Obtiene el centro, el plano y los radios de las dos guías interiores.
2. Calcula el radio promedio de ambas guías.
3. Determina la cantidad de avances a partir de la longitud deseada `L`. Se ajusta esta cantidad para que los avances tengan longitudes uniformes y el recorrido pueda completar una vuelta.
4. En lugar de avanzar una distancia fija sobre una curva, se calcula un incremento angular común para ambas guías. Por ejemplo, cada avance puede ser de 30°. 
5. Construye los tramos longitudinales como arcos circulares sobre las guías interiores.
6. Genera conexiones radiales entre ambas guías, alternando entre ellas durante todo el recorrido.
7. Une todos los segmentos para obtener una única curva cerrada.
8. Redondea las esquinas utilizando el radio `R`.

A diferencia de las curvas abiertas, en los círculos no se utiliza `L` como una longitud estricta. Se prioriza la uniformidad de los tramos y el cierre del recorrido, por lo que su longitud real puede diferir un poco del valor solicitado.

## Parámetros geométricos

La posición de las guías interiores se determina mediante:

$$
D_{\text{int}} = D - WG
$$

Por ejemplo, si `D = 200 mm` y `WG = 30 mm`, las guías interiores se ubican a 170 mm del eje original. Esto genera una separación nominal de 30 mm respecto de los offsets exteriores.

| Parámetro | Efecto sobre la geometría |
|-----------|---------------------------|
| `D` | Controla la distancia de los offsets respecto del eje original y, por lo tanto, el ancho total del muro. |
| `WG` | Controla la separación entre las guías del zigzag y los cordones exteriores. |
| `L` | Controla la longitud de los tramos longitudinales y la cantidad de conexiones. En círculos se ajusta para mantener la uniformidad del patrón. |
| `R` | Controla el redondeo de las esquinas del zigzag. |

**Importante:**

- `WG` debe ser mayor que cero y menor que `D`.
- Conviene elegir un valor de `R` que permita redondear las esquinas sin que el zigzag entre en contacto con los cordones exteriores.
- En círculos, la cantidad de avances se ajusta para priorizar la uniformidad del patrón y conseguir un recorrido cerrado.
- El radio `R` debe ser compatible con las dimensiones de los tramos y las conexiones para evitar deformaciones excesivas.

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
5. Si se utiliza un círculo, comprobar que el zigzag forme una única curva cerrada y que sus tramos mantengan una distribución uniforme.
6. Para continuar el recorrido, conectar `AllCurves` al componente `WallSlicer` (grupo **3d-geometries**), que las extruye y las corta en capas.

## Archivos

| Archivo | Contenido |
|---------|-----------|
| `WallZ.ghuser` | Componente listo para instalar. |
| `WallZ.py` | Copia del código para leerlo en el repositorio. |
