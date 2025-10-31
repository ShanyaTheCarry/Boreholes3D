import logging
import os

log = logging.getLogger(__name__)

def create_visualizations(geo_model, df):
    """Создание визуализаций с каркасными слоями GemPy"""
    try:
        import matplotlib.pyplot as plt
        import gempy_viewer as gpv
        
        log.info("Создание визуализаций...")
        
        # 2D разрез через центр БЕЗ ЗАЛИВКИ
        try:
            p2d = gpv.plot_2d(
                geo_model, 
                direction='y', 
                cell_number=15, 
                show_data=True,
                show_boundaries=True,
                show_lith=False
            )
            
            plt.title("2D разрез через центр модели (только контуры)", fontsize=14)
            plt.savefig("quick_center_section.png", dpi=200, bbox_inches='tight')
            plt.close()
            log.info("Создан 2D разрез без заливки")
        except Exception as e:
            log.warning("Не удалось создать 2D разрез: %s", e)
        
        # 🔥 ПОШАГОВАЯ 3D ВИЗУАЛИЗАЦИЯ СЛОЕВ
        create_step_by_step_visualization(geo_model, df)
        
    except Exception as e:
        log.warning("Не удалось создать визуализации: %s", e)

def create_step_by_step_visualization(geo_model, df):
    """Пошаговая визуализация слоев сверху вниз"""
    try:
        import gempy_viewer as gpv
        import pyvista as pv
        
        log.info("Создание пошаговой 3D визуализации...")
        
        # Получаем список всех поверхностей (исключаем basement)
        surfaces = [element for element in geo_model.structural_frame.structural_elements if element.name != 'basement']
        
        # Сортируем поверхности по средней Z-координате (сверху вниз)
        surface_depths = {}
        for surface in surfaces:
            surface_points = geo_model.surface_points.df[geo_model.surface_points.df['surface'] == surface.name]
            if len(surface_points) > 0:
                avg_z = surface_points['Z'].mean()
                surface_depths[surface.name] = avg_z
        
        # Сортируем поверхности по Z (сверху вниз)
        sorted_surfaces = sorted(surfaces, key=lambda x: surface_depths.get(x.name, 0), reverse=True)
        
        log.info(f"📊 Будут показаны {len(sorted_surfaces)} слоев в порядке сверху вниз:")
        for i, surface in enumerate(sorted_surfaces, 1):
            depth = surface_depths.get(surface.name, 0)
            log.info(f"  {i}. {surface.name} (Z≈{depth:.1f})")
        
        # 🔥 ВИЗУАЛИЗАЦИЯ КАЖДОГО СЛОЯ ПО ОТДЕЛЬНОСТИ
        for i, surface in enumerate(sorted_surfaces, 1):
            try:
                log.info(f"🔄 Создание визуализации для слоя {i}/{len(sorted_surfaces)}: {surface.name}")
                
                plot_3d = gpv.plot_3d(
                    geo_model,
                    show_surfaces=[surface.name],  # Показываем только текущий слой
                    show_data=False,
                    image=False,
                    plotter_type='basic',
                    show_lith=False,
                    show_scalar=False
                )
                
                plotter = plot_3d.p
                plotter.set_background('white')
                plotter.show_axes()
                plotter.add_axes(
                    line_width=4,
                    color='black',
                    cone_radius=0.3,
                    shaft_length=0.8
                )
                
                # Настраиваем каркасное отображение для текущего слоя
                try:
                    if hasattr(plot_3d, 'surface_actors'):
                        for surface_name, actor in plot_3d.surface_actors.items():
                            if hasattr(actor, 'GetProperty'):
                                actor.GetProperty().SetRepresentationToWireframe()
                                actor.GetProperty().SetLineWidth(3.0)
                                actor.GetProperty().SetColor(0.2, 0.2, 0.8)
                except Exception as actor_error:
                    log.warning(f"Не удалось настроить каркасное отображение: {actor_error}")
                
                # Добавляем точки скважин для этого слоя
                from .three_d import add_borehole_points_for_layer
                add_borehole_points_for_layer(plotter, df, surface.name)
                
                plotter.camera_position = [(1, 1, 1), (0, 0, 0), (0, 0, 1)]
                plotter.add_text(f"Слой {i}: {surface.name}\nZ≈{surface_depths.get(surface.name, 0):.1f} м", 
                               position='upper_left', font_size=12, color='black')
                
                # Сохраняем изображение для этого слоя
                os.makedirs("layer_visualizations", exist_ok=True)
                screenshot_file = f"layer_visualizations/layer_{i:02d}_{surface.name}.png"
                plotter.screenshot(screenshot_file)
                
                log.info(f"  ✅ Создан файл: {screenshot_file}")
                
                # Показываем окно с текущим слоем
                log.info(f"  👁️ Открывается окно с слоем: {surface.name}")
                plotter.show()
                
                # Закрываем plotter перед следующим
                plotter.close()
                
            except Exception as e:
                log.warning(f"  ❌ Ошибка при визуализации слоя {surface.name}: {e}")
                continue
        
        # 🔥 ФИНАЛЬНАЯ ВИЗУАЛИЗАЦИЯ ВСЕХ СЛОЕВ ВМЕСТЕ
        log.info("🎯 Создание финальной визуализации всех слоев вместе...")
        
        plot_3d_final = gpv.plot_3d(
            geo_model,
            show_surfaces=True,
            show_data=False,
            image=False,
            plotter_type='basic',
            show_lith=False,
            show_scalar=False
        )
        
        plotter_final = plot_3d_final.p
        plotter_final.set_background('white')
        plotter_final.show_axes()
        plotter_final.add_axes(
            line_width=4,
            color='black',
            cone_radius=0.3,
            shaft_length=0.8
        )
        
        # Настраиваем каркасное отображение для всех поверхностей
        try:
            if hasattr(plot_3d_final, 'surface_actors'):
                for surface_name, actor in plot_3d_final.surface_actors.items():
                    if hasattr(actor, 'GetProperty'):
                        actor.GetProperty().SetRepresentationToWireframe()
                        actor.GetProperty().SetLineWidth(2.0)
                        # Разные цвета для разных слоев
                        if surface_name in surface_depths:
                            depth_ratio = (surface_depths[surface_name] - min(surface_depths.values())) / (max(surface_depths.values()) - min(surface_depths.values()))
                            color = [depth_ratio, 0.5, 1 - depth_ratio]  # От синего к красному
                            actor.GetProperty().SetColor(color)
        except Exception as actor_error:
            log.warning(f"Не удалось настроить каркасное отображение: {actor_error}")
        
        from .three_d import add_borehole_points_to_3d
        add_borehole_points_to_3d(plotter_final, df)
        
        plotter_final.camera_position = [(1, 1, 1), (0, 0, 0), (0, 0, 1)]
        plotter_final.add_text("ВСЕ СЛОИ ВМЕСТЕ", 
                             position='upper_left', font_size=14, color='black')
        
        # Сохраняем финальное изображение
        final_screenshot = "layer_visualizations/all_layers_together.png"
        plotter_final.screenshot(final_screenshot)
        log.info(f"✅ Создан финальный файл: {final_screenshot}")
        
        log.info("👁️ Открывается финальное окно со всеми слоями...")
        plotter_final.show()
        
        log.info("🎉 Пошаговая визуализация завершена!")
        log.info("📁 Результаты в папке: layer_visualizations/")
        
    except Exception as e:
        log.warning(f"Не удалось создать пошаговую визуализацию: %s", e)