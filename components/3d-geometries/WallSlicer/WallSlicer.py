import Rhino.Geometry as rg
import rhinoscriptsyntax as rs
import System

# Lista con las trayectorias de todas las capas
Layers = []

# Hallar a donde apunta el Guid si se recibe Guid (lista de curvas)
def parse_curves(input_data):
    if input_data is None:
        return []
    
    # Input es un elemento (Guid o Curva directa)
    if isinstance(input_data, (System.Guid, rg.Curve)):
        items = [input_data]
    else:
        # Input es lista
        items = input_data

    clean_curves = []
    for item in items:
        if item is not None:
            # Input Guid, convertir a Curve
            if isinstance(item, System.Guid):
                crv = rs.coercecurve(item)
            else:
                crv = item
                
            if crv is not None and isinstance(crv, rg.Curve):
                clean_curves.append(crv)
                
    return clean_curves

# Inputs no nulos
if AllCurves is not None and WallHeight is not None and LayerHeight is not None and LayerHeight > 0:
    # 1. Extruir curvas: toma las curvas bidimensionales
    # y las levanta verticalmente en el espacio 3D para
    # convertirlas en las superficies del muro

    # Generar vector 3D (define como va a ser la transformacion mediante la altura total)
    # y lista de superficies 3D
    ext_vector = rg.Vector3d(0, 0, WallHeight)
    surfs = []

    curves_list = parse_curves(AllCurves)

    for crv in curves_list:
        if crv is not None:
            # Agarrar curva actual (crv) y estirarla siguiendo 
            # direccion y dist dictadas por ext_vector
            extrusion = rg.Surface.CreateExtrusion(crv, ext_vector)
            if extrusion is not None:
                # Transformar extrusion en Brep (Boundary Representation)
                # formato de superficies para despues realizar el slicing
                brep = extrusion.ToBrep()
                if brep is not None:
                    # Guardar superficie
                    surfs.append(brep)
    
    # 2. Marcar limites de altura -> Bounding Box
    # Generar caja envolvente que encierra a todas las superficies
    bbox = rg.BoundingBox.Empty
    for s in surfs:
        # Calcular caja delimitadora individual y combinar con
        # caja principal
        bbox.Union(s.GetBoundingBox(True))

    # Terminar con una caja tridimensional que abarca el espacio
    # total ocupado por el muro. Con esta info, el script puede
    # obtener las coordenadas para el slicing.

    if bbox.IsValid and surfs:
        start_z = bbox.Min.Z
        end_z = start_z + WallHeight

        # 3. Generar slicing
        # Empezar en la primera altura de capa
        current_z = start_z + LayerHeight

        while current_z <= end_z:
            # Crear plano horizontal de corte en la altura actual (Z)
            plane = rg.Plane(rg.Point3d(0, 0, current_z), rg.Vector3d.ZAxis)

            # Intersectar cada superficie del muro con el plano horizontal
            for s in surfs:
                success, curves, points = rg.Intersect.Intersection.BrepPlane(s, plane, 0.01)
                
                # Generar figura en el perímetro del corte
                # Extraer forma geometrica y guardar en lista
                if success and curves:
                    for crv in curves:
                        if crv is not None:
                            Layers.append(crv)
                            
            current_z += LayerHeight