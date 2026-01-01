# -*- coding: utf-8 -*-
"""
מודול ניהול מטבעות והמרות
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional


class CurrencyHandler:
    """ניהול המרות מטבע"""
    
    def __init__(self, base_currency: str = 'ILS'):
        self.base_currency = base_currency
        self.rates: Dict[str, Dict[str, float]] = {}
        self.default_rates: Dict[str, float] = {
            'USD': 3.7,
            'EUR': 4.0,
            'GBP': 4.6,
            'ILS': 1.0
        }
    
    def load_rates_from_excel(self, rates_file: str) -> None:
        """טוען שערי המרה מאקסל"""
        rates_df = pd.read_excel(rates_file)
        
        for _, row in rates_df.iterrows():
            date_key = pd.to_datetime(row['תאריך']).strftime('%Y-%m-%d')
            currency = row.get('מטבע', row.get('currency', ''))
            rate = float(row.get('שער', row.get('rate', 1)))
            
            if date_key not in self.rates:
                self.rates[date_key] = {}
            
            self.rates[date_key][currency] = rate
    
    def set_rate(self, currency: str, rate: float,
                 date: str = None) -> None:
        """קובע שער המרה"""
        date_key = date or datetime.now().strftime('%Y-%m-%d')
        
        if date_key not in self.rates:
            self.rates[date_key] = {}
        
        self.rates[date_key][currency] = rate
    
    def get_rate(self, currency: str, date: str = None) -> float:
        """מחזיר שער המרה"""
        if currency == self.base_currency:
            return 1.0
        
        if date:
            date_key = pd.to_datetime(date).strftime('%Y-%m-%d')
            
            # חיפוש שער לתאריך
            if date_key in self.rates:
                if currency in self.rates[date_key]:
                    return self.rates[date_key][currency]
            
            # חיפוש שער קרוב
            rate = self._find_closest_rate(currency, date_key)
            if rate:
                return rate
        
        # שער ברירת מחדל
        return self.default_rates.get(currency, 1.0)
    
    def _find_closest_rate(self, currency: str, date: str,
                           max_days: int = 7) -> Optional[float]:
        """מחפש שער קרוב ביותר"""
        target_date = datetime.strptime(date, '%Y-%m-%d')
        
        for i in range(1, max_days + 1):
            # בדיקה אחורה
            check_date = (target_date - timedelta(days=i)).strftime('%Y-%m-%d')
            if check_date in self.rates and currency in self.rates[check_date]:
                return self.rates[check_date][currency]
            
            # בדיקה קדימה
            check_date = (target_date + timedelta(days=i)).strftime('%Y-%m-%d')
            if check_date in self.rates and currency in self.rates[check_date]:
                return self.rates[check_date][currency]
        
        return None
    
    def convert(self, amount: float, from_currency: str,
                to_currency: str = None, date: str = None) -> float:
        """ממיר סכום"""
        to_currency = to_currency or self.base_currency
        
        if from_currency == to_currency:
            return amount
        
        # המרה דרך מטבע הבסיס
        from_rate = self.get_rate(from_currency, date)
        to_rate = self.get_rate(to_currency, date)
        
        # המרה ל-base ואז ליעד
        base_amount = amount * from_rate
        
        if to_currency == self.base_currency:
            return base_amount
        
        return base_amount / to_rate
    
    def convert_dataframe(self, df: pd.DataFrame,
                         amount_col: str = 'סכום',
                         currency_col: str = 'מטבע',
                         date_col: str = 'תאריך') -> pd.DataFrame:
        """ממיר את כל ה-DataFrame למטבע בסיס"""
        result = df.copy()
        
        # שמירת ערכים מקוריים
        result[f'{amount_col}_מקורי'] = result[amount_col]
        result[f'{currency_col}_מקורי'] = result[currency_col]
        
        # המרה
        def convert_row(row):
            if currency_col not in row or pd.isna(row[currency_col]):
                return row[amount_col]
            
            date = None
            if date_col in row and not pd.isna(row[date_col]):
                date = pd.to_datetime(row[date_col]).strftime('%Y-%m-%d')
            
            return self.convert(
                row[amount_col],
                row[currency_col],
                self.base_currency,
                date
            )
        
        result[amount_col] = result.apply(convert_row, axis=1)
        result[currency_col] = self.base_currency
        
        return result
    
    def get_exchange_report(self, start_date: str = None,
                           end_date: str = None) -> pd.DataFrame:
        """דוח שערי חליפין"""
        records = []
        
        for date, currencies in self.rates.items():
            if start_date and date < start_date:
                continue
            if end_date and date > end_date:
                continue
            
            for currency, rate in currencies.items():
                records.append({
                    'תאריך': date,
                    'מטבע': currency,
                    'שער': rate
                })
        
        df = pd.DataFrame(records)
        if not df.empty:
            df = df.sort_values(['תאריך', 'מטבע'])
        
        return df
    
    def calculate_fx_impact(self, df: pd.DataFrame,
                           amount_col: str = 'סכום',
                           currency_col: str = 'מטבע',
                           date_col: str = 'תאריך') -> Dict:
        """מחשב השפעת שערי חליפין"""
        if currency_col not in df.columns:
            return {'error': 'עמודת מטבע לא נמצאה'}
        
        # קבוצות לפי מטבע
        by_currency = df.groupby(currency_col).agg({
            amount_col: ['sum', 'count']
        }).round(2)
        
        # המרה לבסיס
        converted = self.convert_dataframe(df, amount_col, currency_col, date_col)
        total_in_base = converted[amount_col].sum()
        
        return {
            'by_currency': by_currency.to_dict(),
            'total_in_base': total_in_base,
            'base_currency': self.base_currency
        }


class MultiCurrencyReport:
    """דוחות רב-מטבעיים"""
    
    def __init__(self, currency_handler: CurrencyHandler):
        self.handler = currency_handler
    
    def generate_multi_currency_summary(self, df: pd.DataFrame,
                                        amount_col: str = 'סכום',
                                        currency_col: str = 'מטבע') -> pd.DataFrame:
        """סיכום רב-מטבעי"""
        summary = df.groupby(currency_col).agg({
            amount_col: ['sum', 'mean', 'count']
        }).round(2)
        
        summary.columns = ['סה"כ', 'ממוצע', 'מספר']
        
        # הוספת המרה לבסיס
        summary['בשקלים'] = summary['סה"כ'].apply(
            lambda x: self.handler.convert(x, summary.index[0])
        )
        
        return summary
    
    def generate_exposure_report(self, df: pd.DataFrame,
                                 amount_col: str = 'סכום',
                                 currency_col: str = 'מטבע') -> Dict:
        """דוח חשיפה מטבעית"""
        by_currency = df.groupby(currency_col)[amount_col].sum()
        total = by_currency.sum()
        
        exposure = {}
        for currency, amount in by_currency.items():
            exposure[currency] = {
                'amount': amount,
                'percentage': round(amount / total * 100, 1) if total > 0 else 0,
                'in_base': self.handler.convert(amount, currency)
            }
        
        return {
            'exposure': exposure,
            'total_original': total,
            'total_in_base': sum(e['in_base'] for e in exposure.values()),
            'dominant_currency': max(exposure, key=lambda k: exposure[k]['percentage']),
            'risk_level': self._assess_fx_risk(exposure)
        }
    
    def _assess_fx_risk(self, exposure: Dict) -> str:
        """הערכת סיכון מטבעי"""
        base_pct = exposure.get(self.handler.base_currency, {}).get('percentage', 0)
        
        if base_pct >= 80:
            return 'נמוך'
        elif base_pct >= 50:
            return 'בינוני'
        else:
            return 'גבוה'

