import pandas as pd
import os
import logging
import gempy as gp
import gempy_viewer as gpv
import matplotlib.pyplot as plt

log = logging.getLogger(__name__)

def create_2d_cross_sections_fast(geo_model, df):
    """Быстрое создание 2D разрезов БЕЗ ЗАЛИВКИ"""
    try:
        log.info("Создание быстрых 2D разрезов БЕЗ ЗАЛИВКИ...")
        
        os.makedirs("2d_sections", exist_ok=True)
        
        plot_2d = gpv.plot_2d(
            geo_model,
            direction=['x', 'y'],
            cell_number=[10, 10],
            show_data=False,
            show_boundaries=True,
            show_lith=False,
            legend=True
        )
        
        plt.suptitle("Быстрые 2D разрезы модели (только контуры)")
        plt.savefig("2d_sections/quick_sections_no_fill.png", dpi=200, bbox_inches='tight')
        plt.close()
        
        log.info("Быстрые 2D разрезы без заливки созданы: 2d_sections/quick_sections_no_fill.png")
        
    except Exception as e:
        log.warning("Не удалось создать 2D разрезы: %s", e)

def create_cross_sections(geo_model, df: pd.DataFrame):
    """Создание упрощенных разрезов по осям X и Y"""
    try:
        log.info("Создание упрощенных разрезов по осям...")
        
        os.makedirs("geological_sections", exist_ok=True)
        
        extent = geo_model.grid.regular_grid.extent
        x_min, x_max, y_min, y_max = extent[0], extent[1], extent[2], extent[3]
        
        # Разрез по X через центр
        center_y = (y_min + y_max) / 2
        section_dict_x = {
            "section_x_center": {
                'start_point': [x_min, center_y],
                'end_point': [x_max, center_y],
                'resolution': [100]
            }
        }
        
        # Разрез по Y через центр
        center_x = (x_min + x_max) / 2
        section_dict_y = {
            "section_y_center": {
                'start_point': [center_x, y_min],
                'end_point': [center_x, y_max],
                'resolution': [100]
            }
        }
        
        # Устанавливаем сечения
        gp.set_section_grid(geo_model.grid, {**section_dict_x, **section_dict_y})
        
        # Создаем визуализацию для разреза по X
        try:
            fig, ax = plt.subplots(figsize=(15, 8))
            
            gpv.plot_2d(
                geo_model,
                section_names=["section_x_center"],
                show_data=True,
                show_boundaries=True,
                show_lith=False,
                legend=True,
                ax=ax
            )
            
            ax.set_title('Разрез по оси X через центр (только контуры)', fontsize=16)
            ax.set_xlabel('Координата X, м', fontsize=12)
            ax.set_ylabel('Отметка, м', fontsize=12)
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig("geological_sections/section_x_center.png", dpi=300, bbox_inches='tight')
            plt.close()
            
            log.info("Создан разрез по оси X")
            
        except Exception as e:
            log.warning(f"Не удалось создать разрез по оси X: {e}")
        
        # Создаем визуализацию для разреза по Y
        try:
            fig, ax = plt.subplots(figsize=(15, 8))
            
            gpv.plot_2d(
                geo_model,
                section_names=["section_y_center"],
                show_data=True,
                show_boundaries=True,
                show_lith=False,
                legend=True,
                ax=ax
            )
            
            ax.set_title('Разрез по оси Y через центр (только контуры)', fontsize=16)
            ax.set_xlabel('Координата Y, м', fontsize=12)
            ax.set_ylabel('Отметка, м', fontsize=12)
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig("geological_sections/section_y_center.png", dpi=300, bbox_inches='tight')
            plt.close()
            
            log.info("Создан разрез по оси Y")
            
        except Exception as e:
            log.warning(f"Не удалось создать разрез по оси Y: {e}")
        
        log.info("Упрощенные разрезы созданы")
        
    except Exception as e:
        log.warning(f"Не удалось создать упрощенные разрезы: {e}")

def create_single_section_no_fill(geo_model, df, bh1: str, bh2: str):
    """Создание одного разреза БЕЗ ЗАЛИВКИ"""
    try:
        # Получаем координаты скважин
        bh1_data = df[df['borehole_name'] == bh1].iloc[0]
        bh2_data = df[df['borehole_name'] == bh2].iloc[0]
        
        start_point = [bh1_data['x'], bh1_data['y']]
        end_point = [bh2_data['x'], bh2_data['y']]
        
        section_name = f"section_{bh1}_{bh2}"
        section_dict = {
            section_name: {
                'start_point': start_point,
                'end_point': end_point,
                'resolution': [100]
            }
        }
        
        try:
            # Устанавливаем сечения
            gp.set_section_grid(geo_model.grid, section_dict)
            
            # Создаем визуализацию БЕЗ ЗАЛИВКИ
            fig, ax = plt.subplots(figsize=(15, 10))
            
            gpv.plot_2d(
                geo_model,
                section_names=[section_name],
                show_data=True,
                show_boundaries=True,
                show_lith=False,  # 🔥 УБИРАЕМ ЗАЛИВКУ
                legend=False,
                ax=ax
            )
            
            # Настраиваем внешний вид
            ax.set_title(f'Геологический разрез между {bh1} и {bh2} (только контуры)', fontsize=16, pad=20)
            ax.set_xlabel('Расстояние по профилю, м', fontsize=12)
            ax.set_ylabel('Отметка, м', fontsize=12)
            ax.grid(True, alpha=0.3)
            
            # Подписи скважин
            ax.text(0.02, 0.98, f'Скв. {bh1}', transform=ax.transAxes, 
                    fontsize=10, verticalalignment='top',
                    bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
            ax.text(0.98, 0.98, f'Скв. {bh2}', transform=ax.transAxes, 
                    fontsize=10, verticalalignment='top', horizontalalignment='right',
                    bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
            
            plt.tight_layout()
            plt.savefig(f"geological_sections/{section_name}.png", dpi=300, bbox_inches='tight', facecolor='white')
            plt.close()
            
            log.info(f"Создан разрез без заливки: {section_name}")
            return True
            
        except Exception as plot_error:
            log.warning(f"Ошибка при построении разреза {section_name}: {plot_error}")
            return False
        
    except Exception as e:
        log.warning(f"Ошибка при создании разреза {bh1}-{bh2}: {e}")
        return False

def create_axis_sections(geo_model):
    """Создание разрезов по осям X и Y БЕЗ ЗАЛИВКИ"""
    try:
        extent = geo_model.grid.regular_grid.extent
        x_min, x_max, y_min, y_max = extent[0], extent[1], extent[2], extent[3]
        
        # Разрез по X через центр
        center_y = (y_min + y_max) / 2
        section_dict_x = {
            "section_x_center": {
                'start_point': [x_min, center_y],
                'end_point': [x_max, center_y],
                'resolution': [100]
            }
        }
        
        gp.set_section_grid(geo_model.grid, section_dict_x)
        
        fig, ax = plt.subplots(figsize=(15, 10))
        
        try:
            gpv.plot_2d(
                geo_model,
                section_names=["section_x_center"],
                show_data=True,
                show_boundaries=True,
                show_lith=False,  # 🔥 УБИРАЕМ ЗАЛИВКУ
                legend=False,
                ax=ax
            )
            
            ax.set_title('Разрез по оси X через центр (только контуры)', fontsize=16)
            ax.set_xlabel('Координата X, м')
            ax.set_ylabel('Отметка, м')
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig("geological_sections/section_x_center_no_fill.png", dpi=300, bbox_inches='tight')
            plt.close()
            
            log.info("Создан разрез по оси X без заливки")
            
        except Exception as plot_error:
            log.warning(f"Ошибка при построении разреза по оси X: {plot_error}")
            plt.close()
        
    except Exception as e:
        log.warning(f"Ошибка при создании разрезов по осям: {e}")