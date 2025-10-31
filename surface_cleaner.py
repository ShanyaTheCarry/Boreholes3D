import pandas as pd
import logging
from typing import List, Dict, Set

log = logging.getLogger(__name__)

def analyze_single_point_surfaces(df: pd.DataFrame) -> pd.DataFrame:
    """
    Анализирует поверхности с малым количеством точек
    """
    log.info("🔍 Анализ поверхностей с малым количеством точек...")
    
    analysis_results = []
    
    for ige_name in df['ige_code'].unique():
        ige_data = df[df['ige_code'] == ige_name]
        point_count = len(ige_data)
        borehole_count = len(ige_data['borehole_name'].unique())
        
        # Вычисляем статистику по Z
        z_min = ige_data['top_elevation'].min()
        z_max = ige_data['bottom_elevation'].max()
        z_range = z_max - z_min
        z_avg = ige_data['top_elevation'].mean()
        
        # Определяем статус
        if point_count == 1:
            status = "❌ ОДНА ТОЧКА"
            risk = "ВЫСОКИЙ"
        elif point_count == 2:
            status = "⚠️  ДВЕ ТОЧКИ" 
            risk = "СРЕДНИЙ"
        elif point_count == 3:
            status = "⚠️  ТРИ ТОЧКИ"
            risk = "НИЗКИЙ"
        else:
            status = "✅ НОРМА"
            risk = "МИНИМАЛЬНЫЙ"
        
        analysis_results.append({
            'ige_name': ige_name,
            'point_count': point_count,
            'borehole_count': borehole_count,
            'z_min': z_min,
            'z_max': z_max,
            'z_range': z_range,
            'z_avg': z_avg,
            'status': status,
            'risk': risk
        })
    
    analysis_df = pd.DataFrame(analysis_results)
    
    # Сортируем по количеству точек (от меньшего к большему)
    analysis_df = analysis_df.sort_values(['point_count', 'borehole_count', 'z_range'])
    
    return analysis_df

def interactive_surface_cleaning(df: pd.DataFrame) -> pd.DataFrame:
    """
    Интерактивная очистка поверхностей с малым количеством точек
    """
    print("\n" + "="*60)
    print("ОЧИСТКА ПОВЕРХНОСТЕЙ С МАЛЫМ КОЛИЧЕСТВОМ ТОЧЕК")
    print("="*60)
    
    # Анализируем поверхности
    analysis_df = analyze_single_point_surfaces(df)
    
    # Показываем проблемные поверхности
    single_point = analysis_df[analysis_df['point_count'] == 1]
    two_points = analysis_df[analysis_df['point_count'] == 2]
    three_points = analysis_df[analysis_df['point_count'] == 3]
    
    print(f"\n📊 СТАТИСТИКА ПОВЕРХНОСТЕЙ:")
    print(f"  • Всего поверхностей: {len(analysis_df)}")
    print(f"  • С одной точкой: {len(single_point)}")
    print(f"  • С двумя точками: {len(two_points)}")
    print(f"  • С тремя точками: {len(three_points)}")
    print(f"  • С 4+ точками: {len(analysis_df) - len(single_point) - len(two_points) - len(three_points)}")
    
    if len(single_point) == 0 and len(two_points) == 0:
        print("\n✅ Нет поверхностей с малым количеством точек!")
        return df
    
    # Показываем детальную информацию
    if len(single_point) > 0:
        print(f"\n🚨 ПОВЕРХНОСТИ С ОДНОЙ ТОЧКОЙ ({len(single_point)} шт.):")
        for i, (_, surface) in enumerate(single_point.iterrows(), 1):
            borehole = df[df['ige_code'] == surface['ige_name']]['borehole_name'].iloc[0]
            print(f"  {i}. {surface['ige_name']}")
            print(f"      Скважина: {borehole}, Z: {surface['z_min']:.1f}-{surface['z_max']:.1f} м")
    
    if len(two_points) > 0:
        print(f"\n⚠️  ПОВЕРХНОСТИ С ДВУМЯ ТОЧКАМИ ({len(two_points)} шт.):")
        for i, (_, surface) in enumerate(two_points.iterrows(), 1):
            boreholes = df[df['ige_code'] == surface['ige_name']]['borehole_name'].unique()
            print(f"  {i}. {surface['ige_name']}")
            print(f"      Скважины: {', '.join(boreholes)}, Z: {surface['z_min']:.1f}-{surface['z_max']:.1f} м")
    
    if len(three_points) > 0:
        print(f"\nℹ️  ПОВЕРХНОСТИ С ТРЕМЯ ТОЧКАМИ ({len(three_points)} шт.):")
        for i, (_, surface) in enumerate(three_points.iterrows(), 1):
            boreholes = df[df['ige_code'] == surface['ige_name']]['borehole_name'].unique()
            print(f"  {i}. {surface['ige_name']}")
            print(f"      Скважины: {', '.join(boreholes)}, Z: {surface['z_min']:.1f}-{surface['z_max']:.1f} м")
    
    while True:
        print("\nВыберите действие:")
        print("  1. Удалить все поверхности с одной точкой")
        print("  2. Удалить все поверхности с 1-2 точками") 
        print("  3. Выбрать поверхности для удаления вручную")
        print("  4. Показать полную статистику")
        print("  5. Пропустить очистку")
        
        choice = input("\nВыберите вариант (1/2/3/4/5) [5]: ").strip()
        if not choice:
            choice = '5'
        
        if choice == '1':
            return remove_surfaces_by_criteria(df, min_points=2)
        elif choice == '2':
            return remove_surfaces_by_criteria(df, min_points=3)
        elif choice == '3':
            return manual_surface_removal(df, analysis_df)
        elif choice == '4':
            show_detailed_statistics(analysis_df)
        elif choice == '5':
            print("✅ Очистка пропущена")
            return df
        else:
            print("❌ Неверный выбор! Введите 1, 2, 3, 4 или 5")

def remove_surfaces_by_criteria(df: pd.DataFrame, min_points: int = 2) -> pd.DataFrame:
    """
    Удаляет поверхности с количеством точек меньше заданного
    """
    surfaces_to_remove = []
    
    for ige_name in df['ige_code'].unique():
        ige_data = df[df['ige_code'] == ige_name]
        if len(ige_data) < min_points:
            surfaces_to_remove.append(ige_name)
    
    if not surfaces_to_remove:
        print(f"✅ Нет поверхностей с менее чем {min_points} точками")
        return df
    
    print(f"\n🗑️  Будут удалены поверхности с менее чем {min_points} точками:")
    for surface in surfaces_to_remove:
        point_count = len(df[df['ige_code'] == surface])
        boreholes = df[df['ige_code'] == surface]['borehole_name'].unique()
        print(f"  • {surface} ({point_count} точек, скважины: {', '.join(boreholes)})")
    
    confirm = input(f"\nПодтвердить удаление {len(surfaces_to_remove)} поверхностей? (y/N): ").strip().lower()
    if confirm == 'y':
        df_cleaned = df[~df['ige_code'].isin(surfaces_to_remove)].copy()
        log.info(f"✅ Удалено {len(surfaces_to_remove)} поверхностей")
        log.info(f"   Осталось {len(df_cleaned['ige_code'].unique())} поверхностей")
        return df_cleaned
    else:
        print("❌ Удаление отменено")
        return df

def manual_surface_removal(df: pd.DataFrame, analysis_df: pd.DataFrame) -> pd.DataFrame:
    """
    Ручное удаление выбранных поверхностей
    """
    print(f"\nВыберите поверхности для удаления (введите номера через запятую):")
    
    # Показываем все поверхности с сортировкой по риску
    risky_surfaces = analysis_df[analysis_df['point_count'] <= 3]
    
    if len(risky_surfaces) == 0:
        print("✅ Нет поверхностей с малым количеством точек для удаления")
        return df
    
    for i, (_, surface) in enumerate(risky_surfaces.iterrows(), 1):
        boreholes = df[df['ige_code'] == surface['ige_name']]['borehole_name'].unique()
        print(f"  {i}. {surface['status']} - {surface['ige_name']}")
        print(f"      {surface['point_count']} точек, {len(boreholes)} скважин, Z: {surface['z_min']:.1f}-{surface['z_max']:.1f} м")
        print(f"      Скважины: {', '.join(boreholes)}")
    
    selection = input("\nНомера поверхностей для удаления: ").strip()
    
    if not selection:
        print("❌ Не выбрано ни одной поверхности")
        return df
    
    try:
        selected_indices = [int(x.strip()) for x in selection.split(',')]
        surfaces_to_remove = []
        
        for idx in selected_indices:
            if 1 <= idx <= len(risky_surfaces):
                surface_name = risky_surfaces.iloc[idx-1]['ige_name']
                surfaces_to_remove.append(surface_name)
        
        if not surfaces_to_remove:
            print("❌ Неверно указаны номера")
            return df
        
        print(f"\n🗑️  Будут удалены поверхности:")
        for surface in surfaces_to_remove:
            point_count = len(df[df['ige_code'] == surface])
            boreholes = df[df['ige_code'] == surface]['borehole_name'].unique()
            print(f"  • {surface} ({point_count} точек, скважины: {', '.join(boreholes)})")
        
        confirm = input(f"\nПодтвердить удаление {len(surfaces_to_remove)} поверхностей? (y/N): ").strip().lower()
        if confirm == 'y':
            df_cleaned = df[~df['ige_code'].isin(surfaces_to_remove)].copy()
            log.info(f"✅ Удалено {len(surfaces_to_remove)} поверхностей")
            log.info(f"   Осталось {len(df_cleaned['ige_code'].unique())} поверхностей")
            return df_cleaned
        else:
            print("❌ Удаление отменено")
            return df
        
    except (ValueError, IndexError):
        print("❌ Ошибка в формате ввода")
        return df

def show_detailed_statistics(analysis_df: pd.DataFrame):
    """
    Показывает детальную статистику по поверхностям
    """
    print(f"\n📈 ДЕТАЛЬНАЯ СТАТИСТИКА ПОВЕРХНОСТЕЙ:")
    print(f"  Всего поверхностей: {len(analysis_df)}")
    
    point_distribution = analysis_df['point_count'].value_counts().sort_index()
    for points, count in point_distribution.items():
        percentage = (count / len(analysis_df)) * 100
        print(f"  • {points} точка(ок): {count} шт. ({percentage:.1f}%)")
    
    # Показываем самые проблемные поверхности
    problematic = analysis_df[analysis_df['point_count'] <= 2]
    if len(problematic) > 0:
        print(f"\n🚨 САМЫЕ ПРОБЛЕМНЫЕ ПОВЕРХНОСТИ:")
        for _, surface in problematic.iterrows():
            risk_level = "❌ ВЫСОКИЙ" if surface['point_count'] == 1 else "⚠️  СРЕДНИЙ"
            print(f"  • {surface['ige_name']}: {surface['point_count']} точек - {risk_level}")
    
    # Показываем самые надежные поверхности
    reliable = analysis_df[analysis_df['point_count'] >= 5]
    if len(reliable) > 0:
        print(f"\n✅ САМЫЕ НАДЕЖНЫЕ ПОВЕРХНОСТИ:")
        for _, surface in reliable.head(5).iterrows():  # Показываем топ-5
            print(f"  • {surface['ige_name']}: {surface['point_count']} точек")
    
    input("\nНажмите Enter для продолжения...")

def auto_clean_surfaces(df: pd.DataFrame, min_points: int = 2) -> pd.DataFrame:
    """
    Автоматически очищает поверхности с малым количеством точек
    """
    surfaces_to_remove = []
    
    for ige_name in df['ige_code'].unique():
        ige_data = df[df['ige_code'] == ige_name]
        if len(ige_data) < min_points:
            surfaces_to_remove.append(ige_name)
    
    if surfaces_to_remove:
        df_cleaned = df[~df['ige_code'].isin(surfaces_to_remove)].copy()
        log.info(f"🔧 Автоматически удалено {len(surfaces_to_remove)} поверхностей с < {min_points} точками")
        return df_cleaned
    
    return df