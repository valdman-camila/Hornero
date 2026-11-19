# WallW / Muro

Componente del grupo **2D Geometries** de Hornero. A partir de una curva que actúa como eje del muro, genera los **cuatro cordones** que se imprimen en cada capa: exterior, interior y dos de relleno.

El componente admite curvas abiertas y cerradas, incluyendo círculos. Según el tipo de curva recibido, utiliza distintos procedimientos para generar los cordones de relleno.

## Entradas y salidas

| Parámetro | Nombre | Tipo | Unidad | Descripción |
|-----------|--------|------|--------|-------------|
| Entrada | `Crv` | Curva | - | Curva que define la geometría del muro. Puede ser abierta o cerrada, incluyendo círculos. |
| Entrada | `D` | Número | mm | Distancia de offset entre la curva original y cada uno de los dos offsets. |
| Entrada | `S` | Número | mm | Determina la separación deseada entre los puntos distribuidos sobre los offsets. Se prioriza la uniformidad de las ondas, por lo que la separación real puede ajustarse ligeramente. |
| Entrada | `CPD` | Número | - | Se utiliza únicamente con círculos. Determina proporcionalmente la distancia de los puntos de control respecto de los extremos de cada segmento Bézier. Valores mayores generan curvas más suaves y abiertas. Se recomienda utilizar valores entre 0.01 y 0.40. Valor por defecto: 0.15. |
| Salida | `AllCurves` | Lista de 4 curvas | - | Devuelve dos offsets y dos curvas interiores entrelazadas. |

## Cómo funciona

1. Toma la curva de entrada (`Crv`).
2. Construye los cordones **exterior** e **interior** a ambos lados del eje, utilizando la distancia `D`.
3. Genera **dos cordones de relleno** entre ambos offsets.
4. Devuelve las cuatro curvas en el siguiente orden:

| Índice | Cordón |
|--------|--------|
| 0 | Exterior |
| 1 | Interior |
| 2 | Relleno 1 |
| 3 | Relleno 2 |

### Generación de curvas abiertas

Cuando recibe una curva abierta, sigue estos pasos:

1. Calcula la cantidad de divisiones a partir de la longitud de la curva y el parámetro `S`.
2. Divide ambos offsets en puntos.
3. Intercala los puntos de ambos offsets mediante una operación **Weave / Dispatch**.
4. Genera las dos curvas interiores mediante interpolación de puntos.

### Generación de círculos

Cuando recibe un círculo, utiliza un procedimiento especial para generar ondas cerradas y uniformes:

1. Obtiene el centro, el plano y los radios de los dos offsets.
2. Calcula la cantidad de divisiones a partir de las longitudes de ambos offsets y el parámetro `S`. Se utiliza una cantidad par de divisiones para mantener parejo el patrón de las ondas.
3. Distribuye uniformemente puntos sobre ambas circunferencias, utilizando sus posiciones angulares.
4. Intercala los puntos de ambos offsets mediante **Weave / Dispatch**, formando dos secuencias cíclicas.
5. Construye segmentos Bézier cúbicos entre puntos consecutivos. Los puntos de control se ubican siguiendo las tangentes circunferenciales.
6. Utiliza `CPD` para determinar la distancia de los puntos de control y, por lo tanto, influir en la forma de las ondas.
7. Une los segmentos para obtener dos curvas interiores cerradas.

Para más información, consultar sobre [Curvas de Bézier](https://es.wikipedia.org/wiki/Curva_de_B%C3%A9zier). En este caso, se utilizan curvas cúbicas. 

## Preparar la curva: unidades y escala

Hornero interpreta **todo en milímetros**: la longitud de la curva y los parámetros `D` y `S`. Si se dibuja en otra unidad, el muro sale del tamaño equivocado. Por ejemplo, una curva de 300 unidades dibujada en un archivo en centímetros se lee como 300 mm, no como 300 cm.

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

El tamaño del muro lo define la curva, así que para cambiar la escala de la pieza hay que escalar la curva. Para una **prueba corta** (por ejemplo, la primera impresión de verificación), se puede usar un factor menor a 1: con 0.1 la pieza mide una décima parte. Tener en cuenta que `D` y `S` se mantienen en milímetros reales, por lo que al achicar mucho la curva conviene achicarlos también.

### Controlar el resultado

Antes de seguir, comprobar que el tamaño es el esperado:

1. Conectar la curva al componente `Length` (pestaña **Curve → Analysis**) y mirar el valor en un panel.

## Cómo usarlo

1. Preparar la curva en milímetros (sección anterior) y asignarla a `Crv`.
2. Conectar sliders a `D` y `S`.
3. Si se utiliza un círculo, conectar también un slider a `ControlPointFactor`. Su valor por defecto recomendado es `0.15`.
4. Conectar `AllCurves` a un panel: tienen que aparecer 4 curvas planares.
5. Para continuar el recorrido, conectar `AllCurves` al componente `Slicer` (grupo **Trajectories**), que las extruye y las corta en capas.

## Archivos

| Archivo | Contenido |
|---------|-----------|
| `WallW.ghuser` | Componente listo para instalar |
| `wallW.py` | Copia del código para leerlo en el repositorio |
