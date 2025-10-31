import pandas as pd
import numpy as np
import logging
import os
from typing import Dict, List, Tuple

log = logging.getLogger(__name__)

def check_for_processed_file(original_csv_path: str) -> str:
    """
    Проверяет наличие обработанного файла
    
    Returns:
    --------
    str : путь к обработанному файлу или None если не найден
    """
    base_name = os.path.splitext(original_csv_path)[0]
    processed_path = f"{base_name}_processed.csv"
    
    if os.path.exists(processed_path):
        return processed_path
    return None

def save_processed_data(df: pd.DataFrame, original_csv_path: str, suffix: str = "_processed") -> str:
    """
    Сохраняет обработанные данные в новый CSV файл
    """
    # Создаем имя нового файла
    base_name = os.path.splitext(original_csv_path)[0]
    new_csv_path = f"{base_name}{suffix}.csv"
    
    # Сохраняем в CSV с тем же разделителем и локалью
    df.to_csv(new_csv_path, sep=';', decimal=',', index=False, encoding='utf-8')
    
    log.info(f"💾 Обработанные данные сохранены в: {new_csv_path}")
    log.info(f"   Сохранено {len(df)} строк, {len(df['ige_code'].unique())} ИГЭ")
    
    return new_csv_path

def load_processed_data(csv_path: str) -> pd.DataFrame:
    """
    Загружает обработанные данные из CSV
    """
    try:
        df = pd.read_csv(csv_path, sep=';', decimal=',', encoding='utf-8')
        log.info(f"📁 Загружены обработанные данные из: {csv_path}")
        log.info(f"   Загружено {len(df)} строк, {len(df['ige_code'].unique())} ИГЭ")
        return df
    except Exception as e:
        log.error(f"❌ Ошибка загрузки обработанных данных: {e}")
        raise

def split_ige_by_stratigraphy(df: pd.DataFrame, z_threshold: float = 5.0) -> pd.DataFrame:
    """
    Автоматически разделяет ИГЭ с одинаковыми названиями но разными стратиграфическими уровнями
    """
    log.info("🔍 Автоматическое разделение ИГЭ по стратиграфическим уровням...")
    
    original_count = len(df['ige_code'].unique())
    df_processed = df.copy()
    
    # Анализируем каждое уникальное название ИГЭ
    unique_ige_names = df['ige_code'].unique()
    split_count = 0
    
    for ige_name in unique_ige_names:
        ige_data = df[df['ige_code'] == ige_name]
        
        # Если слой встречается только в одной скважине - пропускаем
        if len(ige_data) <= 1:
            continue
        
        # Группируем по стратиграфическим уровням
        level_groups = _group_by_stratigraphic_level(ige_data, z_threshold)
        
        # Если найдено больше одной группы - разделяем
        if len(level_groups) > 1:
            df_processed = _apply_stratigraphic_split(df_processed, ige_name, level_groups)
            split_count += len(level_groups)
            log.info(f"  📊 '{ige_name}' разделен на {len(level_groups)} стратиграфических уровня")
    
    final_count = len(df_processed['ige_code'].unique())
    if split_count > 0:
        log.info(f"✅ Разделено ИГЭ: {original_count} → {final_count} (создано {split_count} новых обозначений)")
    else:
        log.info("ℹ️  Разделение не потребовалось - все ИГЭ имеют однородное распределение")
    
    return df_processed

def _group_by_stratigraphic_level(ige_data: pd.DataFrame, z_threshold: float) -> Dict[str, pd.DataFrame]:
    """
    Группирует точки одного ИГЭ по стратиграфическим уровням
    """
    # Вычисляем среднюю отметку кровли для каждой точки
    ige_data = ige_data.copy()
    ige_data['z_center'] = (ige_data['top_elevation'] + ige_data['bottom_elevation']) / 2
    
    # Сортируем по отметке
    ige_data = ige_data.sort_values('z_center')
    
    groups = {}
    current_group = []
    group_key = 1
    
    for _, point in ige_data.iterrows():
        if not current_group:
            current_group.append(point)
            continue
        
        # Проверяем разницу с предыдущей точкой
        last_point = current_group[-1]
        z_diff = abs(point['z_center'] - last_point['z_center'])
        
        if z_diff <= z_threshold:
            # Точки на одном уровне
            current_group.append(point)
        else:
            # Новая группа
            group_name = f"group_{group_key}"
            groups[group_name] = pd.DataFrame(current_group)
            current_group = [point]
            group_key += 1
    
    # Добавляем последнюю группу
    if current_group:
        group_name = f"group_{group_key}"
        groups[group_name] = pd.DataFrame(current_group)
    
    return groups

def _apply_stratigraphic_split(df: pd.DataFrame, original_ige: str, level_groups: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Применяет разделение к исходным данным
    """
    df_processed = df.copy()
    
    for i, (group_name, group_data) in enumerate(level_groups.items(), 1):
        # Вычисляем среднюю отметку для группы
        avg_z = group_data['top_elevation'].mean()
        
        # Создаем новое название с указанием стратиграфического уровня
        new_ige_name = _create_stratigraphic_name(original_ige, avg_z, i)
        
        # Обновляем названия в обрабатываемой копии
        for _, point in group_data.iterrows():
            point_mask = (
                (df_processed['borehole_name'] == point['borehole_name']) &
                (df_processed['ige_code'] == original_ige) &
                (df_processed['top_elevation'] == point['top_elevation']) &
                (df_processed['bottom_elevation'] == point['bottom_elevation'])
            )
            df_processed.loc[point_mask, 'ige_code'] = new_ige_name
    
    return df_processed

def _create_stratigraphic_name(original_name: str, avg_z: float, group_num: int) -> str:
    """
    Создает новое название ИГЭ с указанием стратиграфического уровня
    """
    # Округляем отметку до 0.5 метра
    z_rounded = round(avg_z * 2) / 2
    
    # Убираем возможные суффиксы от предыдущих разделений
    base_name = original_name
    for suffix in ['_верхний', '_нижний', '_средний', '_уровень']:
        if suffix in base_name:
            base_name = base_name.split(suffix)[0]
    
    # Создаем новое название
    if group_num == 1:
        level_indicator = f"_верхний_Z{z_rounded:.1f}м"
    elif group_num == 2:
        level_indicator = f"_средний_Z{z_rounded:.1f}м"
    else:
        level_indicator = f"_нижний_Z{z_rounded:.1f}м"
    
    return base_name + level_indicator

def analyze_stratigraphic_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """
    Анализирует стратиграфическое распределение ИГЭ и показывает потенциальные кандидаты для разделения
    """
    log.info("📊 Анализ стратиграфического распределения ИГЭ...")
    
    analysis_results = []
    
    for ige_name in df['ige_code'].unique():
        ige_data = df[df['ige_code'] == ige_name]
        
        if len(ige_data) <= 1:
            continue
        
        # Статистика по Z
        z_min = ige_data['top_elevation'].min()
        z_max = ige_data['bottom_elevation'].max() 
        z_range = z_max - z_min
        z_std = ige_data['top_elevation'].std()
        
        # Количество скважин
        borehole_count = len(ige_data['borehole_name'].unique())
        
        # Анализ кластеризации
        z_centers = (ige_data['top_elevation'] + ige_data['bottom_elevation']) / 2
        clusters = _detect_z_clusters(z_centers.values)
        
        analysis_results.append({
            'ige_name': ige_name,
            'point_count': len(ige_data),
            'borehole_count': borehole_count,
            'z_min': z_min,
            'z_max': z_max, 
            'z_range': z_range,
            'z_std': z_std,
            'cluster_count': len(clusters),
            'needs_split': len(clusters) > 1
        })
    
    analysis_df = pd.DataFrame(analysis_results)
    
    # Сортируем по вероятности необходимости разделения
    analysis_df = analysis_df.sort_values(['needs_split', 'z_range', 'z_std'], ascending=[False, False, False])
    
    # Выводим результаты
    candidates = analysis_df[analysis_df['needs_split']]
    if len(candidates) > 0:
        log.info("🎯 КАНДИДАТЫ ДЛЯ РАЗДЕЛЕНИЯ ПО СТРАТИГРАФИИ:")
        for _, candidate in candidates.iterrows():
            log.info(f"  • {candidate['ige_name']}:")
            log.info(f"    {candidate['point_count']} точек, {candidate['borehole_count']} скважин")
            log.info(f"    Z диапазон: {candidate['z_min']:.1f}-{candidate['z_max']:.1f} м (разброс: {candidate['z_range']:.1f} м)")
            log.info(f"    Обнаружено кластеров: {candidate['cluster_count']}")
    else:
        log.info("✅ Все ИГЭ имеют однородное стратиграфическое распределение")
    
    return analysis_df

def _detect_z_clusters(z_values: np.ndarray, threshold: float = 5.0) -> List[np.ndarray]:
    """
    Обнаруживает кластеры в значениях Z
    """
    if len(z_values) == 0:
        return []
    
    z_sorted = np.sort(z_values)
    clusters = []
    current_cluster = [z_sorted[0]]
    
    for i in range(1, len(z_sorted)):
        if z_sorted[i] - z_sorted[i-1] <= threshold:
            current_cluster.append(z_sorted[i])
        else:
            clusters.append(np.array(current_cluster))
            current_cluster = [z_sorted[i]]
    
    if current_cluster:
        clusters.append(np.array(current_cluster))
    
    return clusters

def interactive_stratigraphy_split(df: pd.DataFrame, original_csv_path: str = None) -> pd.DataFrame:
    """
    Интерактивное разделение ИГЭ по стратиграфическим уровням
    """
    print("\n" + "="*60)
    print("РАЗДЕЛЕНИЕ ИГЭ ПО СТРАТИГРАФИЧЕСКИМ УРОВНЯМ")
    print("="*60)
    
    # Анализируем распределение
    analysis_df = analyze_stratigraphic_distribution(df)
    candidates = analysis_df[analysis_df['needs_split']]
    
    if len(candidates) == 0:
        print("✅ Все ИГЭ имеют однородное стратиграфическое распределение")
        print("   Разделение не требуется.")
        
        # Все равно предлагаем сохранить для consistency
        if original_csv_path:
            save_choice = input("Сохранить данные в отдельный файл? (y/N): ").strip().lower()
            if save_choice == 'y':
                save_processed_data(df, original_csv_path)
        
        return df
    
    print(f"\n🎯 Обнаружено {len(candidates)} ИГЭ для потенциального разделения:")
    
    for i, (_, candidate) in enumerate(candidates.iterrows(), 1):
        print(f"\n  {i}. {candidate['ige_name']}")
        print(f"     • Точек: {candidate['point_count']}, скважин: {candidate['borehole_count']}")
        print(f"     • Z диапазон: {candidate['z_min']:.1f}-{candidate['z_max']:.1f} м")
        print(f"     • Кластеров: {candidate['cluster_count']}")
    
    while True:
        print("\nВыберите действие:")
        print("  1. Автоматически разделить все кандидаты")
        print("  2. Выбрать ИГЭ для разделения вручную") 
        print("  3. Пропустить разделение")
        print("  4. Загрузить ранее обработанные данные")
        
        choice = input("\nВыберите вариант (1/2/3/4) [1]: ").strip()
        if not choice:
            choice = '1'
        
        if choice == '1':
            # Автоматическое разделение всех кандидатов
            threshold = input("Введите порог разделения по Z (метры) [5.0]: ").strip()
            if not threshold:
                threshold = 5.0
            else:
                threshold = float(threshold)
            
            df_processed = split_ige_by_stratigraphy(df, threshold)
            
            # Сохраняем результат
            if original_csv_path:
                save_processed_data(df_processed, original_csv_path)
            
            return df_processed
        
        elif choice == '2':
            # Ручной выбор ИГЭ для разделения
            df_processed = manual_stratigraphy_split(df, candidates)
            
            # Сохраняем результат
            if original_csv_path and df_processed is not None:
                save_processed_data(df_processed, original_csv_path)
            
            return df_processed if df_processed is not None else df
        
        elif choice == '3':
            print("✅ Разделение пропущено")
            
            # Все равно предлагаем сохранить
            if original_csv_path:
                save_choice = input("Сохранить данные в отдельный файл? (y/N): ").strip().lower()
                if save_choice == 'y':
                    save_processed_data(df, original_csv_path)
            
            return df
        
        elif choice == '4':
            # Загрузка обработанных данных
            if original_csv_path:
                processed_path = check_for_processed_file(original_csv_path)
                if processed_path:
                    try:
                        return load_processed_data(processed_path)
                    except Exception as e:
                        print(f"❌ Ошибка загрузки: {e}")
                        continue
                else:
                    print("❌ Файл с обработанными данными не найден")
            else:
                print("❌ Не указан путь к исходному файлу для поиска обработанных данных")
        
        else:
            print("❌ Неверный выбор! Введите 1, 2, 3 или 4")

def manual_stratigraphy_split(df: pd.DataFrame, candidates: pd.DataFrame) -> pd.DataFrame:
    """
    Ручной выбор ИГЭ для разделения
    """
    df_processed = df.copy()
    
    print("\nВыберите ИГЭ для разделения (введите номера через запятую):")
    selection = input("Номера ИГЭ: ").strip()
    
    if not selection:
        print("❌ Не выбрано ни одного ИГЭ")
        return None
    
    try:
        selected_indices = [int(x.strip()) for x in selection.split(',')]
        selected_ige = []
        
        for idx in selected_indices:
            if 1 <= idx <= len(candidates):
                ige_name = candidates.iloc[idx-1]['ige_name']
                selected_ige.append(ige_name)
        
        if not selected_ige:
            print("❌ Неверно указаны номера")
            return None
        
        print(f"\n🔧 Будут разделены: {', '.join(selected_ige)}")
        
        threshold = input("Введите порог разделения по Z (метры) [5.0]: ").strip()
        if not threshold:
            threshold = 5.0
        else:
            threshold = float(threshold)
        
        # Разделяем выбранные ИГЭ
        for ige_name in selected_ige:
            ige_data = df_processed[df_processed['ige_code'] == ige_name]
            level_groups = _group_by_stratigraphic_level(ige_data, threshold)
            
            if len(level_groups) > 1:
                df_processed = _apply_stratigraphic_split(df_processed, ige_name, level_groups)
                print(f"  ✅ '{ige_name}' разделен на {len(level_groups)} уровня")
            else:
                print(f"  ℹ️  '{ige_name}' не требует разделения")
        
        return df_processed
        
    except (ValueError, IndexError):
        print("❌ Ошибка в формате ввода")
        return None