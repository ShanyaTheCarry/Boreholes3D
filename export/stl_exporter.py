import os
import logging
import gempy_viewer as gpv
import pyvista as pv
import math
import numpy as np

log = logging.getLogger(__name__)

def export_surfaces_to_stl(geo_model, output_dir="3d_models"):
    """Экспорт поверхностей GemPy в STL через PyVista"""
    try:
        os.makedirs(output_dir, exist_ok=True)
        exported_files = []
        
        log.info("📤 Экспорт поверхностей в STL через PyVista...")
        
        # 🔥 ЛОГИРОВАНИЕ ИНФОРМАЦИИ О ПОВЕРХНОСТЯХ
        log.info(f"  Всего поверхностей в модели: {len(geo_model.structural_frame.structural_elements)}")
        for i, element in enumerate(geo_model.structural_frame.structural_elements):
            log.info(f"    {i+1}. {element.name}")
        
        plot_3d = gpv.plot_3d(
            geo_model,
            show_surfaces=True,
            show_data=False,
            show_lith=False,
            image=False,
            plotter_type='basic'
        )
        
        if hasattr(plot_3d, 'surface_poly') and plot_3d.surface_poly:
            for surface_name, surface_mesh in plot_3d.surface_poly.items():
                try:
                    clean_name = "".join(c for c in surface_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
                    clean_name = clean_name.replace(' ', '_')
                    
                    stl_file = os.path.join(output_dir, f"{clean_name}.stl")
                    
                    if surface_mesh is not None and surface_mesh.n_points > 0:
                        clean_mesh = surface_mesh.clean()
                        triangulated_mesh = clean_mesh.triangulate()
                        
                        triangulated_mesh.save(stl_file)
                        exported_files.append(stl_file)
                        log.info(f"  ✓ {clean_name}.stl ({triangulated_mesh.n_points} точек, {triangulated_mesh.n_faces} граней)")
                    else:
                        log.warning(f"  ✗ Пустой меш для поверхности {clean_name}")
                        
                except Exception as e:
                    log.warning(f"  ✗ Ошибка при экспорте поверхности {surface_name}: {e}")
                    continue
        
        elif hasattr(plot_3d, 'surface_actors') and plot_3d.surface_actors:
            for surface_name, actor in plot_3d.surface_actors.items():
                try:
                    if hasattr(actor, 'mapper') and hasattr(actor.mapper, 'dataset'):
                        surface_mesh = actor.mapper.dataset
                        
                        clean_name = "".join(c for c in surface_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
                        clean_name = clean_name.replace(' ', '_')
                        
                        stl_file = os.path.join(output_dir, f"{clean_name}.stl")
                        
                        if surface_mesh.n_points > 0:
                            clean_mesh = surface_mesh.clean()
                            triangulated_mesh = clean_mesh.triangulate()
                            
                            triangulated_mesh.save(stl_file)
                            exported_files.append(stl_file)
                            log.info(f"  ✓ {clean_name}.stl ({triangulated_mesh.n_points} точек, {triangulated_mesh.n_faces} граней)")
                        else:
                            log.warning(f"  ✗ Пустой меш для поверхности {clean_name}")
                            
                except Exception as e:
                    log.warning(f"  ✗ Ошибка при экспорте поверхности {surface_name}: {e}")
                    continue
        
        if hasattr(plot_3d, 'p'):
            plot_3d.p.close()
        
        if exported_files:
            log.info(f"✅ Успешно экспортировано {len(exported_files)} файлов STL")
        else:
            log.warning("⚠️ Не удалось экспортировать ни одного STL файла")
            
        return exported_files
        
    except Exception as e:
        log.error(f"❌ Ошибка при экспорте через PyVista: {e}")
        return []

def export_surfaces_to_stl_backup(geo_model, output_dir="3d_models"):
    """Резервный метод экспорта через решения GemPy"""
    try:
        os.makedirs(output_dir, exist_ok=True)
        exported_files = []
        
        log.info("🔄 Резервный экспорт STL...")
        
        for i, surface_mesh in enumerate(geo_model.solutions.dc_meshes):
            try:
                # Получаем имя поверхности
                if i < len(geo_model.structural_frame.structural_elements):
                    surface_name = geo_model.structural_frame.structural_elements[i].name
                else:
                    surface_name = f"layer_{i}"
                
                clean_name = "".join(c for c in surface_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
                clean_name = clean_name.replace(' ', '_')
                
                stl_file = os.path.join(output_dir, f"{clean_name}.stl")
                
                # Преобразуем DualContouringMesh в PyVista
                vertices = surface_mesh.vertices
                if len(vertices) == 0:
                    continue
                
                real_vertices = geo_model.input_transform.apply_inverse(vertices)
                
                # Создаем полидату из вершин
                point_cloud = pv.PolyData(real_vertices)
                
                # Реконструируем поверхность
                if point_cloud.n_points >= 3:
                    surface = point_cloud.reconstruct_surface()
                    if surface.n_faces > 0:
                        surface.save(stl_file)
                        exported_files.append(stl_file)
                        log.info(f"  ✓ {clean_name}.stl (резервный метод)")
                
            except Exception as e:
                log.warning(f"  ✗ Ошибка резервного экспорта {i}: {e}")
                continue
        
        return exported_files
        
    except Exception as e:
        log.error(f"❌ Ошибка резервного экспорта: {e}")
        return []

def export_surfaces_to_stl_pyvista(geo_model, output_dir="3d_models"):
    """Экспорт поверхностей через PyVista"""
    try:
        os.makedirs(output_dir, exist_ok=True)
        exported_files = []
        
        log.info(f"Экспорт поверхностей через PyVista...")
        
        for i, surface_mesh in enumerate(geo_model.solutions.dc_meshes):
            try:
                # Получаем имя поверхности
                if i < len(geo_model.structural_frame.structural_elements):
                    surface_name = geo_model.structural_frame.structural_elements[i].name
                else:
                    surface_name = f"layer_{i}"
                
                # Очищаем имя для файла
                clean_name = "".join(c for c in surface_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
                clean_name = clean_name.replace(' ', '_')
                
                # Создаем файл STL
                stl_file = os.path.join(output_dir, f"{clean_name}.stl")
                
                # Получаем вершины и преобразуем их
                vertices = surface_mesh.vertices
                
                if len(vertices) == 0:
                    log.warning(f"  ✗ Нет вершин для поверхности {clean_name}")
                    continue
                
                # Преобразуем вершины обратно в реальные координаты
                real_vertices = geo_model.input_transform.apply_inverse(vertices)
                
                # Получаем грани
                if hasattr(surface_mesh, 'triangles') and len(surface_mesh.triangles) > 0:
                    triangles = surface_mesh.triangles
                elif hasattr(surface_mesh, 'faces') and len(surface_mesh.faces) > 0:
                    triangles = surface_mesh.faces
                else:
                    log.warning(f"  ⚠️ Нет треугольников для {clean_name}, пропускаем")
                    continue
                
                # Создаем PyVista mesh
                faces = []
                for triangle in triangles:
                    if len(triangle) == 3:
                        faces.append(3)
                        faces.extend(triangle)
                
                if faces:
                    # Создаем полидату
                    poly = pv.PolyData(real_vertices, faces)
                    
                    # Сохраняем в STL
                    poly.save(stl_file)
                    exported_files.append(stl_file)
                    log.info(f"  ✓ {clean_name}.stl ({len(real_vertices)} вершин)")
                else:
                    log.warning(f"  ✗ Не удалось создать грани для {clean_name}")
                
            except Exception as e:
                log.warning(f"  ✗ Ошибка при экспорте поверхности {i}: {e}")
                continue
        
        log.info(f"✅ Экспорт через PyVista завершен. Создано файлов: {len(exported_files)}")
        return exported_files
        
    except Exception as e:
        log.error(f"❌ Ошибка при экспорте через PyVista: {e}")
        return []