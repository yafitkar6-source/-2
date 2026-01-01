# -*- coding: utf-8 -*-
"""
מודול תחזיות
Prophet + ARIMA + XGBoost
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from datetime import datetime


class ProphetForecaster:
    """תחזית באמצעות Prophet"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {
            'yearly_seasonality': True,
            'weekly_seasonality': False,
            'daily_seasonality': False,
            'changepoint_prior_scale': 0.05,
            'seasonality_prior_scale': 10,
            'interval_width': 0.95
        }
        self.model = None
        self.history = None
    
    def prepare_data(self, df: pd.DataFrame,
                     date_col: str,
                     value_col: str,
                     freq: str = 'M') -> pd.DataFrame:
        """מכין נתונים לפורמט Prophet"""
        prophet_df = df[[date_col, value_col]].copy()
        prophet_df.columns = ['ds', 'y']
        prophet_df['ds'] = pd.to_datetime(prophet_df['ds'])
        
        # אגרגציה
        prophet_df = prophet_df.groupby(
            pd.Grouper(key='ds', freq=freq)
        ).agg({'y': 'sum'}).reset_index()
        
        # הסרת שורות עם 0
        prophet_df = prophet_df[prophet_df['y'] > 0]
        
        return prophet_df
    
    def fit(self, df: pd.DataFrame,
            date_col: str,
            value_col: str) -> None:
        """מאמן את המודל"""
        try:
            from prophet import Prophet
        except ImportError:
            raise ImportError("התקן prophet: pip install prophet")
        
        self.history = self.prepare_data(df, date_col, value_col)
        
        self.model = Prophet(
            yearly_seasonality=self.config['yearly_seasonality'],
            weekly_seasonality=self.config['weekly_seasonality'],
            daily_seasonality=self.config['daily_seasonality'],
            changepoint_prior_scale=self.config['changepoint_prior_scale'],
            seasonality_prior_scale=self.config['seasonality_prior_scale'],
            interval_width=self.config['interval_width']
        )
        
        self.model.fit(self.history)
    
    def predict(self, periods: int = 12,
                freq: str = 'M') -> pd.DataFrame:
        """מחזיר תחזית"""
        if self.model is None:
            raise ValueError("יש לאמן את המודל קודם (fit)")
        
        future = self.model.make_future_dataframe(
            periods=periods,
            freq=freq
        )
        forecast = self.model.predict(future)
        
        result = forecast[[
            'ds', 'yhat', 'yhat_lower', 'yhat_upper', 'trend'
        ]].copy()
        
        if 'yearly' in forecast.columns:
            result['yearly'] = forecast['yearly']
        
        result.columns = [
            'תאריך', 'תחזית', 'גבול_תחתון', 'גבול_עליון', 'מגמה'
        ] + (['עונתיות'] if 'yearly' in forecast.columns else [])
        
        # סימון תחזית vs היסטוריה
        result['סוג'] = np.where(
            result['תאריך'] <= self.history['ds'].max(),
            'היסטוריה',
            'תחזית'
        )
        
        return result
    
    def get_components(self) -> pd.DataFrame:
        """מחזיר רכיבי התחזית"""
        if self.model is None:
            return pd.DataFrame()
        
        future = self.model.make_future_dataframe(periods=0)
        forecast = self.model.predict(future)
        
        components = ['ds', 'trend']
        if 'yearly' in forecast.columns:
            components.append('yearly')
        if 'weekly' in forecast.columns:
            components.append('weekly')
        
        return forecast[components]
    
    def calculate_accuracy(self, actual: pd.Series,
                          predicted: pd.Series) -> Dict:
        """מחשב מדדי דיוק"""
        # הסרת null
        mask = ~(actual.isna() | predicted.isna())
        actual = actual[mask]
        predicted = predicted[mask]
        
        if len(actual) == 0:
            return {}
        
        mape = np.mean(np.abs((actual - predicted) / 
                              actual.replace(0, 1))) * 100
        rmse = np.sqrt(np.mean((actual - predicted) ** 2))
        mae = np.mean(np.abs(actual - predicted))
        
        return {
            'MAPE': round(mape, 2),
            'RMSE': round(rmse, 2),
            'MAE': round(mae, 2),
            'R2': round(1 - (np.sum((actual - predicted) ** 2) / 
                           np.sum((actual - actual.mean()) ** 2)), 4)
        }


class ARIMAForecaster:
    """תחזית באמצעות ARIMA/SARIMA"""
    
    def __init__(self):
        self.model = None
        self.fitted = None
        self.order = None
        self.seasonal_order = None
    
    def auto_select_order(self, series: pd.Series,
                          seasonal: bool = True,
                          m: int = 12) -> Tuple:
        """בחירה אוטומטית של פרמטרים"""
        try:
            from pmdarima import auto_arima
        except ImportError:
            return (1, 1, 1), (1, 1, 1, 12)
        
        model = auto_arima(
            series,
            seasonal=seasonal,
            m=m,
            suppress_warnings=True,
            stepwise=True,
            max_p=3,
            max_q=3
        )
        
        return model.order, model.seasonal_order
    
    def fit(self, series: pd.Series,
            order: Tuple = None,
            seasonal_order: Tuple = None) -> None:
        """מאמן את המודל"""
        from statsmodels.tsa.statespace.sarimax import SARIMAX
        
        if order is None:
            order, seasonal_order = self.auto_select_order(series)
        
        self.order = order
        self.seasonal_order = seasonal_order or (0, 0, 0, 0)
        
        self.model = SARIMAX(
            series,
            order=order,
            seasonal_order=self.seasonal_order,
            enforce_stationarity=False,
            enforce_invertibility=False
        )
        
        self.fitted = self.model.fit(disp=False)
    
    def predict(self, periods: int = 12) -> pd.DataFrame:
        """מחזיר תחזית"""
        if self.fitted is None:
            raise ValueError("יש לאמן את המודל קודם")
        
        forecast = self.fitted.get_forecast(steps=periods)
        
        result = pd.DataFrame({
            'תחזית': forecast.predicted_mean,
            'גבול_תחתון': forecast.conf_int().iloc[:, 0],
            'גבול_עליון': forecast.conf_int().iloc[:, 1]
        })
        
        return result
    
    def get_diagnostics(self) -> Dict:
        """מחזיר אבחון מודל"""
        if self.fitted is None:
            return {}
        
        return {
            'AIC': self.fitted.aic,
            'BIC': self.fitted.bic,
            'order': self.order,
            'seasonal_order': self.seasonal_order
        }


class XGBoostForecaster:
    """תחזית עם XGBoost"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {
            'n_estimators': 100,
            'max_depth': 5,
            'learning_rate': 0.1,
            'random_state': 42
        }
        self.model = None
        self.feature_importance = None
        self.feature_columns = []
    
    def create_time_features(self, df: pd.DataFrame,
                             date_col: str) -> pd.DataFrame:
        """יוצר פיצ'רים מתאריך"""
        result = df.copy()
        result[date_col] = pd.to_datetime(result[date_col])
        
        result['year'] = result[date_col].dt.year
        result['month'] = result[date_col].dt.month
        result['quarter'] = result[date_col].dt.quarter
        result['day_of_year'] = result[date_col].dt.dayofyear
        
        # פיצ'רים מעגליים
        result['month_sin'] = np.sin(2 * np.pi * result['month'] / 12)
        result['month_cos'] = np.cos(2 * np.pi * result['month'] / 12)
        result['quarter_sin'] = np.sin(2 * np.pi * result['quarter'] / 4)
        result['quarter_cos'] = np.cos(2 * np.pi * result['quarter'] / 4)
        
        return result
    
    def create_lag_features(self, df: pd.DataFrame,
                           target_col: str,
                           lags: List[int] = None) -> pd.DataFrame:
        """יוצר פיצ'רי lag"""
        lags = lags or [1, 3, 6, 12]
        result = df.copy()
        
        for lag in lags:
            result[f'lag_{lag}'] = result[target_col].shift(lag)
        
        # ממוצעים נעים
        result['rolling_mean_3'] = result[target_col].rolling(3).mean()
        result['rolling_mean_6'] = result[target_col].rolling(6).mean()
        result['rolling_std_3'] = result[target_col].rolling(3).std()
        
        return result
    
    def fit(self, df: pd.DataFrame,
            feature_cols: List[str],
            target_col: str) -> None:
        """מאמן את המודל"""
        try:
            import xgboost as xgb
        except ImportError:
            raise ImportError("התקן xgboost: pip install xgboost")
        
        self.feature_columns = feature_cols
        
        # הסרת שורות עם null
        train_df = df.dropna(subset=feature_cols + [target_col])
        
        X = train_df[feature_cols]
        y = train_df[target_col]
        
        self.model = xgb.XGBRegressor(
            n_estimators=self.config['n_estimators'],
            max_depth=self.config['max_depth'],
            learning_rate=self.config['learning_rate'],
            random_state=self.config['random_state']
        )
        
        self.model.fit(X, y)
        
        # חשיבות פיצ'רים
        self.feature_importance = pd.DataFrame({
            'feature': feature_cols,
            'importance': self.model.feature_importances_
        }).sort_values('importance', ascending=False)
    
    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """מחזיר תחזית"""
        if self.model is None:
            raise ValueError("יש לאמן את המודל קודם")
        
        X = df[self.feature_columns].fillna(0)
        return self.model.predict(X)
    
    def get_feature_importance(self) -> pd.DataFrame:
        """מחזיר חשיבות פיצ'רים"""
        return self.feature_importance


class EnsembleForecaster:
    """שילוב מספר מודלים לתחזית"""
    
    def __init__(self, weights: Dict[str, float] = None):
        self.weights = weights or {
            'prophet': 0.5,
            'arima': 0.3,
            'xgboost': 0.2
        }
        self.forecasters = {}
        self.predictions = {}
    
    def fit_all(self, df: pd.DataFrame,
                date_col: str,
                value_col: str) -> None:
        """מאמן את כל המודלים"""
        # Prophet
        try:
            prophet = ProphetForecaster()
            prophet.fit(df, date_col, value_col)
            self.forecasters['prophet'] = prophet
        except Exception as e:
            print(f"שגיאה ב-Prophet: {e}")
        
        # ARIMA
        try:
            series = df.set_index(date_col)[value_col]
            series = series.resample('M').sum()
            
            arima = ARIMAForecaster()
            arima.fit(series)
            self.forecasters['arima'] = arima
        except Exception as e:
            print(f"שגיאה ב-ARIMA: {e}")
    
    def predict(self, periods: int = 12) -> pd.DataFrame:
        """מחזיר תחזית משולבת"""
        predictions = {}
        
        for name, forecaster in self.forecasters.items():
            try:
                pred = forecaster.predict(periods)
                predictions[name] = pred['תחזית'].values if 'תחזית' in pred.columns else pred.iloc[:, 0].values
            except Exception as e:
                print(f"שגיאה בתחזית {name}: {e}")
        
        if not predictions:
            return pd.DataFrame()
        
        # יצירת DataFrame משולב
        result = pd.DataFrame()
        
        for name, values in predictions.items():
            result[name] = values[:periods]
        
        # ממוצע משוקלל
        total_weight = sum(self.weights.get(name, 0) for name in predictions.keys())
        
        result['ensemble'] = sum(
            result[name] * self.weights.get(name, 0) / total_weight
            for name in predictions.keys()
        )
        
        self.predictions = result
        return result
    
    def compare_models(self, actual: pd.Series) -> pd.DataFrame:
        """משווה בין המודלים"""
        if self.predictions.empty:
            return pd.DataFrame()
        
        comparison = []
        
        for col in self.predictions.columns:
            pred = self.predictions[col][:len(actual)]
            
            mape = np.mean(np.abs((actual - pred) / 
                                  actual.replace(0, 1))) * 100
            rmse = np.sqrt(np.mean((actual - pred) ** 2))
            
            comparison.append({
                'model': col,
                'MAPE': round(mape, 2),
                'RMSE': round(rmse, 2)
            })
        
        return pd.DataFrame(comparison).sort_values('MAPE')

