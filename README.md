# Hornero

Hornero es un conjunto de componentes open source para Grasshopper que ayuda a diseñar y preparar trayectorias de impresión 3D de gran escala. El proyecto está pensado para experimentar con geometrías y materiales sustentables, incluidas mezclas a base de tierra; genera geometría y G-code, pero no sustituye la configuración, calibración ni validación de la impresora.

Proyecto Final de Carrera, Licenciatura en Tecnología Digital (2026)  
Proponente: Félix Raspall

## Autores
- Maximiliano Runnacles
- Manuel Señaris
- Camila Nicole Valdman

## Componentes

Los componentes están organizados según la etapa del flujo de trabajo:

| Grupo | Componente | Función |
|---|---|---|
| **2D Geometries** | `WallW` | Genera dos cordones exteriores y dos cordones interiores ondulados a partir de uno o más perfiles. |
| **2D Geometries** | `WallZ` | Genera dos cordones exteriores y un cordón interior en zigzag. |
| **3D Geometries** | `WallSlicer` | Extruye un nivel de curvas a la altura indicada y lo corta en capas. |
| **3D Geometries** | `DomeSlicer` | Crea superficies entre perfiles a distintas alturas y las corta en capas. |
| **Printing** | `Discretize` | Convierte curvas de capa en puntos y marca los movimientos de impresión y de traslado. |
| **Printing** | `GCodeWriter` | Genera G-code a partir de puntos y banderas de impresión. |
| **Printing** | `Simulator` | Visualiza el avance de una trayectoria y un modelo simplificado de impresora. |

### Flujo general

1. Crear perfiles planos con `WallW` o `WallZ`.
2. Para un muro de sección constante, conectar un solo nivel de curvas a `WallSlicer` y definir `WallHeight` y `LayerHeight`. Para una forma que varía en altura, preparar perfiles a distintas cotas Z, mantener el mismo orden de curvas en cada nivel y conectarlos a `DomeSlicer`.
3. Conectar su salida `Layers` a `Discretize`.
4. Conectar `FlatPoints` y `PrintFlag` a `GCodeWriter` para generar un archivo, o a `Simulator` para visualizar el recorrido.

`WallSlicer` recibe las curvas de un solo nivel. `DomeSlicer` recibe varios niveles y requiere la misma cantidad y orden de curvas en cada uno para construir los lofts correctamente.

## Requisitos

- Rhino 8 con Grasshopper.
- Los componentes están implementados en Python para el entorno de Rhino/Grasshopper.
- Las distancias geométricas y velocidades de impresión se expresan en milímetros y mm/min, respectivamente.

## Instalación

Consulta la [página de Hornero en Food4Rhino](https://www.food4rhino.com/en/app/hornero) para obtener la versión publicada y sus instrucciones de instalación.

También se pueden instalar los objetos de Grasshopper manualmente:

1. Descargar los archivos `.ghuser` desde [`Hornero/`](./Hornero/) o desde la carpeta del componente correspondiente en [`components/`](./components/).
2. En Grasshopper, abrir **File → Special Folders → User Objects Folder**.
3. Copiar allí los archivos `.ghuser`.
4. Reiniciar Grasshopper y buscar la pestaña **Hornero**.

Para inspeccionar o modificar el código, abrir los archivos `.py` junto a cada componente. Los archivos `.ghuser` son los objetos listos para usar en Grasshopper.

## Documentación de componentes

- [WallW](./components/2d-geometries/WallW/README.md)
- [WallZ](./components/2d-geometries/WallZ/README.md)
- [WallSlicer](./components/3d-geometries/WallSlicer/README.md)
- [DomeSlicer](./components/3d-geometries/DomeSlicer/README.md)
- [Discretize](./components/printing/Discretize/README.md)
- [GCodeWriter](./components/printing/GCodeWriter/README.md)
- [Simulator](./components/printing/Simulator/README.md)

## Unidades y uso seguro

Trabaja en milímetros desde el inicio y comprueba las dimensiones de la geometría antes de generar el recorrido. Revisa el G-code y los límites de la máquina antes de imprimir. Las opciones de homing, cebado, estacionamiento y verificación del área de impresión dependen de la máquina y deben configurarse explícitamente en `GCodeWriter`; no se activan todas por defecto.

## Código y contribuciones

El código fuente de cada componente está en su carpeta bajo [`components/`](./components/). Guarda los ejemplos que agregues en `examples/`. Antes de agregar un componente, incluye su `.ghuser`, el `.py` y un README con entradas, salidas, unidades y pasos de uso.
