import pandas as pd
import logging
from typing import List, Tuple
from config import PROBLEM_ZONES

log = logging.getLogger(__name__)

def detect_columns(cols: List[str]) -> dict:
    """Авто-определение соответствия столбцов к ожидаемым именам."""
    mapping = {}
    for c in cols:
        cl = c.lower()
        if any(k in cl for k in ("скважин", "скважина", "borehole", "well", "name", "id")):
            mapping[c] = "borehole_name"
        elif cl in ("x", "lon", "longitude", "east"):
            mapping[c] = "x"
        elif cl in ("y", "lat", "latitude", "north"):
            mapping[c] = "y"
        elif "top" in cl or "кровл" in cl or "верх" in cl:
            mapping[c] = "top_elevation"
        elif "bottom" in cl or "подошв" in cl or "низ" in cl:
            mapping[c] = "bottom_elevation"
        elif "ige" in cl or "литолог" in cl or "слой" in cl or "formation" in cl:
            mapping[c] = "ige_code"
        elif "thickness" in cl or "мощность" in cl or "толщина" in cl:
            mapping[c] = "thickness"
    return mapping

def load_data(csv_file_path: str) -> pd.DataFrame:
    """Загрузка CSV с обработкой русской локали."""
    log.info("Загрузка данных из '%s' ...", csv_file_path)
    
    encodings = ["utf-8", "cp1251", "windows-1251", "iso-8859-1"]
    df = None
    
    for enc in encodings:
        try:
            df = pd.read_csv(csv_file_path, sep=";", decimal=",", encoding=enc)
            log.info("Загружено с кодировкой %s (sep=';', decimal=',')", enc)
            break
        except Exception as e:
            log.debug("Не удалось загрузить с кодировкой %s: %s", enc, e)
            continue
    
    if df is None:
        try:
            df = pd.read_csv(csv_file_path, engine="python", sep=None, decimal=".")
            log.info("Загружено с автоподбором разделителя")
        except Exception as e:
            log.error("Не удалось прочитать CSV: %s", e)
            raise

    # Авто-переименование колонок
    col_map = detect_columns(list(df.columns))
    if col_map:
        df = df.rename(columns=col_map)
        log.info("Переименованы столбцы: %s", col_map)
    else:
        log.warning("Не найдено автоматических соответствий столбцов.")

    # Проверяем обязательные колонки
    required = ["borehole_name", "x", "y", "top_elevation", "bottom_elevation", "ige_code"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        available = list(df.columns)
        log.warning("Отсутствуют столбцы: %s. Доступные столбцы: %s", missing, available)
        raise ValueError(f"Отсутствуют обязательные столбцы в CSV: {missing}")

    # Приводим типы с обработкой русской локали
    for num_col in ("x", "y", "top_elevation", "bottom_elevation"):
        if df[num_col].dtype == 'object':
            df[num_col] = df[num_col].astype(str).str.replace(',', '.')
        df[num_col] = pd.to_numeric(df[num_col], errors="coerce")
    
    # Обработка столбца thickness (если есть)
    if 'thickness' in df.columns:
        if df['thickness'].dtype == 'object':
            df['thickness'] = df['thickness'].astype(str).str.replace(',', '.')
        df['thickness'] = pd.to_numeric(df['thickness'], errors="coerce")
        log.info("Столбец 'thickness' преобразован в числовой формат")
    
    df["ige_code"] = df["ige_code"].astype(str)
    df["borehole_name"] = df["borehole_name"].astype(str)

    # Удаляем явно некорректные строки
    before = len(df)
    df = df.dropna(subset=["x", "y", "top_elevation", "ige_code"])
    
    # Удаляем пустые строки
    df = df.dropna(how='all')
    
    log.info("Строк после очистки: %d (из %d)", len(df), before)
    
    return df

def filter_problematic_layers(df, problem_zones=PROBLEM_ZONES):
    """Фильтрует слои в проблемных зонах"""
    log.info("🔍 Фильтрация проблемных слоев...")
    
    mask = (
        (df['top_elevation'].between(442, 444)) | 
        (df['bottom_elevation'].between(442, 444))
    )
    
    problem_layers = df[mask]
    if not problem_layers.empty:
        log.warning(f"⚠️ Обнаружено {len(problem_layers)} слоев в проблемной зоне Z≈443:")
        for _, row in problem_layers.iterrows():
            log.warning(f"   - {row['borehole_name']}: {row['ige_code']} (Z={row['top_elevation']:.1f}-{row['bottom_elevation']:.1f})")
    
    filtered_df = df[~mask]
    log.info(f"✅ После фильтрации: {len(filtered_df)} слоев (удалено {len(problem_layers)})")
    
    return filtered_df

def filter_isolated_layers(df: pd.DataFrame) -> pd.DataFrame:
    """Фильтрует изолированные слои (линзы) для режима 'Без линз'."""
    log.info("🔍 Фильтрация изолированных слоев для режима 'Без линз'...")
    
    layer_distribution = df.groupby('ige_code')['borehole_name'].nunique()
    isolated_layers = layer_distribution[layer_distribution == 1].index.tolist()
    
    if isolated_layers:
        log.warning(f"⚠️ Обнаружено {len(isolated_layers)} потенциальных линз:")
        for layer in isolated_layers:
            borehole = df[df['ige_code'] == layer]['borehole_name'].iloc[0]
            log.warning(f"   - {layer} (только в скважине {borehole})")
        
        filtered_df = df[~df['ige_code'].isin(isolated_layers)]
        log.info(f"✅ После фильтрации: {len(filtered_df)} слоев (удалено {len(isolated_layers)} изолированных слоев)")
        
        if len(isolated_layers) > 0:
            log.warning("💡 В режиме 'Без линз' изолированные слои удаляются для обеспечения непрерывности геологических поверхностей")
            
        return filtered_df
    else:
        log.info("✅ Изолированные слои не обнаружены - все слои продолжаются в нескольких скважинах")
        return df

def prepare_gempy_data(df: pd.DataFrame, buffer_size: float) -> Tuple[List[float], pd.DataFrame]:
    """Подготовка данных для GemPy - БЕЗ ФИЛЬТРАЦИИ ПРОБЛЕМНЫХ ЗОН"""
    log.info("Подготовка данных для GemPy (buffer=%s)", buffer_size)

    # 🔥 ВАЖНО: НИКАКОЙ ФИЛЬТРАЦИИ ПРОБЛЕМНЫХ СЛОЕВ!
    log.info("✅ Все слои сохранены (фильтрация отключена)")

    x_min, x_max = df["x"].min() - buffer_size, df["x"].max() + buffer_size
    y_min, y_max = df["y"].min() - buffer_size, df["y"].max() + buffer_size
    z_min, z_max = df["bottom_elevation"].min() - 5, df["top_elevation"].max() + 5
    
    extent = [x_min, x_max, y_min, y_max, z_min, z_max]
    log.info("Границы модели:")
    log.info("  X: [%0.1f, %0.1f]", x_min, x_max)
    log.info("  Y: [%0.1f, %0.1f]", y_min, y_max) 
    log.info("  Z: [%0.1f, %0.1f]", z_min, z_max)

    return extent, df