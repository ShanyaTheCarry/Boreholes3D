import logging

log = logging.getLogger(__name__)

def export_geological_model(geo_model, formats=None, output_dir="3d_models"):
    """Универсальная функция экспорта геологической модели"""
    if formats is None:
        formats = ['stl']
    
    results = {}
    
    if 'stl' in formats:
        from .stl_exporter import export_surfaces_to_stl
        results['stl'] = export_surfaces_to_stl(geo_model, output_dir)
        if not results['stl']:
            log.info("Пробуем альтернативный метод экспорта...")
            from .stl_exporter import export_surfaces_to_stl_pyvista
            results['stl'] = export_surfaces_to_stl_pyvista(geo_model, output_dir)
    
    return results

def export_multiple_formats(geo_model, output_dir="3d_models"):
    """Экспорт в несколько форматов через PyVista"""
    try:
        import os
        import gempy_viewer as gpv
        import pyvista as pv
        
        os.makedirs(output_dir, exist_ok=True)
        results = {}
        
        log.info("🔄 Экспорт в несколько форматов...")
        
        plot_3d = gpv.plot_3d(
            geo_model,
            show_surfaces=True,
            show_data=False,
            show_lith=False,
            image=False,
            plotter_type='basic'
        )
        
        formats = {
            'stl': [],
            'obj': [],
            'ply': []
        }
        
        if hasattr(plot_3d, 'surface_poly') and plot_3d.surface_poly:
            for surface_name, surface_mesh in plot_3d.surface_poly.items():
                try:
                    clean_name = "".join(c for c in surface_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
                    clean_name = clean_name.replace(' ', '_')
                    
                    if surface_mesh is not None and surface_mesh.n_points > 0:
                        clean_mesh = surface_mesh.clean()
                        triangulated_mesh = clean_mesh.triangulate()
                        
                        for fmt in formats.keys():
                            filename = os.path.join(output_dir, f"{clean_name}.{fmt}")
                            triangulated_mesh.save(filename)
                            formats[fmt].append(filename)
                            
                        log.info(f"  ✓ {clean_name} (STL, OBJ, PLY)")
                        
                except Exception as e:
                    log.warning(f"  ✗ Ошибка при экспорте поверхности {surface_name}: {e}")
                    continue
        
        if hasattr(plot_3d, 'p'):
            plot_3d.p.close()
        
        results.update(formats)
        
        for fmt, files in formats.items():
            if files:
                log.info(f"✅ {fmt.upper()}: {len(files)} файлов")
            else:
                log.warning(f"⚠️ {fmt.upper()}: 0 файлов")
                
        return results
        
    except Exception as e:
        log.error(f"❌ Ошибка при экспорте в несколько форматов: {e}")
        return {}