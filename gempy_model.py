import tempfile
import os
import logging
import pandas as pd
import gempy as gp
from data_loader import filter_isolated_layers
from stratigraphy_analyzer import analyze_stratigraphy
from surface_cleaner import interactive_surface_cleaning, analyze_single_point_surfaces
from lens_creator import interactive_lens_setup, integrate_lens_data, configure_lens_interpolation

log = logging.getLogger(__name__)

def manual_ige_merging(df):
    """Ручное объединение ИГЭ с учетом стратиграфического анализа"""
    global _original_df
    _original_df = df.copy()  # Сохраняем исходные данные
    
    print("\n" + "="*60)
    print("РУЧНОЕ ОБЪЕДИНЕНИЕ ИГЭ")
    print("="*60)
    
    # 🔥 ПОКАЗЫВАЕМ ПРЕДУПРЕЖДЕНИЕ О РАЗДЕЛЕННЫХ ИГЭ
    split_ige = [ige for ige in df['ige_code'].unique() if any(x in ige for x in ['_верхний_', '_средний_', '_нижний_'])]
    if split_ige:
        print("\n💡 ИНФОРМАЦИЯ: Обнаружены ИГЭ, разделенные по стратиграфическим уровням:")
        for ige in split_ige[:5]:  # Показываем первые 5
            print(f"   • {ige}")
        if len(split_ige) > 5:
            print(f"   • ... и еще {len(split_ige) - 5}")
        print("\n   Эти ИГЭ уже разделены по высоте и обычно НЕ следует их объединять!")
        print("   Объединяйте только если уверены, что это один стратиграфический горизонт.")
    
    # 🔥 ДОБАВЛЯЕМ СТРАТИГРАФИЧЕСКИЙ АНАЛИЗ ПЕРЕД ОБЪЕДИНЕНИЕМ
    analyzer = analyze_stratigraphy(df)
    cutting_relationships = analyzer.find_cutting_relationships()
    
    if cutting_relationships:
        print("\n⚠️  ВНИМАНИЕ: Обнаружены пересекающиеся слои!")
        print("   Эти слои НЕЛЬЗЯ объединять, так как они имеют разную стратиграфическую позицию:")
        for layer1, layer2 in cutting_relationships:
            print(f"   • {layer1} и {layer2}")
        print("\n   Рекомендуется оставить их как отдельные слои.")
    
    original_df = df.copy()
    merge_count = 0
    
    current_df = df.copy()
    merge_count = 0
    
    while True:
        unique_ige = current_df['ige_code'].unique()
        
        print(f"\nТекущее состояние ИГЭ ({len(unique_ige)} шт.):")
        
        # 🔥 ПОКАЗЫВАЕМ СТАТУС КАЖДОГО ИГЭ С УКАЗАНИЕМ КОЛИЧЕСТВА ТОЧЕК
        analysis_df = analyze_single_point_surfaces(current_df)
        for i, ige in enumerate(unique_ige, 1):
            ige_data = current_df[current_df['ige_code'] == ige]
            count = len(ige_data)
            z_min = ige_data['top_elevation'].min()
            z_max = ige_data['bottom_elevation'].max()
            z_avg = ige_data['top_elevation'].mean()
            boreholes = ige_data['borehole_name'].unique()
            
            points_info = f"({count} точек)"
            z_info = f"Z={z_min:.1f}-{z_max:.1f} м"
            boreholes_info = f"скв: {', '.join(boreholes)}"
            
            # 🔥 ПОМЕЧАЕМ СТАТУС В ЗАВИСИМОСТИ ОТ КОЛИЧЕСТВА ТОЧЕК
            if count == 1:
                status = "❌"
            elif count == 2:
                status = "⚠️"
            else:
                status = "✅"
            
            # 🔥 ПОМЕЧАЕМ СЛОИ, КОТОРЫЕ ИМЕЮТ ПЕРЕСЕКАЮЩИЕСЯ ОТНОШЕНИЯ
            is_cutting = any(ige in pair for pair in cutting_relationships for pair_layer in pair)
            cutting_warning = " ⚠️ ПЕРЕСЕКАЕТСЯ" if is_cutting else ""
            
            print(f"  {i}. {status} {ige}{cutting_warning}")
            print(f"      {points_info}, {z_info}, {boreholes_info}")
        
        print(f"\nОперации объединения (сделано объединений: {merge_count}):")
        print("  1. Объединить ИГЭ")
        print("  2. Показать детальную информацию по ИГЭ (с координатами Z)")
        print("  3. Показать стратиграфический отчет")
        print("  4. Объединить ИГЭ по стратиграфическим уровням (автоматически)")
        print("  5. 🧹 ОЧИСТИТЬ ПОВЕРХНОСТИ С МАЛЫМ КОЛИЧЕСТВОМ ТОЧЕК")
        print("  6. Завершить объединение и продолжить")
        print("  7. 🔄 ОТМЕНИТЬ ВСЕ ИЗМЕНЕНИЯ И НАЧАТЬ ЗАНОВО")
        
        choice = input("\nВыберите операцию (1/2/3/4/5/6/7) [6]: ").strip()
        if not choice:
            choice = '6'
        
        if choice == '1':
            result_df = perform_single_merge(current_df, unique_ige, cutting_relationships)
            if result_df is not None and len(result_df) == len(current_df):
                current_df = result_df
                merge_count += 1
        elif choice == '2':
            show_detailed_ige_info(current_df)
        elif choice == '3':
            analyzer_current = analyze_stratigraphy(current_df)
            print(analyzer_current.get_stratigraphy_report())
        elif choice == '4':
            result_df = merge_by_stratigraphic_levels(current_df, cutting_relationships)
            if result_df is not None and len(result_df) == len(current_df):
                current_df = result_df
                merge_count += 1
        elif choice == '5':
            result_df = interactive_surface_cleaning(current_df)
            if result_df is not None and len(result_df) <= len(current_df):
                current_df = result_df
                print("✅ Очистка поверхностей выполнена")
        elif choice == '6':
            if merge_count > 0:
                print(f"✅ Завершено {merge_count} объединений")
                print(f"   Исходно: {len(_original_df['ige_code'].unique())} ИГЭ")
                print(f"   Стало: {len(current_df['ige_code'].unique())} ИГЭ")
            else:
                print("✅ Объединение не выполнялось")
            return current_df
        elif choice == '7':
            confirm = input("❌ ОТМЕНИТЬ ВСЕ ИЗМЕНЕНИЯ и вернуться к исходным данным? (y/N): ").strip().lower()
            if confirm == 'y':
                print("🔄 Все изменения отменены, возврат к исходным данным")
                return _original_df.copy()
        else:
            print("❌ Неверный выбор! Введите 1, 2, 3, 4, 5, 6 или 7")

def merge_by_stratigraphic_levels(df, cutting_relationships):
    """Автоматическое объединение ИГЭ по стратиграфическим уровням (по координате Z)"""
    print("\n" + "="*60)
    print("АВТОМАТИЧЕСКОЕ ОБЪЕДИНЕНИЕ ПО СТРАТИГРАФИЧЕСКИМ УРОВНЯМ")
    print("="*60)
    
    # 🔥 ГРУППИРУЕМ ИГЭ ПО СРЕДНЕЙ ОТМЕТКЕ КРОВЛИ
    ige_levels = {}
    for ige in df['ige_code'].unique():
        ige_data = df[df['ige_code'] == ige]
        avg_z_top = ige_data['top_elevation'].mean()
        # Округляем до 0.5 метра для группировки
        level_key = round(avg_z_top * 2) / 2
        
        if level_key not in ige_levels:
            ige_levels[level_key] = []
        ige_levels[level_key].append(ige)
    
    # Сортируем уровни по Z (сверху вниз)
    sorted_levels = sorted(ige_levels.keys(), reverse=True)
    
    print(f"\n📊 Обнаружено {len(sorted_levels)} стратиграфических уровней:")
    for i, level in enumerate(sorted_levels, 1):
        ige_list = ige_levels[level]
        print(f"\n  Уровень {i}: Z≈{level:.1f} м")
        for j, ige in enumerate(ige_list, 1):
            ige_data = df[df['ige_code'] == ige]
            count = len(ige_data)
            z_min = ige_data['top_elevation'].min()
            z_max = ige_data['bottom_elevation'].max()
            z_avg = ige_data['top_elevation'].mean()
            boreholes = ige_data['borehole_name'].unique()
            
            # Проверяем пересекающиеся отношения
            is_cutting = any(ige in pair for pair in cutting_relationships for pair_layer in pair)
            warning = " ⚠️ ПЕРЕСЕКАЕТСЯ" if is_cutting else ""
            
            print(f"     {i}.{j}. {ige}{warning}")
            print(f"         {count} точек, Z={z_min:.1f}-{z_max:.1f} м, скважины: {', '.join(boreholes)}")
    
    # Предлагаем объединить по уровням
    print(f"\nВыберите уровни для объединения (введите номера через запятую):")
    level_choices = input("Номера уровней [все]: ").strip()
    
    levels_to_merge = []
    if not level_choices:
        levels_to_merge = sorted_levels
    else:
        try:
            selected_indices = [int(x.strip()) for x in level_choices.split(',')]
            levels_to_merge = [sorted_levels[i-1] for i in selected_indices if 1 <= i <= len(sorted_levels)]
        except (ValueError, IndexError):
            print("❌ Ошибка в формате ввода")
            return df
    
    if not levels_to_merge:
        print("❌ Не выбрано ни одного уровня")
        return df
    
    # Объединяем ИГЭ в выбранных уровнях
    total_merged = 0
    for level in levels_to_merge:
        ige_list = ige_levels[level]
        
        if len(ige_list) <= 1:
            print(f"\nℹ️  На уровне Z≈{level:.1f} м только 1 ИГЭ - пропускаем")
            continue
        
        print(f"\n🔧 Объединение уровня Z≈{level:.1f} м:")
        print(f"   ИГЭ для объединения: {', '.join(ige_list)}")
        
        # Проверяем пересекающиеся отношения
        problematic_ige = []
        for ige in ige_list:
            if any(ige in pair for pair in cutting_relationships for pair_layer in pair):
                problematic_ige.append(ige)
        
        if problematic_ige:
            print(f"   ⚠️  ВНИМАНИЕ: Следующие ИГЭ имеют пересекающиеся отношения:")
            for ige in problematic_ige:
                print(f"       - {ige}")
            confirm = input("   Всё равно продолжить объединение? (y/N): ").strip().lower()
            if confirm != 'y':
                print("   ❌ Объединение уровня отменено")
                continue
        
        # Предлагаем название для объединенного слоя
        suggested_name = f"Уровень_{level:.1f}м_объединенный"
        new_name = input(f"   Введите название для объединенного ИГЭ [{suggested_name}]: ").strip()
        if not new_name:
            new_name = suggested_name
        
        confirm = input(f"   Подтвердить объединение {len(ige_list)} ИГЭ в '{new_name}'? (y/N): ").strip().lower()
        if confirm == 'y':
            # Выполняем объединение
            for old_ige in ige_list:
                df.loc[df['ige_code'] == old_ige, 'ige_code'] = new_name
            
            total_merged += len(ige_list)
            print(f"   ✅ Успешно объединено {len(ige_list)} ИГЭ")
        else:
            print("   ❌ Объединение уровня отменено")
    
    if total_merged > 0:
        print(f"\n🎉 Всего объединено {total_merged} ИГЭ по стратиграфическим уровням")
    else:
        print(f"\nℹ️  Ни одного ИГЭ не было объединено")
    
    return df

def group_similar_ige_by_stratigraphy(unique_ige, df):
    """Группировка похожих ИГЭ по стратиграфическим уровням и ключевым словам"""
    # 🔥 СНАЧАЛА ГРУППИРУЕМ ПО СТРАТИГРАФИЧЕСКИМ УРОВНЯМ
    level_groups = {}
    
    for ige in unique_ige:
        ige_data = df[df['ige_code'] == ige]
        avg_z_top = ige_data['top_elevation'].mean()
        # Округляем до 1 метра для группировки
        level_key = f"Z≈{round(avg_z_top)}м"
        
        if level_key not in level_groups:
            level_groups[level_key] = []
        level_groups[level_key].append(ige)
    
    # 🔥 ЗАТЕМ ВНУТРИ КАЖДОГО УРОВНЯ ГРУППИРУЕМ ПО ТИПУ ГРУНТА
    final_groups = {}
    
    for level_name, level_ige_list in level_groups.items():
        type_groups = {
            'Насыпные грунты': [],
            'Супесь': [],
            'Суглинок': [],
            'Глина': [],
            'Элювиальные образования': [],
            'Песчаные': [],
            'Фундамент и конструкции': [],
            'Прочие': []
        }
        
        for ige in level_ige_list:
            ige_lower = ige.lower()
            
            if 'насыпн' in ige_lower:
                type_groups['Насыпные грунты'].append(ige)
            elif 'супесь' in ige_lower:
                type_groups['Супесь'].append(ige)
            elif 'суглинок' in ige_lower:
                type_groups['Суглинок'].append(ige)
            elif 'глин' in ige_lower:
                type_groups['Глина'].append(ige)
            elif 'элювиальн' in ige_lower or 'кора выветривания' in ige_lower:
                type_groups['Элювиальные образования'].append(ige)
            elif 'пес' in ige_lower or 'галеч' in ige_lower:
                type_groups['Песчаные'].append(ige)
            elif 'фундамент' in ige_lower or 'конструкц' in ige_lower:
                type_groups['Фундамент и конструкции'].append(ige)
            else:
                type_groups['Прочие'].append(ige)
        
        # Добавляем группы для этого уровня в финальную структуру
        for type_name, type_ige_list in type_groups.items():
            if type_ige_list:
                group_name = f"{level_name} - {type_name}"
                final_groups[group_name] = type_ige_list
    
    return final_groups

def group_similar_ige(unique_ige):
    """Старая функция группировки для обратной совместимости"""
    groups = {
        'Насыпные грунты': [],
        'Супесь': [],
        'Суглинок': [],
        'Элювиальные образования': [],
        'Песчаные': [],
        'Фундамент и конструкции': [],
        'Прочие': []
    }
    
    for ige in unique_ige:
        ige_lower = ige.lower()
        
        if 'насыпн' in ige_lower:
            groups['Насыпные грунты'].append(ige)
        elif 'супесь' in ige_lower:
            groups['Супесь'].append(ige)
        elif 'суглинок' in ige_lower:
            groups['Суглинок'].append(ige)
        elif 'элювиальн' in ige_lower or 'кора выветривания' in ige_lower:
            groups['Элювиальные образования'].append(ige)
        elif 'пес' in ige_lower or 'галеч' in ige_lower:
            groups['Песчаные'].append(ige)
        elif 'фундамент' in ige_lower or 'конструкц' in ige_lower:
            groups['Фундамент и конструкции'].append(ige)
        else:
            groups['Прочие'].append(ige)
    
    # Удаляем пустые группы
    return {k: v for k, v in groups.items() if v}

def perform_single_merge(df, unique_ige, cutting_relationships):
    """Выполнение одного объединения ИГЭ с проверкой стратиграфии"""
    # 🔥 ИСПОЛЬЗУЕМ НОВУЮ ГРУППИРОВКУ ПО СТРАТИГРАФИЧЕСКИМ УРОВНЯМ
    ige_groups = group_similar_ige_by_stratigraphy(unique_ige, df)
    
    print(f"\nВыберите ИГЭ для объединения (введите номера через запятую):")
    
    group_list = list(ige_groups.items())
    for i, (group_name, ige_list) in enumerate(group_list, 1):
        print(f"\nГруппа {i}: {group_name}")
        for j, ige in enumerate(ige_list, 1):
            ige_data = df[df['ige_code'] == ige]
            count = len(ige_data)
            z_min = ige_data['top_elevation'].min()
            z_max = ige_data['bottom_elevation'].max()
            z_avg = ige_data['top_elevation'].mean()
            boreholes = ige_data['borehole_name'].unique()
            boreholes_str = ", ".join(boreholes)
            
            z_range = f"Z={z_min:.1f}-{z_max:.1f} м (средняя кровля: {z_avg:.1f} м)"
            
            # 🔥 ПРЕДУПРЕЖДЕНИЕ О ПЕРЕСЕКАЮЩИХСЯ СЛОЯХ
            is_cutting = any(ige in pair for pair in cutting_relationships for pair_layer in pair)
            warning = " ⚠️ ПЕРЕСЕКАЕТСЯ" if is_cutting else ""
            
            print(f"   {i}.{j}. {ige}{warning}")
            print(f"       {count} точек, {z_range}")
            print(f"       скважины: {boreholes_str}")
    
    while True:
        try:
            selection = input("\nВведите номера ИГЭ для объединения (например '1.1,1.2,1.3'): ").strip()
            if not selection:
                print("❌ Объединение отменено")
                return df
            
            # Парсим выбранные номера
            selected_items = [item.strip() for item in selection.split(',')]
            ige_to_merge = []
            
            for item in selected_items:
                group_idx, item_idx = map(int, item.split('.'))
                group_name = group_list[group_idx - 1][0]
                ige_name = group_list[group_idx - 1][1][item_idx - 1]
                ige_to_merge.append(ige_name)
            
            if len(ige_to_merge) < 2:
                print("❌ Нужно выбрать хотя бы 2 ИГЭ для объединения")
                continue
            
            # 🔥 ПРОВЕРКА СТРАТИГРАФИИ
            stratigraphy_ok = True
            for ige in ige_to_merge:
                if any(ige in pair for pair in cutting_relationships for pair_layer in pair):
                    print(f"❌ ВНИМАНИЕ: Слой '{ige}' имеет пересекающиеся отношения с другими слоями!")
                    print("   Объединение таких слоев может привести к некорректной геологической модели.")
                    confirm = input("   Всё равно продолжить объединение? (y/N): ").strip().lower()
                    if confirm != 'y':
                        stratigraphy_ok = False
                        break
            
            if not stratigraphy_ok:
                continue
            
            # Выполняем операцию объединения
            return perform_merge_operation(df, ige_to_merge)
                
        except (ValueError, IndexError) as e:
            print("❌ Ошибка в формате ввода. Используйте формат '1.1,1.2,1.3'")
        except Exception as e:
            print(f"❌ Ошибка: {e}")

def perform_merge_operation(df, ige_to_merge):
    """Выполняет операцию объединения"""
    total_points = 0
    z_ranges = []
    
    for ige in ige_to_merge:
        ige_data = df[df['ige_code'] == ige]
        count = len(ige_data)
        total_points += count
        boreholes = ige_data['borehole_name'].unique()
        z_min = ige_data['top_elevation'].min()
        z_max = ige_data['bottom_elevation'].max()
        z_ranges.append((z_min, z_max))
        
        print(f"   - {ige}")
        print(f"     {count} точек, скважины: {', '.join(boreholes)}")
        print(f"     Z={z_min:.1f}-{z_max:.1f} м")
        
        # Подробная информация по каждой точке
        print(f"     Подробно по точкам:")
        for borehole in boreholes:
            borehole_data = ige_data[ige_data['borehole_name'] == borehole]
            for _, point in borehole_data.iterrows():
                z_top = point['top_elevation']
                z_bottom = point['bottom_elevation']
                thickness = point['thickness'] if 'thickness' in point and pd.notna(point['thickness']) else z_top - z_bottom
                print(f"       {borehole}: Z={z_top:.1f}-{z_bottom:.1f} м (мощность: {thickness:.1f} м)")
        print()
    
    # Анализ диапазонов Z
    overall_z_min = min(z_min for z_min, z_max in z_ranges)
    overall_z_max = max(z_max for z_min, z_max in z_ranges)
    print(f"   Общий диапазон Z после объединения: {overall_z_min:.1f}-{overall_z_max:.1f} м")
    
    # Проверяем перекрытия по Z
    overlapping = False
    for i, (z_min1, z_max1) in enumerate(z_ranges):
        for j, (z_min2, z_max2) in enumerate(z_ranges):
            if i != j and not (z_max1 < z_min2 or z_min1 > z_max2):
                overlapping = True
                break
        if overlapping:
            break
    
    if overlapping:
        print("   ⚠️  ВНИМАНИЕ: Выбранные ИГЭ имеют перекрывающиеся диапазоны Z!")
    
    print(f"   Всего точек после объединения: {total_points}")
    
    # Предлагаем автоматическое название или ручной ввод
    suggested_name = suggest_merged_name(ige_to_merge)
    new_name = input(f"\nВведите новое название для объединенного ИГЭ [{suggested_name}]: ").strip()
    if not new_name:
        new_name = suggested_name
    
    confirm = input(f"Подтвердить объединение {len(ige_to_merge)} ИГЭ в '{new_name}'? (y/N): ").strip().lower()
    if confirm == 'y':
        # Выполняем объединение
        for old_ige in ige_to_merge:
            df.loc[df['ige_code'] == old_ige, 'ige_code'] = new_name
        
        print(f"✅ Успешно объединено {len(ige_to_merge)} ИГЭ в '{new_name}'")
        return df
    else:
        print("❌ Объединение отменено")
        return df

def suggest_merged_name(ige_list):
    """Предлагает автоматическое название для объединенных ИГЭ"""
    if len(ige_list) == 0:
        return "Объединенный_слой"
    
    # Анализируем общие части в названиях
    common_words = []
    first_name_words = ige_list[0].split('_')
    
    for word in first_name_words:
        if all(word in ige for ige in ige_list):
            common_words.append(word)
    
    if common_words:
        return "_".join(common_words) + "_объединенный"
    else:
        # Берем первое слово из первого названия
        first_word = first_name_words[0] if first_name_words else "Слой"
        return f"{first_word}_объединенный"

def show_detailed_ige_info(df):
    """Показывает детальную информацию по всем ИГЭ с координатами Z"""
    print(f"\n📊 ДЕТАЛЬНАЯ ИНФОРМАЦИЯ ПО ИГЭ:")
    
    unique_ige = df['ige_code'].unique()
    for i, ige in enumerate(unique_ige, 1):
        ige_data = df[df['ige_code'] == ige]
        boreholes = ige_data['borehole_name'].unique()
        z_min = ige_data['top_elevation'].min()
        z_max = ige_data['bottom_elevation'].max()
        
        print(f"\n  {i}. {ige}:")
        print(f"     • Количество точек: {len(ige_data)}")
        print(f"     • Скважины: {', '.join(boreholes)}")
        print(f"     • Диапазон отметок: {z_min:.1f} - {z_max:.1f} м")
        
        if 'thickness' in df.columns:
            thickness_mean = ige_data['thickness'].mean()
            thickness_std = ige_data['thickness'].std()
            print(f"     • Средняя мощность: {thickness_mean:.1f} м (σ={thickness_std:.1f})")
        
        # 🔥 ДЕТАЛЬНАЯ ИНФОРМАЦИЯ ПО КАЖДОЙ ТОЧКЕ С КООРДИНАТАМИ Z
        print(f"     • Подробно по точкам:")
        for borehole in boreholes:
            borehole_data = ige_data[ige_data['borehole_name'] == borehole]
            for _, point in borehole_data.iterrows():
                z_top = point['top_elevation']
                z_bottom = point['bottom_elevation']
                thickness = point['thickness'] if 'thickness' in point and pd.notna(point['thickness']) else z_top - z_bottom
                print(f"       - {borehole}: Z={z_top:.1f}-{z_bottom:.1f} м (мощность: {thickness:.1f} м)")

def create_optimized_gempy_model(df: pd.DataFrame, extent: list, resolution: int = 20, lens_mode='auto'):
    """Создание оптимизированной GemPy модели с учетом режима линз"""
    log.info("Создание оптимизированной GemPy модели (режим линз: %s)...", lens_mode)
    
    from lens_detection import detect_lenses_auto
    
    final_lens_mode = lens_mode
    if lens_mode == 'auto':
        final_lens_mode = detect_lenses_auto(df)
    
    # 🔥 РУЧНОЕ ОБЪЕДИНЕНИЕ ИГЭ ПЕРЕД СОЗДАНИЕМ МОДЕЛИ
    original_layer_count = len(df['ige_code'].unique())
    df = manual_ige_merging(df)
    final_layer_count = len(df['ige_code'].unique())
    
    if original_layer_count != final_layer_count:
        log.info(f"📊 Итоги объединения: {original_layer_count} → {final_layer_count} ИГЭ")
    
    if final_lens_mode == 'no_lenses':
        df = filter_isolated_layers(df)
    
    # 🔥 СОЗДАЕМ ЭЛЛИПСОИДНЫЕ ЛИНЗЫ ДЛЯ ПОВЕРХНОСТЕЙ С ОДНОЙ ТОЧКОЙ
    log.info("🎯 Настройка эллипсоидных линз...")
    lens_points_df, lens_orientations_df, min_distances = interactive_lens_setup(df)
    
    # Создаем основные точки и ориентации
    points_data = []
    orientations_data = []
    
    # Анализ слоев после возможного объединения
    unique_formations = df["ige_code"].unique()
    log.info(f"📊 Создание модели для {len(unique_formations)} слоев:")
    for i, formation in enumerate(unique_formations, 1):
        formation_data = df[df["ige_code"] == formation]
        boreholes = formation_data['borehole_name'].unique()
        status = "✅" if len(formation_data) > 1 else "⚠️"
        log.info(f"  {i}. {status} {formation} ({len(formation_data)} точек, скважины: {', '.join(boreholes)})")
    
    # Создаем основные точки
    for _, row in df.iterrows():
        points_data.append({
            "X": row["x"],
            "Y": row["y"], 
            "Z": row["top_elevation"],
            "formation": row["ige_code"]
        })
    
    # Создаем основные ориентации
    for formation in df["ige_code"].unique():
        formation_data = df[df["ige_code"] == formation]
        if len(formation_data) > 0:
            if final_lens_mode == 'with_lenses':
                dip = 5.0
                azimuth = 0.0
            else:
                dip = 2.0
                azimuth = 0.0
            
            first_point = formation_data.iloc[0]
            orientations_data.append({
                "X": first_point["x"],
                "Y": first_point["y"],
                "Z": (first_point["top_elevation"] + first_point["bottom_elevation"]) / 2,
                "formation": formation,
                "dip": dip,
                "azimuth": azimuth,
                "polarity": 1.0
            })
    
    # 🔥 ИНТЕГРИРУЕМ ДАННЫЕ ЛИНЗ
    main_points_df = pd.DataFrame(points_data)
    main_orientations_df = pd.DataFrame(orientations_data)
    
    # Объединяем точки (основные + линзы)
    if not lens_points_df.empty:
        combined_points_df = pd.concat([main_points_df, lens_points_df], ignore_index=True)
        log.info(f"✅ Точки линз интегрированы: {len(main_points_df)} → {len(combined_points_df)} точек")
    else:
        combined_points_df = main_points_df
    
    # Объединяем ориентации (основные + линзы)
    if not lens_orientations_df.empty:
        lens_orientations_clean = lens_orientations_df.drop('lens_radius', axis=1)
        combined_orientations_df = pd.concat([main_orientations_df, lens_orientations_clean], ignore_index=True)
        log.info(f"✅ Ориентации линз интегрированы: {len(main_orientations_df)} → {len(combined_orientations_df)} ориентаций")
    else:
        combined_orientations_df = main_orientations_df
    
    # Сохраняем временные файлы
    points_tmp = tempfile.NamedTemporaryFile(mode="w", suffix="_points.csv", delete=False, encoding="utf-8")
    orientations_tmp = tempfile.NamedTemporaryFile(mode="w", suffix="_orientations.csv", delete=False, encoding="utf-8")
    
    combined_points_df.to_csv(points_tmp.name, index=False)
    combined_orientations_df.to_csv(orientations_tmp.name, index=False)
    
    points_tmp.close()
    orientations_tmp.close()
    
    log.info(f"📊 Итоговая модель: {len(combined_points_df)} точек, {len(combined_orientations_df)} ориентаций")
    
    # Создаем модель
    geo_model = gp.create_geomodel(
        project_name="Geological_Model",
        extent=extent,
        resolution=[resolution, resolution, resolution],
        importer_helper=gp.data.ImporterHelper(
            path_to_orientations=orientations_tmp.name,
            path_to_surface_points=points_tmp.name
        )
    )
    
    formations = list(df["ige_code"].unique())
    
    # 🔥 НАСТРАИВАЕМ ИНТЕРПОЛЯЦИЮ ДЛЯ ЛИНЗ
    if not lens_orientations_df.empty:
        configure_lens_interpolation(geo_model)
        log.info("🔄 Настроена интерполяция для эллипсоидных линз")
    
    # Создаем структурный фрейм
    log.info("🏗️ Создание структурного фрейма...")
    
    # Простой и надежный способ
    gp.map_stack_to_surfaces(
        gempy_model=geo_model,
        mapping_object={"Main_Series": formations}
    )
    
    # Настраиваем параметры интерполяции для непрерывных слоев
    if final_lens_mode == 'no_lenses':
        try:
            geo_model.interpolation_options.kernel_options.range = 1.5
            geo_model.interpolation_options.kernel_options.c_o = 2.0
            log.info("📐 Настроены параметры интерполяции для непрерывных слоев")
        except Exception as e:
            log.warning(f"Не удалось настроить параметры интерполяции: {e}")
    
    # Проверка структурного фрейма и статистика
    log.info(f"✅ Структурный фрейм настроен. Количество элементов: {len(geo_model.structural_frame.structural_elements)}")
    
    # Показываем информацию о линзах
    single_point_count = len([ige for ige in df['ige_code'].unique() if len(df[df['ige_code'] == ige]) == 1])
    if single_point_count > 0:
        log.info(f"🔍 Поверхностей с одной точкой: {single_point_count}")
        if not lens_points_df.empty:
            log.info(f"✅ Создано эллипсоидных линз: {len(lens_orientations_df)}")
            log.info(f"✅ Добавлено точек для линз: {len(lens_points_df)}")
            for _, lens in lens_orientations_df.iterrows():
                log.info(f"   • {lens['formation']}: радиус {lens['lens_radius']:.1f} м, высота 0.5 м")
    
    os.unlink(points_tmp.name)
    os.unlink(orientations_tmp.name)
    
    return geo_model, final_lens_mode

def setup_simple_structural_frame(geo_model, df):
    """Настройка простого структурного фрейма"""
    log.info("Настройка структурного фрейма...")
    
    formations = list(df['ige_code'].unique())
    
    log.info(f"Всего слоев: {len(formations)}")
    
    gp.map_stack_to_surfaces(
        gempy_model=geo_model,
        mapping_object={"Main_Series": formations}
    )
    
    log.info("Структурный фрейм настроен")