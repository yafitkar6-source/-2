# -*- coding: utf-8 -*-
"""
מודול תכנון תרחישים (Scenario Planning)
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime
from dataclasses import dataclass


@dataclass
class Scenario:
    """מבנה תרחיש"""
    name: str
    description: str
    adjustments: Dict
    created_at: datetime
    forecast: Optional[pd.DataFrame] = None


class ScenarioPlanner:
    """תכנון ותרחישים (What-If Analysis)"""
    
    def __init__(self, base_forecast: pd.DataFrame = None):
        self.base = base_forecast.copy() if base_forecast is not None else pd.DataFrame()
        self.scenarios: Dict[str, Scenario] = {}
    
    def set_base_forecast(self, forecast: pd.DataFrame) -> None:
        """קובע תחזית בסיס"""
        self.base = forecast.copy()
    
    def create_scenario(self, name: str,
                       description: str,
                       adjustments: Dict) -> pd.DataFrame:
        """
        יוצר תרחיש עם שינויים
        
        adjustments יכול לכלול:
        - overall_change: שינוי אחוזי כללי (0.1 = 10% עלייה)
        - category_changes: {קטגוריה: שינוי} 
        - one_time_events: [{month: X, amount: Y, description: Z}]
        - growth_rate: קצב צמיחה חודשי
        """
        if self.base.empty:
            raise ValueError("לא הוגדרה תחזית בסיס")
        
        scenario_df = self.base.copy()
        forecast_col = 'תחזית' if 'תחזית' in scenario_df.columns else 'yhat'
        
        # שינוי כללי
        if 'overall_change' in adjustments:
            change = adjustments['overall_change']
            scenario_df[forecast_col] *= (1 + change)
        
        # שינוי לפי קטגוריה
        if 'category_changes' in adjustments and 'קטגוריה' in scenario_df.columns:
            for category, change in adjustments['category_changes'].items():
                mask = scenario_df['קטגוריה'] == category
                scenario_df.loc[mask, forecast_col] *= (1 + change)
        
        # אירועים חד-פעמיים
        if 'one_time_events' in adjustments:
            date_col = 'תאריך' if 'תאריך' in scenario_df.columns else 'ds'
            
            for event in adjustments['one_time_events']:
                month = event.get('month')
                amount = event.get('amount', 0)
                
                if month and date_col in scenario_df.columns:
                    scenario_df[date_col] = pd.to_datetime(scenario_df[date_col])
                    mask = scenario_df[date_col].dt.month == month
                    scenario_df.loc[mask, forecast_col] += amount
        
        # קצב צמיחה
        if 'growth_rate' in adjustments:
            rate = adjustments['growth_rate']
            n = len(scenario_df)
            growth_factors = [(1 + rate) ** i for i in range(n)]
            scenario_df[forecast_col] *= growth_factors
        
        # שמירת התרחיש
        self.scenarios[name] = Scenario(
            name=name,
            description=description,
            adjustments=adjustments,
            created_at=datetime.now(),
            forecast=scenario_df
        )
        
        return scenario_df
    
    def create_optimistic_scenario(self, improvement_pct: float = 0.15) -> pd.DataFrame:
        """יוצר תרחיש אופטימי"""
        return self.create_scenario(
            name='אופטימי',
            description=f'תרחיש אופטימי - ירידה של {improvement_pct*100}% בהוצאות',
            adjustments={'overall_change': -improvement_pct}
        )
    
    def create_pessimistic_scenario(self, deterioration_pct: float = 0.20) -> pd.DataFrame:
        """יוצר תרחיש פסימי"""
        return self.create_scenario(
            name='פסימי',
            description=f'תרחיש פסימי - עלייה של {deterioration_pct*100}% בהוצאות',
            adjustments={'overall_change': deterioration_pct}
        )
    
    def create_realistic_scenario(self, adjustments: Dict = None) -> pd.DataFrame:
        """יוצר תרחיש ריאלי"""
        adjustments = adjustments or {'overall_change': 0.05}
        
        return self.create_scenario(
            name='ריאלי',
            description='תרחיש ריאלי - התאמות קלות',
            adjustments=adjustments
        )
    
    def compare_scenarios(self) -> pd.DataFrame:
        """משווה בין כל התרחישים"""
        if not self.scenarios:
            return pd.DataFrame()
        
        forecast_col = 'תחזית' if 'תחזית' in self.base.columns else 'yhat'
        date_col = 'תאריך' if 'תאריך' in self.base.columns else 'ds'
        
        comparison = pd.DataFrame()
        
        if date_col in self.base.columns:
            comparison[date_col] = self.base[date_col]
        
        comparison['בסיס'] = self.base[forecast_col]
        
        for name, scenario in self.scenarios.items():
            comparison[name] = scenario.forecast[forecast_col].values
            comparison[f'{name}_פער'] = comparison[name] - comparison['בסיס']
            comparison[f'{name}_פער_%'] = (
                (comparison[name] - comparison['בסיס']) / 
                comparison['בסיס'].replace(0, 1) * 100
            ).round(1)
        
        return comparison
    
    def get_scenario_summary(self) -> pd.DataFrame:
        """סיכום תרחישים"""
        if not self.scenarios:
            return pd.DataFrame()
        
        forecast_col = 'תחזית' if 'תחזית' in self.base.columns else 'yhat'
        base_total = self.base[forecast_col].sum()
        
        summaries = [{
            'תרחיש': 'בסיס',
            'סה"כ': base_total,
            'פער מבסיס': 0,
            'פער %': 0,
            'תיאור': 'תחזית מקורית'
        }]
        
        for name, scenario in self.scenarios.items():
            scenario_total = scenario.forecast[forecast_col].sum()
            
            summaries.append({
                'תרחיש': name,
                'סה"כ': scenario_total,
                'פער מבסיס': scenario_total - base_total,
                'פער %': round((scenario_total - base_total) / base_total * 100, 1),
                'תיאור': scenario.description
            })
        
        return pd.DataFrame(summaries)
    
    def sensitivity_analysis(self, parameter: str,
                            values: List[float]) -> pd.DataFrame:
        """ניתוח רגישות"""
        forecast_col = 'תחזית' if 'תחזית' in self.base.columns else 'yhat'
        base_total = self.base[forecast_col].sum()
        
        results = []
        
        for value in values:
            # יצירת תרחיש
            temp_scenario = self.base.copy()
            temp_scenario[forecast_col] *= (1 + value)
            scenario_total = temp_scenario[forecast_col].sum()
            
            results.append({
                'parameter_value': value,
                'parameter_pct': f'{value*100:+.0f}%',
                'total': scenario_total,
                'delta': scenario_total - base_total,
                'delta_pct': round((scenario_total - base_total) / base_total * 100, 1)
            })
        
        return pd.DataFrame(results)
    
    def monte_carlo_simulation(self, n_simulations: int = 1000,
                               volatility: float = 0.15) -> Dict:
        """סימולציית מונטה קרלו"""
        if self.base.empty:
            return {}
        
        forecast_col = 'תחזית' if 'תחזית' in self.base.columns else 'yhat'
        base_values = self.base[forecast_col].values
        
        simulations = []
        
        for _ in range(n_simulations):
            # יצירת שינויים אקראיים
            random_factors = np.random.normal(1, volatility, len(base_values))
            simulated = base_values * random_factors
            simulations.append(simulated.sum())
        
        simulations = np.array(simulations)
        
        return {
            'mean': round(simulations.mean(), 0),
            'std': round(simulations.std(), 0),
            'min': round(simulations.min(), 0),
            'max': round(simulations.max(), 0),
            'percentile_5': round(np.percentile(simulations, 5), 0),
            'percentile_25': round(np.percentile(simulations, 25), 0),
            'percentile_50': round(np.percentile(simulations, 50), 0),
            'percentile_75': round(np.percentile(simulations, 75), 0),
            'percentile_95': round(np.percentile(simulations, 95), 0),
            'probability_over_budget': round(
                (simulations > base_values.sum()).mean() * 100, 1
            )
        }
    
    def export_all_scenarios(self, output_path: str) -> None:
        """מייצא את כל התרחישים לאקסל"""
        with pd.ExcelWriter(output_path, engine='xlsxwriter') as writer:
            # בסיס
            self.base.to_excel(writer, sheet_name='בסיס', index=False)
            
            # תרחישים
            for name, scenario in self.scenarios.items():
                sheet_name = name[:31]  # מגבלת אקסל
                scenario.forecast.to_excel(writer, sheet_name=sheet_name, index=False)
            
            # השוואה
            comparison = self.compare_scenarios()
            if not comparison.empty:
                comparison.to_excel(writer, sheet_name='השוואה', index=False)
            
            # סיכום
            summary = self.get_scenario_summary()
            if not summary.empty:
                summary.to_excel(writer, sheet_name='סיכום', index=False)

