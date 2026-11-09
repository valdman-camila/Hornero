# Hornero

Componentes open-source de Grasshopper para generar trayectorias de impresión
3D de gran escala con materiales sustentables (mezclas a base de tierra).

**Proyecto Final de Carrera, Licenciatura en Tecnología Digital (2026)**

**Tutor:** Félix Raspall  


## ¿Qué es?

Hornero reúne componentes de Grasshopper, escritos en Python 3, que
convierten una geometría simple en trayectorias de impresión. Cada figura
(por ejemplo, el muro) incluye parámetros controlables por el usuario, como
la altura o el espesor, y produce una lista de puntos lista para generar
G-code.

La mayoría del software para generar trayectorias es cerrado u orientado a la
industria. Hornero busca que diseñadores e investigadores puedan experimentar
con materiales nuevos, leyendo y modificando el código.

## Cómo está organizado el plug-in
 
Al instalarlo, Grasshopper muestra una pestaña llamada **Hornero**. Sus
componentes están agrupados según la etapa del recorrido en la que actúan:
 
| Grupo             | Qué hace                                         | Componentes        |
|-------------------|--------------------------------------------------|--------------------|
| **2D Geometries**       | Genera la geometría a partir de una curva  | `WallW`, `WallZ`  |
| **3D Geometries**  | Corta la figura en capas y la convierte en puntos   | `WallSlicer`, `Discretize` |
| **Printing**  | Corta la figura en capas y la convierte en puntos   | `Discretize`, `GCodeWriter`, `Simulator` |

## Figuras disponibles

| Figura | Componentes                   | Estado |
|--------|-------------------------------|--------|
| Wall (Muro)   | `WallW`, `WallZ`, `WallSlicer`, `Discretize` | En revisión |
| [...]  | [...]                         | En proceso |
| Dome (Domo) | [...]                         | En proceso |

Cada figura tiene su documentación en `components/[figura]/README.md`.
## Instalación

Requisitos: Rhino 8 con Grasshopper.

### Opción A: descarga directa 

1. Descargar los archivos `.ghuser` de la figura deseada desde
   `components/[grupo]/[figura]/`.
2. En Grasshopper, abrir **File → Special Folders → User Objects Folder**.
3. Copiar los `.ghuser` en esa carpeta.
4. Reniciar Grasshopper. Los componentes deberían aparecer en la pestaña del Plug-in **Hornero**.

Para ver o modificar el código, hacer doble clic sobre el componente en el
lienzo. También se puede ver directamente en este repositorio, en los `.py`
de cada carpeta.

### Opción B: instalación desde Rhino

[Pasos del Package Manager, requiere publicar el plug-in.] No
permite editar el código desde Rhino.



## Ejemplos

En [`examples/`](ejemplos/) hay figuras generadas con el proyecto, con su
archivo de Rhino  y las curvas de entrada.


## Cómo agregar una figura nueva al repositorio

1. Crear `.../[figura]/` con los `.ghuser` y una copia del código.
2. Documentar inputs, outputs y unidades en su README.
3. Agregar un ejemplo en `examples/[figura]/`.


