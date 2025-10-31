import pandas as pd
import logging
from typing import Dict, List, Tuple, Set
import numpy as np

log = logging.getLogger(__name__)

class StratigraphyAnalyzer:
    """Анализатор стратиграфической последовательности слоев"""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.borehole_sequences = self._extract_borehole_sequences()
        self.layer_relationships = self._analyze_layer_relationships()
    
    def _extract_borehole_sequences(self) -> Dict[str, List[Tuple[str, float, float]]]:
        """Извлекает последовательности слоев для каждой скважины"""
        sequences = {}
        
        for borehole in self.df['borehole_name'].unique():
            bh_data = self.df[self.df['borehole_name'] == borehole].copy()
            bh_data = bh_data.sort_values('top_elevation', ascending=False)
            
            sequence = []
            for _, row in bh_data.iterrows():
                sequence.append((
                    row['ige_code'],
                    row['top_elevation'],
                    row['bottom_elevation']
                ))
            sequences[borehole] = sequence
        
        return sequences
    
    def _analyze_layer_relationships(self) -> Dict[str, Dict]:
        """Анализирует отношения между слоями"""
        relationships = {}
        all_layers = self.df['ige_code'].unique()
        
        for layer in all_layers:
            relationships[layer] = {
                'above': set(),  # Слои, которые всегда ВЫШЕ этого слоя
                'below': set(),  # Слои, которые всегда НИЖЕ этого слоя  
                'intersects': set(),  # Слои, которые пересекаются по Z
                'cuts_through': set()  # Слои, которые разрезают этот слой
            }
        
        # Анализируем отношения для каждой пары слоев
        for layer1 in all_layers:
            for layer2 in all_layers:
                if layer1 == layer2:
                    continue
                
                relation = self._analyze_pair_relationship(layer1, layer2)
                relationships[layer1][relation].add(layer2)
        
        return relationships
    
    def _analyze_pair_relationship(self, layer1: str, layer2: str) -> str:
        """Анализирует отношение между двумя слоями"""
        layer1_data = self.df[self.df['ige_code'] == layer1]
        layer2_data = self.df[self.df['ige_code'] == layer2]
        
        # Находим скважины, где встречаются оба слоя
        common_boreholes = set(layer1_data['borehole_name']).intersection(
            set(layer2_data['borehole_name'])
        )
        
        if not common_boreholes:
            return 'intersects'  # Не можем определить без общих скважин
        
        # Анализируем отношения в общих скважинах
        above_count = 0
        below_count = 0
        intersect_count = 0
        
        for bh in common_boreholes:
            bh_layers = self.borehole_sequences[bh]
            layer1_pos = None
            layer2_pos = None
            
            for i, (layer_name, top, bottom) in enumerate(bh_layers):
                if layer_name == layer1:
                    layer1_pos = i
                    layer1_top, layer1_bottom = top, bottom
                if layer_name == layer2:
                    layer2_pos = i
                    layer2_top, layer2_bottom = top, bottom
            
            if layer1_pos is not None and layer2_pos is not None:
                # Проверяем пространственное отношение
                if layer1_bottom >= layer2_top:  # layer1 ВЫШЕ layer2
                    above_count += 1
                elif layer1_top <= layer2_bottom:  # layer1 НИЖЕ layer2
                    below_count += 1
                else:  # Пересекаются
                    intersect_count += 1
        
        # Определяем доминирующее отношение
        total = above_count + below_count + intersect_count
        if total == 0:
            return 'intersects'
        
        if above_count / total > 0.8:  # 80% уверенности
            return 'above'
        elif below_count / total > 0.8:
            return 'below'
        else:
            return 'intersects'
    
    def find_cutting_relationships(self) -> List[Tuple[str, str]]:
        """Находит пары слоев, где один слой разрезает другой"""
        cutting_pairs = []
        
        for layer1 in self.layer_relationships:
            for layer2 in self.layer_relationships[layer1]['intersects']:
                if self._is_cutting_relationship(layer1, layer2):
                    cutting_pairs.append((layer1, layer2))
        
        return cutting_pairs
    
    def _is_cutting_relationship(self, layer1: str, layer2: str) -> bool:
        """Определяет, разрезает ли один слой другой"""
        # Слой A разрезает слой B, если:
        # 1. Они пересекаются по Z
        # 2. В разных скважинах они находятся в разном стратиграфическом порядке
        # 3. Между ними нет непрерывного слоя-разделителя
        
        layer1_data = self.df[self.df['ige_code'] == layer1]
        layer2_data = self.df[self.df['ige_code'] == layer2]
        
        # Находим все возможные слои между ними
        intermediate_layers = self._find_intermediate_layers(layer1, layer2)
        
        # Если есть непрерывный слой между ними - это не разрезание
        if self._has_continuous_intermediate_layer(layer1, layer2, intermediate_layers):
            return False
        
        # Проверяем, меняется ли стратиграфический порядок
        return self._has_changing_stratigraphic_order(layer1, layer2)
    
    def _find_intermediate_layers(self, layer1: str, layer2: str) -> Set[str]:
        """Находит все слои, которые могут находиться между двумя слоями"""
        intermediate_layers = set()
        
        for bh, sequence in self.borehole_sequences.items():
            layer1_pos = None
            layer2_pos = None
            
            for i, (layer_name, _, _) in enumerate(sequence):
                if layer_name == layer1:
                    layer1_pos = i
                if layer_name == layer2:
                    layer2_pos = i
            
            if layer1_pos is not None and layer2_pos is not None:
                start, end = sorted([layer1_pos, layer2_pos])
                for i in range(start + 1, end):
                    intermediate_layers.add(sequence[i][0])
        
        return intermediate_layers
    
    def _has_continuous_intermediate_layer(self, layer1: str, layer2: str, 
                                         intermediate_layers: Set[str]) -> bool:
        """Проверяет, есть ли непрерывный слой между двумя слоями"""
        for intermediate_layer in intermediate_layers:
            # Проверяем, является ли промежуточный слой непрерывным
            if self._is_continuous_layer(intermediate_layer):
                # Проверяем, всегда ли он находится между layer1 и layer2
                if self._is_always_between(layer1, layer2, intermediate_layer):
                    return True
        return False
    
    def _is_continuous_layer(self, layer: str) -> bool:
        """Проверяет, является ли слой непрерывным (не линзой)"""
        layer_data = self.df[self.df['ige_code'] == layer]
        borehole_count = len(layer_data['borehole_name'].unique())
        total_boreholes = len(self.df['borehole_name'].unique())
        
        # Слой считается непрерывным, если встречается в >30% скважин
        return borehole_count / total_boreholes > 0.3
    
    def _is_always_between(self, layer1: str, layer2: str, intermediate: str) -> bool:
        """Проверяет, всегда ли промежуточный слой находится между двумя слоями"""
        for bh, sequence in self.borehole_sequences.items():
            positions = {}
            for i, (layer_name, _, _) in enumerate(sequence):
                if layer_name in [layer1, layer2, intermediate]:
                    positions[layer_name] = i
            
            if all(layer in positions for layer in [layer1, layer2, intermediate]):
                pos1, pos2, pos_int = positions[layer1], positions[layer2], positions[intermediate]
                if not (min(pos1, pos2) < pos_int < max(pos1, pos2)):
                    return False
        return True
    
    def _has_changing_stratigraphic_order(self, layer1: str, layer2: str) -> bool:
        """Проверяет, меняется ли стратиграфический порядок слоев"""
        above_count = 0
        below_count = 0
        
        for bh, sequence in self.borehole_sequences.items():
            layer1_pos = None
            layer2_pos = None
            
            for i, (layer_name, _, _) in enumerate(sequence):
                if layer_name == layer1:
                    layer1_pos = i
                if layer_name == layer2:
                    layer2_pos = i
            
            if layer1_pos is not None and layer2_pos is not None:
                if layer1_pos < layer2_pos:  # layer1 ВЫШЕ layer2
                    above_count += 1
                else:  # layer1 НИЖЕ layer2
                    below_count += 1
        
        # Если в разных скважинах разный порядок - значит один слой разрезает другой
        return above_count > 0 and below_count > 0
    
    def get_stratigraphy_report(self) -> str:
        """Генерирует отчет по стратиграфии"""
        report = []
        report.append("=" * 60)
        report.append("АНАЛИЗ СТРАТИГРАФИЧЕСКИХ ОТНОШЕНИЙ")
        report.append("=" * 60)
        
        cutting_relationships = self.find_cutting_relationships()
        
        if cutting_relationships:
            report.append("\n🚨 ОБНАРУЖЕНЫ СЛОИ, КОТОРЫЕ РЕЗАЮТ ДРУГИЕ СЛОИ:")
            for layer1, layer2 in cutting_relationships:
                report.append(f"   • {layer1} ←→ {layer2}")
        else:
            report.append("\n✅ Нет пересекающихся слоев - стратиграфия корректна")
        
        # Анализ непрерывности слоев
        report.append("\n📊 АНАЛИЗ НЕПРЕРЫВНОСТИ СЛОЕВ:")
        for layer in self.df['ige_code'].unique():
            layer_data = self.df[self.df['ige_code'] == layer]
            borehole_count = len(layer_data['borehole_name'].unique())
            total_boreholes = len(self.df['borehole_name'].unique())
            coverage = borehole_count / total_boreholes
            
            status = "✅ НЕПРЕРЫВНЫЙ" if coverage > 0.3 else "⚠️ ЛИНЗА"
            report.append(f"   • {layer}: {borehole_count}/{total_boreholes} скв. ({coverage:.1%}) - {status}")
        
        return "\n".join(report)

def analyze_stratigraphy(df: pd.DataFrame) -> StratigraphyAnalyzer:
    """Основная функция анализа стратиграфии"""
    log.info("🔍 Анализ стратиграфических отношений...")
    analyzer = StratigraphyAnalyzer(df)
    
    # Генерируем и выводим отчет
    report = analyzer.get_stratigraphy_report()
    print(report)
    
    return analyzer