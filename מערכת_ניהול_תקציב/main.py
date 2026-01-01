# -*- coding: utf-8 -*-
"""
מערכת אינטליגנציה תקציבית אחודה
משלבת Prophet + Isolation Forest + Z-Score
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass
from pathlib import Path

from scipy import stats
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

# ייבוא הגדרות
from config import (
    PROPHET_CONFIG, ISOLATION_FOREST_CONFIG, 
    ZSCORE_CONFIG, IQR_CONFIG, ALERT_THRESHOLDS,
    EXCEL_SCHEMA, AlertSeverity
)


@dataclass
class Alert:
    """מבנה התראה"""
    type: str
    severity: str
    message: str
    project: str
    value: float
    threshold: float
    recommended_action: str
    timestamp: datetime


class UnifiedBudgetIntelligence:
    """
    מערכת אינטליגנציה תקציבית אחודה
    משלבת Prophet + Isolation Forest + Z-Score
    """
    
    def __init__(self, config: Dict = None):
        """אתחול המערכת"""
        self.config = {
            'prophet': PROPHET_CONFIG,
            'isolation_forest': ISOLATION_FOREST_CONFIG,
            'zscore': ZSCORE_CONFIG,
            'iqr': IQR_CONFIG,
            'alert_thresholds': ALERT_THRESHOLDS
        }
        
        if config:
            self.config.update(config)
        
        # מודלים
        self.prophet_model = None
        self.isolation_forest = None
        self.scaler = StandardScaler()
        
        # נתונים
        self.historical_data = None
        self.forecast_data = None
        self.anomalies = None
        self.alerts: List[Alert] = []
    
    # ==========================================
    # טעינה ועיבוד נתונים
    # ==========================================
    
    def load_data(self, excel_path: str, 
                  sheet_name: str = 0) -> pd.DataFrame:
        """טוען נתונים מאקסל"""
        df = pd.read_excel(excel_path, sheet_name=sheet_name, engine='openpyxl')
        df = self._clean_data(df)
        self.historical_data = df
        print(f"נטענו {len(df)} שורות מ-{excel_path}")
        return df
    
    def _clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """ניקוי ווולידציה של נתונים"""
        df.columns = df.columns.str.strip()
        
        if 'תאריך' in df.columns:
            df['תאריך'] = pd.to_datetime(df['תאריך'], errors='coerce')
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        df[numeric_cols] = df[numeric_cols].fillna(0)
        df = df.dropna(how='all')
        
        return df
    
    def validate_schema(self, df: pd.DataFrame, 
                       schema_name: str = 'expenses') -> Dict:
        """בודק התאמה לסכמה"""
        schema = EXCEL_SCHEMA.get(schema_name, {})
        required = set(schema.get('required_columns', []))
        existing = set(df.columns)
        
        missing = required - existing
        
        return {
            'valid': len(missing) == 0,
            'missing_columns': list(missing),
            'extra_columns': list(existing - required)
        }
    
    # ==========================================
    # ניתוח שונות (Variance Analysis)
    # ==========================================
    
    def analyze_variance(self, df: pd.DataFrame = None) -> pd.DataFrame:
        """ניתוח פערים בין תכנון לביצוע"""
        df = df if df is not None else self.historical_data
        result = df.copy()
        
        # חישובי שונות
        result['variance'] = result['סכום_בפועל'] - result['סכום_מתוכנן']
        result['variance_pct'] = np.where(
            result['סכום_מתוכנן'] != 0,
            (result['variance'] / result['סכום_מתוכנן']) * 100,
            0
        )
        
        # Z-Score
        variance_values = result['variance'].fillna(0)
        if len(variance_values) > 1 and variance_values.std() != 0:
            result['variance_zscore'] = np.abs(stats.zscore(variance_values))
        else:
            result['variance_zscore'] = 0
        
        # IQR
        Q1 = result['variance'].quantile(0.25)
        Q3 = result['variance'].quantile(0.75)
        IQR = Q3 - Q1
        
        result['is_outlier_iqr'] = (
            (result['variance'] < Q1 - 1.5 * IQR) |
            (result['variance'] > Q3 + 1.5 * IQR)
        )
        
        # סיווג חומרה
        thresholds = self.config['alert_thresholds']
        result['severity'] = result['variance_pct'].abs().apply(
            lambda x: AlertSeverity.CRITICAL if x > thresholds['variance_critical']
            else AlertSeverity.HIGH if x > thresholds['variance_warning']
            else AlertSeverity.MEDIUM if x > 5
            else AlertSeverity.LOW
        )
        
        # מדדי ביצוע
        result['CPI'] = np.where(
            result['סכום_בפועל'] != 0,
            result['סכום_מתוכנן'] / result['סכום_בפועל'],
            1
        )
        
        result['utilization_pct'] = np.where(
            result['סכום_מתוכנן'] != 0,
            (result['סכום_בפועל'] / result['סכום_מתוכנן']) * 100,
            0
        )
        
        return result
    
    # ==========================================
    # זיהוי חריגות (Isolation Forest)
    # ==========================================
    
    def detect_anomalies_multivariate(self, 
                                       df: pd.DataFrame = None,
                                       feature_columns: List[str] = None
                                       ) -> pd.DataFrame:
        """זיהוי חריגות באמצעות Isolation Forest"""
        df = df if df is not None else self.historical_data
        
        if feature_columns is None:
            feature_columns = self._auto_select_features(df)
        
        if not feature_columns:
            print("לא נמצאו פיצ'רים מתאימים לזיהוי חריגות")
            df['anomaly_if'] = False
            df['anomaly_score'] = 0
            return df
        
        features = df[feature_columns].fillna(0)
        features_scaled = self.scaler.fit_transform(features)
        
        config = self.config['isolation_forest']
        self.isolation_forest = IsolationForest(
            contamination=config['contamination'],
            n_estimators=config['n_estimators'],
            random_state=config['random_state']
        )
        
        predictions = self.isolation_forest.fit_predict(features_scaled)
        scores = self.isolation_forest.decision_function(features_scaled)
        
        result = df.copy()
        result['anomaly_if'] = predictions == -1
        result['anomaly_score'] = scores
        result['anomaly_rank'] = stats.rankdata(scores)
        
        self.anomalies = result[result['anomaly_if']]
        
        return result
    
    def _auto_select_features(self, df: pd.DataFrame) -> List[str]:
        """בחירה אוטומטית של פיצ'רים"""
        potential_features = []
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        exclude_cols = ['anomaly_if', 'anomaly_score', 'anomaly_rank']
        
        for col in numeric_cols:
            if col not in exclude_cols:
                potential_features.append(col)
        
        return potential_features[:10]
    
    # ==========================================
    # תחזית (Prophet)
    # ==========================================
    
    def forecast(self, 
                 df: pd.DataFrame = None,
                 date_col: str = 'תאריך',
                 value_col: str = 'סכום_בפועל',
                 periods: int = 12) -> pd.DataFrame:
        """תחזית תקציבית באמצעות Prophet"""
        try:
            from prophet import Prophet
        except ImportError:
            print("Prophet לא מותקן. התקן עם: pip install prophet")
            return pd.DataFrame()
        
        df = df if df is not None else self.historical_data
        
        prophet_df = self._prepare_prophet_data(df, date_col, value_col)
        
        if len(prophet_df) < 2:
            print("לא מספיק נתונים לתחזית")
            return pd.DataFrame()
        
        config = self.config['prophet']
        self.prophet_model = Prophet(
            yearly_seasonality=config['yearly_seasonality'],
            weekly_seasonality=config['weekly_seasonality'],
            changepoint_prior_scale=config['changepoint_prior_scale'],
            interval_width=config['interval_width']
        )
        
        self.prophet_model.fit(prophet_df)
        
        future = self.prophet_model.make_future_dataframe(
            periods=periods, 
            freq='M'
        )
        forecast = self.prophet_model.predict(future)
        
        result = forecast[[
            'ds', 'yhat', 'yhat_lower', 'yhat_upper', 'trend'
        ]].copy()
        
        if 'yearly' in forecast.columns:
            result['yearly'] = forecast['yearly']
        else:
            result['yearly'] = 0
        
        result.columns = [
            'תאריך', 'תחזית', 'גבול_תחתון', 'גבול_עליון',
            'מגמה', 'עונתיות'
        ]
        
        result = self._detect_forecast_anomalies(result, prophet_df)
        self.forecast_data = result
        
        return result
    
    def _prepare_prophet_data(self, df: pd.DataFrame, 
                               date_col: str, 
                               value_col: str) -> pd.DataFrame:
        """מכין נתונים לפורמט Prophet"""
        prophet_df = df[[date_col, value_col]].copy()
        prophet_df.columns = ['ds', 'y']
        prophet_df['ds'] = pd.to_datetime(prophet_df['ds'])
        
        prophet_df = prophet_df.groupby(
            pd.Grouper(key='ds', freq='M')
        ).agg({'y': 'sum'}).reset_index()
        
        return prophet_df
    
    def _detect_forecast_anomalies(self, 
                                    forecast: pd.DataFrame,
                                    historical: pd.DataFrame) -> pd.DataFrame:
        """זיהוי חריגות על בסיס התחזית"""
        result = forecast.copy()
        historical = historical.rename(columns={'ds': 'תאריך', 'y': 'בפועל'})
        result = result.merge(historical, on='תאריך', how='left')
        
        result['anomaly_prophet'] = (
            (result['בפועל'] < result['גבול_תחתון']) |
            (result['בפועל'] > result['גבול_עליון'])
        )
        
        result['deviation_from_forecast'] = result['בפועל'] - result['תחזית']
        
        return result
    
    # ==========================================
    # שילוב וקבלת החלטות
    # ==========================================
    
    def run_full_analysis(self, df: pd.DataFrame = None) -> Dict:
        """מריץ ניתוח מלא - כל המודלים יחד"""
        df = df if df is not None else self.historical_data
        
        if df is None:
            raise ValueError("לא נטענו נתונים. השתמש ב-load_data קודם")
        
        print("מריץ ניתוח שונות...")
        variance_results = self.analyze_variance(df)
        
        print("מזהה חריגות...")
        anomaly_results = self.detect_anomalies_multivariate(variance_results)
        
        print("יוצר תחזית...")
        forecast_results = self.forecast(df)
        
        print("משלב החלטות...")
        combined = self._combine_decisions(anomaly_results, forecast_results)
        
        print("יוצר התראות...")
        self._generate_alerts(combined)
        
        summary = self._generate_summary(combined)
        
        print("ניתוח הושלם!")
        
        return {
            'variance_analysis': variance_results,
            'anomaly_detection': anomaly_results,
            'forecast': forecast_results,
            'combined_results': combined,
            'alerts': self.alerts,
            'summary': summary
        }
    
    def _combine_decisions(self, 
                           anomalies: pd.DataFrame,
                           forecast: pd.DataFrame) -> pd.DataFrame:
        """משלב החלטות מכל המודלים"""
        result = anomalies.copy()
        
        result['combined_risk_score'] = (
            result['anomaly_if'].astype(int) * 0.4 +
            result['is_outlier_iqr'].astype(int) * 0.3 +
            (result['variance_zscore'] > 2).astype(int) * 0.3
        )
        
        result['risk_level'] = pd.cut(
            result['combined_risk_score'],
            bins=[-0.01, 0.3, 0.6, 1.01],
            labels=['נמוך', 'בינוני', 'גבוה']
        )
        
        result['recommendation'] = result['risk_level'].map({
            'נמוך': 'המשך מעקב שוטף',
            'בינוני': 'בדיקה מעמיקה נדרשת',
            'גבוה': 'התערבות מיידית'
        })
        
        return result
    
    def _generate_alerts(self, combined: pd.DataFrame) -> None:
        """יוצר התראות"""
        self.alerts = []
        thresholds = self.config['alert_thresholds']
        
        for _, row in combined.iterrows():
            if abs(row.get('variance_pct', 0)) > thresholds['variance_warning']:
                severity = (AlertSeverity.CRITICAL 
                           if abs(row['variance_pct']) > thresholds['variance_critical']
                           else AlertSeverity.HIGH)
                
                self.alerts.append(Alert(
                    type='BUDGET_VARIANCE',
                    severity=severity,
                    message=f"חריגה של {row['variance_pct']:.1f}% מהתקציב",
                    project=row.get('שם_פרויקט', 'לא ידוע'),
                    value=row.get('variance', 0),
                    threshold=thresholds['variance_warning'],
                    recommended_action='בדיקת הוצאות ועדכון תקציב',
                    timestamp=datetime.now()
                ))
            
            if row.get('anomaly_if', False):
                self.alerts.append(Alert(
                    type='MULTIVARIATE_ANOMALY',
                    severity=AlertSeverity.MEDIUM,
                    message='זוהתה חריגה בתבנית הוצאות',
                    project=row.get('שם_פרויקט', 'לא ידוע'),
                    value=row.get('anomaly_score', 0),
                    threshold=0,
                    recommended_action='בדיקת פילוח הוצאות',
                    timestamp=datetime.now()
                ))
    
    def _generate_summary(self, combined: pd.DataFrame) -> Dict:
        """יוצר סיכום ניהולי"""
        return {
            'total_budget': combined['סכום_מתוכנן'].sum(),
            'total_actual': combined['סכום_בפועל'].sum(),
            'total_variance': combined['variance'].sum(),
            'avg_variance_pct': combined['variance_pct'].mean(),
            'projects_over_budget': int((combined['variance'] > 0).sum()),
            'projects_under_budget': int((combined['variance'] < 0).sum()),
            'high_risk_projects': int((combined['risk_level'] == 'גבוה').sum()),
            'total_alerts': len(self.alerts),
            'critical_alerts': sum(1 for a in self.alerts 
                                  if a.severity == AlertSeverity.CRITICAL)
        }
    
    # ==========================================
    # ייצוא ודוחות
    # ==========================================
    
    def export_to_excel(self, results: Dict, output_path: str) -> None:
        """מייצא תוצאות לאקסל"""
        with pd.ExcelWriter(output_path, engine='xlsxwriter') as writer:
            summary_df = pd.DataFrame([results['summary']])
            summary_df.to_excel(writer, sheet_name='סיכום', index=False)
            
            results['variance_analysis'].to_excel(
                writer, sheet_name='ניתוח_שונות', index=False
            )
            
            if results.get('anomaly_detection') is not None:
                anomalies = results['anomaly_detection'][
                    results['anomaly_detection']['anomaly_if']
                ]
                if len(anomalies) > 0:
                    anomalies.to_excel(writer, sheet_name='חריגות', index=False)
            
            if results.get('forecast') is not None and len(results['forecast']) > 0:
                results['forecast'].to_excel(
                    writer, sheet_name='תחזית', index=False
                )
            
            if results['alerts']:
                alerts_df = pd.DataFrame([
                    {
                        'סוג': a.type,
                        'חומרה': a.severity,
                        'הודעה': a.message,
                        'פרויקט': a.project,
                        'ערך': a.value,
                        'המלצה': a.recommended_action
                    }
                    for a in results['alerts']
                ])
                alerts_df.to_excel(writer, sheet_name='התראות', index=False)
        
        print(f"דוח נשמר ב-{output_path}")
    
    def print_summary(self, results: Dict) -> None:
        """מדפיס סיכום"""
        s = results['summary']
        print("\n" + "="*50)
        print("           סיכום ניתוח תקציבי")
        print("="*50)
        print(f"תקציב כולל:        ₪{s['total_budget']:>15,.0f}")
        print(f"ביצוע בפועל:       ₪{s['total_actual']:>15,.0f}")
        print(f"פער:               ₪{s['total_variance']:>15,.0f}")
        print(f"פער ממוצע:          {s['avg_variance_pct']:>14.1f}%")
        print("-"*50)
        print(f"פרויקטים בחריגה:   {s['projects_over_budget']:>16}")
        print(f"פרויקטים בחיסכון:  {s['projects_under_budget']:>16}")
        print(f"פרויקטים בסיכון:   {s['high_risk_projects']:>16}")
        print("-"*50)
        print(f"סה\"כ התראות:       {s['total_alerts']:>16}")
        print(f"התראות קריטיות:   {s['critical_alerts']:>16}")
        print("="*50 + "\n")


# ==========================================
# נקודת כניסה
# ==========================================

def main():
    """דוגמת שימוש"""
    print("מערכת ניהול תקציב מדעי")
    print("="*40)
    
    # בדיקה האם קיים קובץ לדוגמה
    sample_file = Path('data/תקציב_דוגמה.xlsx')
    
    if sample_file.exists():
        system = UnifiedBudgetIntelligence()
        system.load_data(str(sample_file))
        results = system.run_full_analysis()
        system.print_summary(results)
        system.export_to_excel(results, 'דוח_ניתוח_תקציב.xlsx')
    else:
        print("\nלהרצה:")
        print("1. צור קובץ אקסל עם העמודות:")
        print("   - תאריך, קוד_פרויקט, שם_פרויקט")
        print("   - קטגוריה, סכום_מתוכנן, סכום_בפועל")
        print("\n2. הרץ:")
        print("   system = UnifiedBudgetIntelligence()")
        print("   system.load_data('הקובץ_שלך.xlsx')")
        print("   results = system.run_full_analysis()")
        print("   system.export_to_excel(results, 'דוח.xlsx')")


if __name__ == "__main__":
    main()

