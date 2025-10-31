import logging

log = logging.getLogger(__name__)

def ask_lens_mode():
    """Спрашивает у пользователя о наличии линз в данных"""
    print("\n" + "="*50)
    print("РЕЖИМ МОДЕЛИРОВАНИЯ ЛИНЗ")
    print("="*50)
    
    print("\nОбнаружены ли в ваших скважинах линзовидные тела?")
    print("Это влияет на алгоритм построения геологических поверхностей.")
    print("\nВарианты:")
    print("  1. ДА - есть линзы (поверхности могут прерываться)")
    print("  2. НЕТ - нет линз (поверхности непрерывные)")
    print("  3. НЕ ЗНАЮ - автоматическое определение")
    
    while True:
        choice = input("\nВыберите вариант (1/2/3): ").strip()
        if choice == '1':
            print("✅ Режим: С ЛИНЗАМИ - поверхности могут прерываться")
            return 'with_lenses'
        elif choice == '2':
            print("✅ Режим: БЕЗ ЛИНЗ - поверхности непрерывные")
            return 'no_lenses'
        elif choice == '3':
            print("✅ Режим: АВТОМАТИЧЕСКОЕ ОПРЕДЕЛЕНИЕ")
            return 'auto'
        else:
            print("❌ Неверный выбор! Введите 1, 2 или 3")

def detect_lenses_auto(df):
    """Автоматическое определение наличия линз по данным"""
    log.info("Автоматическое определение линз...")
    
    lens_indications = 0
    lens_details = []
    
    # Анализ 1: Проверяем слои, которые встречаются только в одной скважине
    layer_distribution = df.groupby('ige_code')['borehole_name'].nunique()
    isolated_layers = layer_distribution[layer_distribution == 1]
    
    if len(isolated_layers) > 0:
        lens_indications += len(isolated_layers)
        for layer in isolated_layers.index:
            borehole = df[df['ige_code'] == layer]['borehole_name'].iloc[0]
            lens_details.append(f"Слой '{layer}' только в скважине {borehole}")
    
    # Анализ 2: Проверяем резкие изменения мощности слоев между скважинами
    for formation in df['ige_code'].unique():
        formation_data = df[df['ige_code'] == formation]
        if len(formation_data) > 1:
            thickness_std = formation_data['thickness'].std()
            thickness_mean = formation_data['thickness'].mean()
            if thickness_mean > 0 and thickness_std > thickness_mean * 0.8:
                lens_indications += 1
                lens_details.append(f"Слой '{formation}' имеет сильно меняющуюся мощность (std={thickness_std:.1f})")
    
    # Анализ 3: Проверяем географическое распределение слоев
    total_boreholes = len(df['borehole_name'].unique())
    for formation in df['ige_code'].unique():
        formation_data = df[df['ige_code'] == formation]
        if len(formation_data) > 2:
            coverage_ratio = len(formation_data['borehole_name'].unique()) / total_boreholes
            if coverage_ratio < 0.5:
                lens_indications += 1
                lens_details.append(f"Слой '{formation}' покрывает только {coverage_ratio:.1%} скважин")
    
    if lens_details:
        log.info("🔍 Результаты анализа линз:")
        for detail in lens_details:
            log.info(f"  • {detail}")
    
    if lens_indications >= 2:
        log.info("🔍 Автоопределение: Вероятно есть линзы (индикаторов: %d)", lens_indications)
        return 'with_lenses'
    else:
        log.info("🔍 Автоопределение: Линз вероятно нет (индикаторов: %d)", lens_indications)
        return 'no_lenses'