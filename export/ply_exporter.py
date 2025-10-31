import os
import numpy as np
import logging
from config import SMOOTHING_ITERATIONS

log = logging.getLogger(__name__)

def export_surfaces_to_ply(geo_model, output_dir="3d_models", smoothing_iterations=SMOOTHING_ITERATIONS):
    """Экспорт поверхностей GemPy в PLY формат со сглаживанием"""
    try:
        os.makedirs(output_dir, exist_ok=True)
        exported_files = []
        
        log.info(f"Экспорт поверхностей в PLY со сглаживанием...")
        
        smoothed_count = smooth_surfaces(geo_model, smoothing_iterations)
        
        for i, surface_mesh in enumerate(geo_model.solutions.dc_meshes):
            try:
                if i < len(geo_model.structural_frame.structural_elements):
                    surface_name = geo_model.structural_frame.structural_elements[i].name
                else:
                    surface_name = f"layer_{i}"
                
                clean_name = "".join(c for c in surface_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
                clean_name = clean_name.replace(' ', '_')
                
                ply_file = os.path.join(output_dir, f"{clean_name}.ply")
                
                vertices = surface_mesh.vertices
                
                if len(vertices) > 0:
                    faces = None
                    if hasattr(surface_mesh, 'faces') and len(surface_mesh.faces) > 0:
                        faces = surface_mesh.faces
                    elif hasattr(surface_mesh, 'edges') and len(surface_mesh.edges) > 0:
                        faces = generate_faces_from_edges(surface_mesh.edges, vertices)
                    
                    if faces and len(faces) > 0:
                        create_ply_with_faces(vertices, faces, ply_file)
                        log.info(f"  ✓ {clean_name}.ply ({len(vertices)} вершин, {len(faces)} граней)")
                    else:
                        create_ply_point_cloud(vertices, ply_file)
                        log.info(f"  ✓ {clean_name}.ply ({len(vertices)} вершин, облако точек)")
                    
                    exported_files.append(ply_file)
                else:
                    log.warning(f"  ✗ Нет вершин для поверхности {clean_name}")
                
            except Exception as e:
                log.warning(f"  ✗ Ошибка при экспорте поверхности {i}: {e}")
                continue
        
        log.info(f"✅ Экспорт в PLY завершен. Создано файлов: {len(exported_files)}")
        log.info(f"✅ Сглажено поверхностей: {smoothed_count}")
        return exported_files
        
    except Exception as e:
        log.error(f"❌ Ошибка при экспорте в PLY: {e}")
        return []

# ... остальные PLY экспортные функции и функции сглаживания