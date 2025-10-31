import pyvista as pv
import numpy as np
import matplotlib.pyplot as plt
import logging

log = logging.getLogger(__name__)

def add_borehole_points_for_layer(plotter, df, layer_name):
    """Добавление точек скважин только для указанного слоя"""
    try:
        # Фильтруем данные только для текущего слоя
        layer_data = df[df['ige_code'] == layer_name]
        
        if len(layer_data) == 0:
            return
        
        # Используем уникальный цвет для этого слоя
        unique_layers = df['ige_code'].unique()
        layer_index = list(unique_layers).index(layer_name)
        color = plt.cm.Set3(layer_index / len(unique_layers))
        
        for _, row in layer_data.iterrows():
            x, y, z = row['x'], row['y'], row['top_elevation']
            
            sphere = pv.Sphere(radius=0.5, center=(x, y, z))
            
            plotter.add_mesh(
                sphere,
                color=color[:3],
                show_scalar_bar=False,
                name=f"borehole_{row['borehole_name']}_{layer_name}"
            )
        
        log.info(f"  Добавлено {len(layer_data)} точек для слоя {layer_name}")
        
    except Exception as e:
        log.warning(f"Не удалось добавить точки для слоя {layer_name}: {e}")

def add_borehole_points_to_3d(plotter, df):
    """Добавление точек скважин в 3D визуализацию с цветами из CSV"""
    try:
        unique_ige = df['ige_code'].unique()
        colors = plt.cm.Set3(np.linspace(0, 1, len(unique_ige)))
        ige_colors = {ige: colors[i] for i, ige in enumerate(unique_ige)}
        
        for borehole in df['borehole_name'].unique():
            borehole_data = df[df['borehole_name'] == borehole]
            
            for _, row in borehole_data.iterrows():
                x, y, z = row['x'], row['y'], row['top_elevation']
                ige = row['ige_code']
                
                color = ige_colors.get(ige, [1, 0, 0])
                sphere = pv.Sphere(radius=0.3, center=(x, y, z))
                
                plotter.add_mesh(
                    sphere,
                    color=color[:3],
                    show_scalar_bar=False,
                    name=f"borehole_{borehole}_{ige}"
                )
        
        log.info(f"Добавлено {len(df)} точек скважин с {len(unique_ige)} цветами ИГЭ")
        
    except Exception as e:
        log.warning(f"Не удалось добавить точки скважин: {e}")

# ... остальные функции остаются без изменений