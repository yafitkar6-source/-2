# -*- coding: utf-8 -*-
"""
מודול זיהוי חריגות
Isolation Forest + Z-Score + IQR + Prophet
"""

import pandas as pd
import numpy as np
from scipy import stats
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import DBSCAN
from typing import Dict, List, Optional


class IsolationForestDetector:
    """זיהוי חריגות באמצעות Isolation Forest"""
    
    def __init__(self, contamination: float = 0.05,
                 n_estimators: int = 100,
                 random_state: int = 42):
        self.contamination = contamination
        self.n_estimators = n_estimators
        self.random_state = random_state
        self.model = None
        self.scaler = StandardScaler()
        self.feature_columns = []
    
    def prepare_features(self, df: pd.DataFrame,
                        feature_columns: List[str] = None) -> np.ndarray:
        """מכין פיצ'רים לזיהוי"""
        if feature_columns:
            self.feature_columns = feature_columns
        else:
            self.feature_columns = df.select_dtypes(
                include=[np.number]
            ).columns.tolist()
        
        features = df[self.feature_columns].fillna(0)
        return self.scaler.fit_transform(features)
    
    def fit_predict(self, df: pd.DataFrame,
                   feature_columns: List[str] = None) -> pd.DataFrame:
        """מאמן ומזהה חריגות"""
        features_scaled = self.prepare_features(df, feature_columns)
        
        self.model = IsolationForest(
            contamination=self.contamination,
            n_estimators=self.n_estimators,
            random_state=self.random_state
        )
        
        predictions = self.model.fit_predict(features_scaled)
        scores = self.model.decision_function(features_scaled)
        
        result = df.copy()
        result['is_anomaly'] = predictions == -1
        result['anomaly_score'] = scores
        result['anomaly_percentile'] = stats.rankdata(scores) / len(scores) * 100
        
        return result
    
    def get_anomalies(self, df: pd.DataFrame) -> pd.DataFrame:
        """מחזיר רק את החריגות"""
        return df[df['is_anomaly']].sort_values('anomaly_score')
    
    def get_feature_importance(self) -> Dict:
        """מחזיר חשיבות פיצ'רים (משוערת)"""
        if self.model is None:
            return {}
        
        return {col: 1.0 / len(self.feature_columns) 
                for col in self.feature_columns}


class StatisticalDetector:
    """זיהוי חריגות סטטיסטי - Z-Score ו-IQR"""
    
    def __init__(self, z_threshold: float = 3.0,
                 iqr_multiplier: float = 1.5):
        self.z_threshold = z_threshold
        self.iqr_multiplier = iqr_multiplier
    
    def detect_zscore(self, df: pd.DataFrame,
                      column: str) -> pd.DataFrame:
        """זיהוי באמצעות Z-Score"""
        result = df.copy()
        
        values = df[column].fillna(0)
        if values.std() == 0:
            result['z_score'] = 0
            result['is_anomaly_zscore'] = False
        else:
            z_scores = np.abs(stats.zscore(values))
            result['z_score'] = z_scores
            result['is_anomaly_zscore'] = z_scores > self.z_threshold
        
        return result
    
    def detect_iqr(self, df: pd.DataFrame,
                   column: str) -> pd.DataFrame:
        """זיהוי באמצעות IQR"""
        result = df.copy()
        
        Q1 = df[column].quantile(0.25)
        Q3 = df[column].quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - (self.iqr_multiplier * IQR)
        upper_bound = Q3 + (self.iqr_multiplier * IQR)
        
        result['iqr_lower'] = lower_bound
        result['iqr_upper'] = upper_bound
        result['is_anomaly_iqr'] = (
            (df[column] < lower_bound) | 
            (df[column] > upper_bound)
        )
        
        return result
    
    def detect_combined(self, df: pd.DataFrame,
                        column: str) -> pd.DataFrame:
        """שילוב Z-Score ו-IQR"""
        result = self.detect_zscore(df, column)
        result = self.detect_iqr(result, column)
        
        result['is_anomaly_combined'] = (
            result['is_anomaly_zscore'] | 
            result['is_anomaly_iqr']
        )
        
        return result
    
    def get_statistics(self, df: pd.DataFrame,
                       column: str) -> Dict:
        """מחזיר סטטיסטיקות"""
        values = df[column]
        
        return {
            'mean': values.mean(),
            'median': values.median(),
            'std': values.std(),
            'min': values.min(),
            'max': values.max(),
            'Q1': values.quantile(0.25),
            'Q3': values.quantile(0.75),
            'IQR': values.quantile(0.75) - values.quantile(0.25),
            'skewness': values.skew(),
            'kurtosis': values.kurtosis()
        }


class DBSCANDetector:
    """זיהוי חריגות באמצעות DBSCAN Clustering"""
    
    def __init__(self, eps: float = 0.5,
                 min_samples: int = 5):
        self.eps = eps
        self.min_samples = min_samples
        self.scaler = StandardScaler()
    
    def fit_predict(self, df: pd.DataFrame,
                   feature_columns: List[str]) -> pd.DataFrame:
        """מזהה clusters וחריגות"""
        result = df.copy()
        
        features = df[feature_columns].fillna(0)
        features_scaled = self.scaler.fit_transform(features)
        
        dbscan = DBSCAN(
            eps=self.eps,
            min_samples=self.min_samples
        )
        clusters = dbscan.fit_predict(features_scaled)
        
        result['cluster'] = clusters
        result['is_anomaly_dbscan'] = clusters == -1
        
        return result
    
    def get_cluster_summary(self, df: pd.DataFrame) -> pd.DataFrame:
        """סיכום לפי clusters"""
        return df.groupby('cluster').agg({
            'cluster': 'count'
        }).rename(columns={'cluster': 'count'})


class TimeSeriesAnomalyDetector:
    """זיהוי חריגות בסדרות זמן עם Prophet"""
    
    def __init__(self, interval_width: float = 0.95):
        self.interval_width = interval_width
        self.model = None
    
    def fit_predict(self, df: pd.DataFrame,
                    date_col: str,
                    value_col: str) -> pd.DataFrame:
        """מזהה חריגות בסדרת זמן"""
        try:
            from prophet import Prophet
        except ImportError:
            raise ImportError("התקן prophet: pip install prophet")
        
        prophet_df = df[[date_col, value_col]].copy()
        prophet_df.columns = ['ds', 'y']
        prophet_df['ds'] = pd.to_datetime(prophet_df['ds'])
        
        self.model = Prophet(
            interval_width=self.interval_width,
            yearly_seasonality=True,
            weekly_seasonality=False
        )
        self.model.fit(prophet_df)
        
        forecast = self.model.predict(prophet_df)
        
        result = df.copy()
        result['expected'] = forecast['yhat'].values
        result['lower_bound'] = forecast['yhat_lower'].values
        result['upper_bound'] = forecast['yhat_upper'].values
        
        result['is_anomaly_prophet'] = (
            (df[value_col] < result['lower_bound']) |
            (df[value_col] > result['upper_bound'])
        )
        
        result['deviation'] = df[value_col] - result['expected']
        result['deviation_pct'] = (result['deviation'] / 
                                   result['expected'].replace(0, 1)) * 100
        
        return result


class EnsembleAnomalyDetector:
    """שילוב מספר מזהי חריגות"""
    
    def __init__(self, weights: Dict[str, float] = None):
        self.weights = weights or {
            'isolation_forest': 0.4,
            'zscore': 0.3,
            'iqr': 0.3
        }
        
        self.if_detector = IsolationForestDetector()
        self.stat_detector = StatisticalDetector()
    
    def detect(self, df: pd.DataFrame,
               numeric_columns: List[str],
               variance_column: str = 'variance') -> pd.DataFrame:
        """הרצת כל המזהים והשילוב"""
        # Isolation Forest
        result = self.if_detector.fit_predict(df, numeric_columns)
        
        # Z-Score
        if variance_column in result.columns:
            result = self.stat_detector.detect_zscore(result, variance_column)
            result = self.stat_detector.detect_iqr(result, variance_column)
        else:
            result['is_anomaly_zscore'] = False
            result['is_anomaly_iqr'] = False
        
        # ציון משולב
        result['ensemble_score'] = (
            result['is_anomaly'].astype(float) * self.weights['isolation_forest'] +
            result['is_anomaly_zscore'].astype(float) * self.weights['zscore'] +
            result['is_anomaly_iqr'].astype(float) * self.weights['iqr']
        )
        
        # סיווג סופי
        result['is_anomaly_ensemble'] = result['ensemble_score'] > 0.5
        
        result['anomaly_confidence'] = result['ensemble_score'].apply(
            lambda x: 'גבוהה' if x >= 0.7
            else 'בינונית' if x >= 0.4
            else 'נמוכה'
        )
        
        return result
    
    def get_summary(self, df: pd.DataFrame) -> Dict:
        """סיכום חריגות"""
        return {
            'total_records': len(df),
            'anomalies_if': df['is_anomaly'].sum() if 'is_anomaly' in df.columns else 0,
            'anomalies_zscore': df['is_anomaly_zscore'].sum() if 'is_anomaly_zscore' in df.columns else 0,
            'anomalies_iqr': df['is_anomaly_iqr'].sum() if 'is_anomaly_iqr' in df.columns else 0,
            'anomalies_ensemble': df['is_anomaly_ensemble'].sum() if 'is_anomaly_ensemble' in df.columns else 0,
            'avg_ensemble_score': df['ensemble_score'].mean() if 'ensemble_score' in df.columns else 0
        }

