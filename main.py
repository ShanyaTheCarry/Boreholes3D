import os
import sys
import logging
from utils import install_required_packages
from data_loader import load_data, prepare_gempy_data
from lens_detection import ask_lens_mode
from gempy_model import create_optimized_gempy_model, setup_simple_structural_frame
from visualization import create_visualizations, create_2d_cross_sections_fast, create_cross_sections
from export import export_surfaces_to_stl
from stratigraphy_analyzer import analyze_stratigraphy
from stratigraphy_splitter import interactive_stratigraphy_split, check_for_processed_file, load_processed_data
import gempy as gp
import pandas as pd
from surface_cleaner import interactive_surface_cleaning, auto_clean_surfaces

# Настройка логирования
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger(__name__)

def interactive_settings():
    """Интерактивное меню настроек"""
    from config import DEFAULT_RESOLUTION, DEFAULT_BUFFER
    
    print("\n" + "="*50)
    print("НАСТРОЙКИ ГЕОЛОГИЧЕСКОЙ МОДЕЛИ")
    print("="*50)
    
    csv_files = [f for f in os.listdir('.') if f.endswith('.csv')]
    if not csv_files:
        print("❌ В текущей директории нет CSV файлов!")
        sys.exit(1)
    
    # Проверяем наличие обработанных файлов
    processed_files = []
    for csv_file in csv_files:
        if csv_file.endswith('_processed.csv'):
            processed_files.append(csv_file)
    
    print("\nДоступные CSV файлы:")
    for i, file in enumerate(csv_files, 1):
        if file in processed_files:
            print(f"  {i}. {file} ✅ (ОБРАБОТАННЫЙ)")
        else:
            print(f"  {i}. {file}")
    
    while True:
        try:
            choice = int(input(f"\nВыберите файл (1-{len(csv_files)}): "))
            if 1 <= choice <= len(csv_files):
                csv_file = csv_files[choice-1]
                break
            else:
                print("❌ Неверный выбор!")
        except ValueError:
            print("❌ Введите число!")
    
    # Если выбран обычный файл, проверяем есть ли обработанная версия
    if not csv_file.endswith('_processed.csv'):
        processed_path = check_for_processed_file(csv_file)
        if processed_path:
            print(f"\n💡 Найден обработанный файл: {os.path.basename(processed_path)}")
            use_processed = input("Использовать обработанные данные? (Y/n): ").strip().lower()
            if not use_processed or use_processed == 'y':
                csv_file = processed_path
    
    print(f"\nНастройка разрешения модели (влияет на качество и скорость)")
    print(f"Рекомендуется: 20-50 (по умолчанию: {DEFAULT_RESOLUTION})")
    while True:
        try:
            resolution = input(f"Разрешение [{DEFAULT_RESOLUTION}]: ").strip()
            if not resolution:
                resolution = DEFAULT_RESOLUTION
                break
            resolution = int(resolution)
            from config import MIN_RESOLUTION, MAX_RESOLUTION
            if MIN_RESOLUTION <= resolution <= MAX_RESOLUTION:
                break
            else:
                print(f"❌ Разрешение должно быть от {MIN_RESOLUTION} до {MAX_RESOLUTION}!")
        except ValueError:
            print("❌ Введите число!")
    
    print(f"\nНастройка буферного пространства вокруг данных (метры)")
    print(f"Рекомендуется: 5-15 (по умолчанию: {DEFAULT_BUFFER})")
    while True:
        try:
            buffer_input = input(f"Буфер [{DEFAULT_BUFFER}]: ").strip()
            if not buffer_input:
                buffer = DEFAULT_BUFFER
                break
            buffer = float(buffer_input)
            if buffer > 0:
                break
            else:
                print("❌ Буфер должен быть положительным числом!")
        except ValueError:
            print("❌ Введите число!")
    
    from lens_detection import ask_lens_mode
    lens_mode = ask_lens_mode()
    
    print("\n" + "="*50)
    print("НАСТРОЙКИ ПРИМЕНЕНЫ:")
    print(f"  Файл: {csv_file}")
    print(f"  Разрешение: {resolution}")
    print(f"  Буфер: {buffer} м")
    print(f"  Режим линз: {lens_mode}")
    print("="*50)
    
    return csv_file, resolution, buffer, lens_mode

def run_pipeline(csv_file, resolution, buffer, lens_mode):
    """Основной пайплайн обработки"""
    # Загружаем данные
    if csv_file.endswith('_processed.csv'):
        df = load_processed_data(csv_file)
        log.info("📁 Используются предварительно обработанные данные")
    else:
        df = load_data(csv_file)
    
    log.info("📊 Анализ исходных данных...")
    original_layers = len(df['ige_code'].unique())
    log.info(f"  Исходное количество ИГЭ: {original_layers}")
    
    # 🔥 АВТОМАТИЧЕСКОЕ РАЗДЕЛЕНИЕ ИГЭ ПО СТРАТИГРАФИИ (только для необработанных данных)
    if not csv_file.endswith('_processed.csv'):
        log.info("🔍 Анализ стратиграфического распределения ИГЭ...")
        df = interactive_stratigraphy_split(df, csv_file)
        
        # Показываем результаты разделения
        after_split_count = len(df['ige_code'].unique())
        if after_split_count > original_layers:
            log.info(f"✅ ИГЭ разделены по стратиграфии: {original_layers} → {after_split_count}")
    
    # 🔥 ДОБАВЛЯЕМ ОЧИСТКУ ПОВЕРХНОСТЕЙ С МАЛЫМ КОЛИЧЕСТВОМ ТОЧЕК
    log.info("🧹 Очистка поверхностей с малым количеством точек...")
    df = interactive_surface_cleaning(df)
    
    # Дальше стратиграфический анализ как обычно
    analyzer = analyze_stratigraphy(df)
    
    extent, df = prepare_gempy_data(df, buffer_size=buffer)

    try:
        log.info("🚀 Запуск расчета...")
        start_time = pd.Timestamp.now()
        
        # Создание модели (включая ручное объединение ИГЭ)
        geo_model, final_lens_mode = create_optimized_gempy_model(df, extent, resolution=resolution, lens_mode=lens_mode)
        
        # Диагностика после возможного объединения
        final_layers = len(df['ige_code'].unique())
        if final_layers < original_layers:
            log.info(f"✅ ИГЭ объединены: {original_layers} → {final_layers}")
        
        print(f"\n🔍 ДИАГНОСТИКА МОДЕЛИ:")
        print(f"  Количество поверхностей в модели: {len(geo_model.structural_frame.structural_elements)}")
        print("  Список поверхностей:")
        for i, element in enumerate(geo_model.structural_frame.structural_elements):
            if element.name != 'basement':
                point_count = len(df[df['ige_code'] == element.name])
                status = "✅" if point_count >= 3 else "⚠️" if point_count == 2 else "❌"
                print(f"    {i+1}. {status} {element.name} ({point_count} точек)")
        
        setup_simple_structural_frame(geo_model, df)
        geo_model.update_transform()
        
        log.info("🧮 Вычисление 3D модели...")
        gp.compute_model(geo_model)
        
        # Диагностика после вычисления
        print(f"\n🔍 РЕЗУЛЬТАТЫ ВЫЧИСЛЕНИЯ:")
        print(f"  Количество рассчитанных поверхностей: {len(geo_model.solutions.dc_meshes)}")
        for i, mesh in enumerate(geo_model.solutions.dc_meshes):
            vertices_count = len(mesh.vertices) if hasattr(mesh, 'vertices') else 0
            surface_name = geo_model.structural_frame.structural_elements[i].name
            if surface_name != 'basement':
                status = "✅" if vertices_count > 0 else "❌"
                print(f"    {i+1}. {status} {surface_name}: {vertices_count} вершин")
        
        calculation_time = (pd.Timestamp.now() - start_time).total_seconds()
        log.info("✅ 3D модель успешно вычислена за %.1f секунд", calculation_time)
        log.info(f"✅ Создано поверхностей: {len([m for m in geo_model.solutions.dc_meshes if len(m.vertices) > 0])}")

        # Экспорт и визуализация
        log.info("📤 Экспорт моделей...")
        stl_files = export_surfaces_to_stl(geo_model, "3d_models")
        
        if stl_files:
            log.info(f"✅ Успешно создано {len(stl_files)} файлов STL")
            print(f"\n📁 Экспортированные файлы:")
            for stl_file in stl_files:
                print(f"  - {os.path.basename(stl_file)}")
        else:
            log.warning("⚠️ STL файлы не созданы")

        create_visualizations(geo_model, df)
        create_2d_cross_sections_fast(geo_model, df)
        create_cross_sections(geo_model, df)

        log.info("🎉 ОБРАБОТКА ЗАВЕРШЕНА!")
        log.info("📁 Результаты:")
        log.info(f"  - Создано поверхностей: {len(stl_files)}")
        log.info(f"  - Папка с STL: 3d_models/")
        log.info(f"  - Пошаговые визуализации: layer_visualizations/")
        
    except Exception as e:
        log.error("Ошибка при создании модели: %s", e)
        raise

def main():
    # Устанавливаем необходимые пакеты
    install_required_packages()
    
    # Устанавливаем бэкенд
    os.environ["DEFAULT_BACKEND"] = "numpy"

    print("="*60)
    print("           ГЕОЛОГИЧЕСКОЕ МОДЕЛИРОВАНИЕ")
    print("="*60)
    
    csv_file, resolution, buffer, lens_mode = interactive_settings()
    
    input("\nНажмите Enter для запуска расчета...")
    
    try:
        run_pipeline(csv_file, resolution, buffer, lens_mode)
        log.info("✅ Готово!")
    except Exception:
        log.exception("❌ Критическая ошибка в пайплайне.")
        sys.exit(1)

if __name__ == "__main__":
    main()