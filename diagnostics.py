import logging
import pandas as pd

log = logging.getLogger(__name__)

def analyze_data_structure(df):
    """Анализ структуры данных для диагностики проблем с поверхностями"""
    print("\n" + "="*60)
    print("ДИАГНОСТИКА СТРУКТУРЫ ДАННЫХ")
    print("="*60)
    
    # Анализ по скважинам
    boreholes = df['borehole_name'].unique()
    print(f"\n📊 Анализ по скважинам (всего {len(boreholes)}):")
    
    for borehole in boreholes:
        bh_data = df[df['borehole_name'] == borehole].sort_values('top_elevation', ascending=False)
        print(f"\n  Скважина {borehole}:")
        for _, layer in bh_data.iterrows():
            thickness_info = ""
            if 'thickness' in df.columns and pd.notna(layer.get('thickness')):
                thickness_info = f" (мощность: {layer['thickness']}м)"
            print(f"    - {layer['ige_code']}: {layer['top_elevation']:.1f}-{layer['bottom_elevation']:.1f}{thickness_info}")
    
    # Анализ пересечений слоев
    print(f"\n🔍 Анализ пересечений слоев:")
    formations = df['ige_code'].unique()
    
    for formation in formations:
        formation_data = df[df['ige_code'] == formation]
        print(f"\n  {formation}:")
        print(f"    Встречается в {len(formation_data)} скважинах")
        
        # Проверяем диапазон отметок
        min_top = formation_data['top_elevation'].min()
        max_top = formation_data['top_elevation'].max()
        min_bottom = formation_data['bottom_elevation'].min()
        max_bottom = formation_data['bottom_elevation'].max()
        
        print(f"    Диапазон кровли: {min_top:.1f} - {max_top:.1f}")
        print(f"    Диапазон подошвы: {min_bottom:.1f} - {max_bottom:.1f}")
        
        # Проверяем перекрытия с другими слоями
        overlapping_layers = []
        for other_formation in formations:
            if other_formation != formation:
                other_data = df[df['ige_code'] == other_formation]
                other_min_top = other_data['top_elevation'].min()
                other_max_bottom = other_data['bottom_elevation'].max()
                
                # Проверяем перекрытие диапазонов
                if not (max_bottom < other_min_top or min_top > other_max_bottom):
                    overlapping_layers.append(other_formation)
        
        if overlapping_layers:
            print(f"    ⚠️ Перекрывается со слоями: {', '.join(overlapping_layers[:3])}...")
        else:
            print(f"    ✅ Нет перекрытий с другими слоями")

def check_problematic_layers(df):
    """Проверка проблемных слоев"""
    print(f"\n🚨 ПРОВЕРКА ПРОБЛЕМНЫХ СЛОЕВ:")
    
    # Слои с малым количеством точек
    formation_counts = df.groupby('ige_code').size()
    sparse_layers = formation_counts[formation_counts == 1]
    
    if len(sparse_layers) > 0:
        print(f"  Слои только с одной точкой:")
        for layer in sparse_layers.index:
            print(f"    - {layer}")
    
    # 🔥 ПРОВЕРКА НАЛИЧИЯ СТОЛБЦА THICKNESS ПЕРЕД АНАЛИЗОМ
    if 'thickness' in df.columns:
        try:
            # Слои с аномальными мощностями
            formation_stats = df.groupby('ige_code')['thickness'].agg(['min', 'max', 'mean'])
            thin_layers = formation_stats[formation_stats['max'] < 1.0]
            thick_layers = formation_stats[formation_stats['min'] > 20.0]
            
            if len(thin_layers) > 0:
                print(f"  Слои с малой мощностью (<1м):")
                for layer in thin_layers.index:
                    print(f"    - {layer} (макс. {thin_layers.loc[layer, 'max']:.1f}м)")
            
            if len(thick_layers) > 0:
                print(f"  Слои с большой мощностью (>20м):")
                for layer in thick_layers.index:
                    print(f"    - {layer} (мин. {thick_layers.loc[layer, 'min']:.1f}м)")
        except Exception as e:
            print(f"  ⚠️ Ошибка при анализе мощностей: {e}")
    else:
        print(f"  ℹ️ Столбец 'thickness' отсутствует в данных")