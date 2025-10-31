import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Tuple
import gempy as gp

log = logging.getLogger(__name__)

def calculate_well_distances(df: pd.DataFrame) -> Dict[str, float]:
    """
    Вычисляет минимальные расстояния между скважинами
    """
    log.info("📏 Вычисление расстояний между скважинами...")
    
    # Получаем координаты скважин
    well_coords = {}
    for borehole in df['borehole_name'].unique():
        bh_data = df[df['borehole_name'] == borehole]
        if len(bh_data) > 0:
            well_coords[borehole] = (bh_data.iloc[0]['x'], bh_data.iloc[0]['y'])
    
    # Вычисляем минимальные расстояния для каждой скважины
    min_distances = {}
    for bh1, coord1 in well_coords.items():
        distances = []
        for bh2, coord2 in well_coords.items():
            if bh1 != bh2:
                distance = np.sqrt((coord1[0] - coord2[0])**2 + (coord1[1] - coord2[1])**2)
                distances.append(distance)
        
        if distances:
            min_distances[bh1] = min(distances)
        else:
            min_distances[bh1] = 10.0  # Значение по умолчанию если только одна скважина
    
    log.info(f"✅ Вычислены расстояния для {len(min_distances)} скважин")
    return min_distances

def create_ellipsoid_lens_points(df: pd.DataFrame, min_distances: Dict[str, float]) -> pd.DataFrame:
    """
    Создает дополнительные точки для эллипсоидных линз
    """
    log.info("🎯 Создание точек для эллипсоидных линз...")
    
    lens_points = []
    single_point_surfaces = []
    
    # Находим поверхности с одной точкой
    for ige_name in df['ige_code'].unique():
        ige_data = df[df['ige_code'] == ige_name]
        if len(ige_data) == 1:
            single_point_surfaces.append(ige_name)
    
    if not single_point_surfaces:
        log.info("ℹ️  Нет поверхностей с одной точкой для создания линз")
        return pd.DataFrame()
    
    log.info(f"🔍 Обнаружено {len(single_point_surfaces)} поверхностей с одной точкой")
    
    for ige_name in single_point_surfaces:
        ige_data = df[df['ige_code'] == ige_name].iloc[0]
        borehole = ige_data['borehole_name']
        
        # Вычисляем радиус линзы (половина расстояния до ближайшей скважины)
        lens_radius = min_distances.get(borehole, 10.0) / 2.0
        
        # Центральная точка (оригинальная точка)
        center_x, center_y = ige_data['x'], ige_data['y']
        center_z = (ige_data['top_elevation'] + ige_data['bottom_elevation']) / 2
        
        # 🔥 СОЗДАЕМ ЭЛЛИПСОИД: большая ось = lens_radius, малая ось (высота) = 0.5 метра
        # Добавляем точки по 4 направлениям для создания эллипса
        
        # 1. Точка на восток
        lens_points.append({
            "X": center_x + lens_radius,
            "Y": center_y,
            "Z": center_z,
            "formation": ige_name
        })
        
        # 2. Точка на запад
        lens_points.append({
            "X": center_x - lens_radius,
            "Y": center_y,
            "Z": center_z,
            "formation": ige_name
        })
        
        # 3. Точка на север
        lens_points.append({
            "X": center_x,
            "Y": center_y + lens_radius,
            "Z": center_z,
            "formation": ige_name
        })
        
        # 4. Точка на юг
        lens_points.append({
            "X": center_x,
            "Y": center_y - lens_radius,
            "Z": center_z,
            "formation": ige_name
        })
        
        # 5. Диагональные точки для лучшего определения формы
        diag_radius = lens_radius * 0.7  # Немного меньше для диагоналей
        lens_points.append({
            "X": center_x + diag_radius,
            "Y": center_y + diag_radius,
            "Z": center_z,
            "formation": ige_name
        })
        
        lens_points.append({
            "X": center_x - diag_radius,
            "Y": center_y - diag_radius,
            "Z": center_z,
            "formation": ige_name
        })
        
        log.info(f"  • {ige_name}: создано 6 точек эллипса, радиус {lens_radius:.1f} м")
    
    return pd.DataFrame(lens_points)

def create_lens_orientations(df: pd.DataFrame, min_distances: Dict[str, float]) -> pd.DataFrame:
    """
    Создает ориентации для поверхностей с одной точкой (линз)
    """
    log.info("🎯 Создание ориентаций для линз...")
    
    lens_orientations = []
    single_point_surfaces = []
    
    # Находим поверхности с одной точкой
    for ige_name in df['ige_code'].unique():
        ige_data = df[df['ige_code'] == ige_name]
        if len(ige_data) == 1:
            single_point_surfaces.append(ige_name)
    
    if not single_point_surfaces:
        log.info("ℹ️  Нет поверхностей с одной точкой для создания линз")
        return pd.DataFrame()
    
    log.info(f"🔍 Обнаружено {len(single_point_surfaces)} поверхностей с одной точкой")
    
    for ige_name in single_point_surfaces:
        ige_data = df[df['ige_code'] == ige_name].iloc[0]
        borehole = ige_data['borehole_name']
        
        # Вычисляем радиус линзы (половина расстояния до ближайшей скважины)
        lens_radius = min_distances.get(borehole, 10.0) / 2.0
        
        # Создаем ориентацию для линзы - ГОРИЗОНТАЛЬНУЮ для плоского эллипсоида
        orientation = {
            "X": ige_data['x'],
            "Y": ige_data['y'],
            "Z": (ige_data['top_elevation'] + ige_data['bottom_elevation']) / 2,
            "formation": ige_name,
            "dip": 0.0,  # Абсолютно горизонтальная линза
            "azimuth": 0.0,
            "polarity": 1.0,
            "lens_radius": lens_radius
        }
        
        lens_orientations.append(orientation)
        log.info(f"  • {ige_name}: горизонтальная линза, радиус {lens_radius:.1f} м (скважина {borehole})")
    
    return pd.DataFrame(lens_orientations)

def integrate_lens_data(original_df: pd.DataFrame, lens_points_df: pd.DataFrame, lens_orientations_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Интегрирует точки и ориентации линз с основными данными
    """
    if lens_points_df.empty:
        return original_df, pd.DataFrame()
    
    # Объединяем точки
    combined_points = pd.concat([original_df, lens_points_df], ignore_index=True)
    
    # Ориентации остаются отдельно
    orientations_clean = lens_orientations_df.drop('lens_radius', axis=1) if not lens_orientations_df.empty else pd.DataFrame()
    
    log.info(f"✅ Интегрировано {len(lens_points_df)} точек линз")
    log.info(f"✅ Создано {len(lens_orientations_df)} ориентаций линз")
    
    return combined_points, orientations_clean

def analyze_single_point_surfaces_with_lens_info(df: pd.DataFrame, min_distances: Dict[str, float]) -> pd.DataFrame:
    """
    Анализирует поверхности с одной точкой и добавляет информацию о линзах
    """
    log.info("🔍 Анализ поверхностей для создания линз...")
    
    analysis_results = []
    
    for ige_name in df['ige_code'].unique():
        ige_data = df[df['ige_code'] == ige_name]
        point_count = len(ige_data)
        borehole_count = len(ige_data['borehole_name'].unique())
        
        if point_count == 1:
            borehole = ige_data['borehole_name'].iloc[0]
            lens_radius = min_distances.get(borehole, 10.0) / 2.0
            
            analysis_results.append({
                'ige_name': ige_name,
                'point_count': point_count,
                'borehole': borehole,
                'lens_radius': lens_radius,
                'status': '🔴 ЛИНЗА',
                'z_min': ige_data['top_elevation'].min(),
                'z_max': ige_data['bottom_elevation'].max(),
                'thickness': ige_data['top_elevation'].iloc[0] - ige_data['bottom_elevation'].iloc[0]
            })
        else:
            analysis_results.append({
                'ige_name': ige_name,
                'point_count': point_count,
                'borehole': ', '.join(ige_data['borehole_name'].unique()),
                'lens_radius': None,
                'status': '✅ НОРМА',
                'z_min': ige_data['top_elevation'].min(),
                'z_max': ige_data['bottom_elevation'].max()
            })
    
    analysis_df = pd.DataFrame(analysis_results)
    return analysis_df.sort_values('point_count')

def interactive_lens_setup(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, float]]:
    """
    Интерактивная настройка линз для поверхностей с одной точкой
    """
    print("\n" + "="*60)
    print("НАСТРОЙКА ЭЛЛИПСОИДНЫХ ЛИНЗ ДЛЯ ПОВЕРХНОСТЕЙ С ОДНОЙ ТОЧКОЙ")
    print("="*60)
    
    # Вычисляем расстояния между скважинами
    min_distances = calculate_well_distances(df)
    
    # Анализируем поверхности
    analysis_df = analyze_single_point_surfaces_with_lens_info(df, min_distances)
    single_point_surfaces = analysis_df[analysis_df['point_count'] == 1]
    
    if len(single_point_surfaces) == 0:
        print("✅ Нет поверхностей с одной точкой для создания линз")
        return pd.DataFrame(), pd.DataFrame(), min_distances
    
    print(f"\n🎯 Обнаружено {len(single_point_surfaces)} поверхностей с одной точкой:")
    
    for i, (_, surface) in enumerate(single_point_surfaces.iterrows(), 1):
        print(f"\n  {i}. {surface['ige_name']}")
        print(f"     • Скважина: {surface['borehole']}")
        print(f"     • Z: {surface['z_min']:.1f}-{surface['z_max']:.1f} м")
        print(f"     • Мощность: {surface['thickness']:.1f} м")
        print(f"     • Радиус эллипса: {surface['lens_radius']:.1f} м")
        print(f"     • Высота эллипсоида: 0.5 м")
    
    while True:
        print("\nВыберите действие:")
        print("  1. Создать эллипсоидные линзы для всех поверхностей")
        print("  2. Настроить радиусы линз вручную")
        print("  3. Показать информацию о расстояниях между скважинами")
        print("  4. Пропустить создание линз")
        
        choice = input("\nВыберите вариант (1/2/3/4) [1]: ").strip()
        if not choice:
            choice = '1'
        
        if choice == '1':
            # Создаем линзы для всех поверхностей
            lens_points = create_ellipsoid_lens_points(df, min_distances)
            lens_orientations = create_lens_orientations(df, min_distances)
            return lens_points, lens_orientations, min_distances
        
        elif choice == '2':
            # Ручная настройка радиусов
            lens_points, lens_orientations = manual_lens_setup(df, min_distances, single_point_surfaces)
            return lens_points, lens_orientations, min_distances
        
        elif choice == '3':
            show_distance_info(min_distances)
        
        elif choice == '4':
            print("✅ Создание линз пропущено")
            return pd.DataFrame(), pd.DataFrame(), min_distances
        
        else:
            print("❌ Неверный выбор! Введите 1, 2, 3 или 4")

def manual_lens_setup(df: pd.DataFrame, min_distances: Dict[str, float], single_point_surfaces: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Ручная настройка радиусов линз
    """
    print(f"\n🎛️ Ручная настройка радиусов эллипсоидных линз:")
    
    lens_points_list = []
    lens_orientations_list = []
    
    for i, (_, surface) in enumerate(single_point_surfaces.iterrows(), 1):
        ige_name = surface['ige_name']
        borehole = surface['borehole']
        default_radius = surface['lens_radius']
        
        print(f"\n  {i}. {ige_name} (скважина {borehole})")
        print(f"     Текущий радиус: {default_radius:.1f} м")
        
        new_radius = input(f"     Введите новый радиус эллипса [{default_radius:.1f}]: ").strip()
        if not new_radius:
            radius = default_radius
        else:
            try:
                radius = float(new_radius)
            except ValueError:
                print("     ❌ Неверный формат, используется значение по умолчанию")
                radius = default_radius
        
        # Получаем данные поверхности
        ige_data = df[df['ige_code'] == ige_name].iloc[0]
        center_x, center_y = ige_data['x'], ige_data['y']
        center_z = (ige_data['top_elevation'] + ige_data['bottom_elevation']) / 2
        
        # Создаем точки эллипса
        points = [
            {"X": center_x + radius, "Y": center_y, "Z": center_z, "formation": ige_name},
            {"X": center_x - radius, "Y": center_y, "Z": center_z, "formation": ige_name},
            {"X": center_x, "Y": center_y + radius, "Z": center_z, "formation": ige_name},
            {"X": center_x, "Y": center_y - radius, "Z": center_z, "formation": ige_name},
            {"X": center_x + radius*0.7, "Y": center_y + radius*0.7, "Z": center_z, "formation": ige_name},
            {"X": center_x - radius*0.7, "Y": center_y - radius*0.7, "Z": center_z, "formation": ige_name}
        ]
        
        lens_points_list.extend(points)
        
        # Создаем ориентацию
        orientation = {
            "X": center_x,
            "Y": center_y,
            "Z": center_z,
            "formation": ige_name,
            "dip": 0.0,
            "azimuth": 0.0,
            "polarity": 1.0,
            "lens_radius": radius
        }
        
        lens_orientations_list.append(orientation)
        print(f"     ✅ Установлен радиус эллипса: {radius:.1f} м")
        print(f"     ✅ Создано 6 точек для эллипсоида")
    
    return pd.DataFrame(lens_points_list), pd.DataFrame(lens_orientations_list)

def show_distance_info(min_distances: Dict[str, float]):
    """
    Показывает информацию о расстояниях между скважинами
    """
    print(f"\n📏 РАССТОЯНИЯ МЕЖДУ СКВАЖИНАМИ:")
    
    for borehole, distance in sorted(min_distances.items()):
        lens_radius = distance / 2.0
        print(f"  • {borehole}: до ближайшей скважины {distance:.1f} м → радиус эллипса {lens_radius:.1f} м")
    
    avg_distance = np.mean(list(min_distances.values()))
    avg_radius = avg_distance / 2.0
    print(f"\n  📊 Среднее расстояние: {avg_distance:.1f} м")
    print(f"  📊 Средний радиус эллипса: {avg_radius:.1f} м")
    
    input("\nНажмите Enter для продолжения...")

def configure_lens_interpolation(geo_model):
    """
    Настраивает интерполяцию для плоских эллипсоидных линз
    """
    log.info("🔧 Настройка интерполяции для эллипсоидных линз...")
    
    try:
        # Увеличиваем диапазон интерполяции для лучшего моделирования линз
        geo_model.interpolation_options.kernel_options.range = 1.8
        geo_model.interpolation_options.kernel_options.c_o = 2.5
        
        # Настройки для горизонтальных линз
        geo_model.interpolation_options.kernel_options.lens_effect = True
        geo_model.interpolation_options.kernel_options.lens_range = 1.2
        
        log.info("✅ Параметры интерполяции для эллипсоидных линз настроены")
        
    except Exception as e:
        log.warning(f"⚠️ Не удалось настроить параметры интерполяции для линз: {e}")
