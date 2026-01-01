# -*- coding: utf-8 -*-
"""
מודול טעינת נתונים מאקסל
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import warnings


class ExcelDataLoader:
    """מחלקה לטעינה ואיחוד נתונים מקבצי אקסל"""
    
    def __init__(self, data_folder: str = None):
        self.data_folder = Path(data_folder) if data_folder else None
        self.loaded_data = {}
        self.load_log = []
        
    def load_single_file(self, file_path: str, 
                         sheet_name: str = 0) -> pd.DataFrame:
        """טוען קובץ אקסל בודד"""
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"הקובץ לא נמצא: {file_path}")
        
        df = pd.read_excel(
            path,
            sheet_name=sheet_name,
            engine='openpyxl'
        )
        
        df = self._clean_dataframe(df)
        df['_source_file'] = path.name
        df['_load_timestamp'] = datetime.now()
        
        self.load_log.append({
            'file': path.name,
            'rows': len(df),
            'columns': len(df.columns),
            'timestamp': datetime.now()
        })
        
        return df
    
    def load_all_from_folder(self, folder_path: str = None) -> pd.DataFrame:
        """טוען את כל קבצי האקסל מתיקייה"""
        folder = Path(folder_path) if folder_path else self.data_folder
        
        if not folder or not folder.exists():
            raise ValueError(f"תיקייה לא נמצאה: {folder}")
        
        all_data = []
        
        for excel_file in folder.glob("*.xlsx"):
            if excel_file.name.startswith("~$"):
                continue
            
            try:
                df = self.load_single_file(str(excel_file))
                all_data.append(df)
            except Exception as e:
                warnings.warn(f"שגיאה בטעינת {excel_file.name}: {e}")
        
        if not all_data:
            return pd.DataFrame()
        
        return pd.concat(all_data, ignore_index=True)
    
    def _clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """ניקוי בסיסי של DataFrame"""
        # ניקוי שמות עמודות
        df.columns = df.columns.str.strip()
        
        # הסרת שורות ריקות
        df = df.dropna(how='all')
        
        # הסרת עמודות ללא שם
        df = df.loc[:, ~df.columns.str.contains('^Unnamed')]
        
        return df
    
    def validate_schema(self, df: pd.DataFrame, 
                       required_columns: List[str]) -> Dict:
        """בודק שכל העמודות הנדרשות קיימות"""
        existing = set(df.columns)
        required = set(required_columns)
        
        missing = required - existing
        extra = existing - required
        
        return {
            'valid': len(missing) == 0,
            'missing_columns': list(missing),
            'extra_columns': list(extra),
            'message': 'הסכמה תקינה' if len(missing) == 0 
                      else f'חסרות עמודות: {missing}'
        }
    
    def convert_dates(self, df: pd.DataFrame, 
                     date_columns: List[str],
                     date_format: str = None) -> pd.DataFrame:
        """ממיר עמודות לתאריכים"""
        result = df.copy()
        
        for col in date_columns:
            if col in result.columns:
                if date_format:
                    result[col] = pd.to_datetime(
                        result[col], 
                        format=date_format, 
                        errors='coerce'
                    )
                else:
                    result[col] = pd.to_datetime(
                        result[col], 
                        errors='coerce'
                    )
        
        return result
    
    def fill_missing_values(self, df: pd.DataFrame,
                           numeric_fill: float = 0,
                           text_fill: str = '') -> pd.DataFrame:
        """מטפל בערכים חסרים"""
        result = df.copy()
        
        numeric_cols = result.select_dtypes(include=[np.number]).columns
        text_cols = result.select_dtypes(include=['object']).columns
        
        result[numeric_cols] = result[numeric_cols].fillna(numeric_fill)
        result[text_cols] = result[text_cols].fillna(text_fill)
        
        return result
    
    def get_load_summary(self) -> pd.DataFrame:
        """מחזיר סיכום טעינות"""
        return pd.DataFrame(self.load_log)
    
    def detect_duplicates(self, df: pd.DataFrame,
                         key_columns: List[str]) -> pd.DataFrame:
        """מזהה שורות כפולות"""
        if not all(col in df.columns for col in key_columns):
            return pd.DataFrame()
        
        duplicates = df[df.duplicated(subset=key_columns, keep=False)]
        return duplicates.sort_values(key_columns)


class DataValidator:
    """מחלקה לוולידציה של נתונים"""
    
    def __init__(self):
        self.validation_results = []
    
    def validate_numeric_range(self, df: pd.DataFrame, 
                               column: str,
                               min_val: float = None,
                               max_val: float = None) -> Dict:
        """בודק שערכים בטווח"""
        if column not in df.columns:
            return {'valid': False, 'error': f'עמודה {column} לא נמצאה'}
        
        values = df[column]
        issues = []
        
        if min_val is not None:
            below = (values < min_val).sum()
            if below > 0:
                issues.append(f'{below} ערכים מתחת ל-{min_val}')
        
        if max_val is not None:
            above = (values > max_val).sum()
            if above > 0:
                issues.append(f'{above} ערכים מעל {max_val}')
        
        result = {
            'valid': len(issues) == 0,
            'column': column,
            'issues': issues
        }
        
        self.validation_results.append(result)
        return result
    
    def validate_not_null(self, df: pd.DataFrame,
                         columns: List[str]) -> Dict:
        """בודק שאין ערכים null"""
        issues = {}
        
        for col in columns:
            if col in df.columns:
                null_count = df[col].isna().sum()
                if null_count > 0:
                    issues[col] = null_count
        
        result = {
            'valid': len(issues) == 0,
            'null_counts': issues
        }
        
        self.validation_results.append(result)
        return result
    
    def validate_date_order(self, df: pd.DataFrame,
                           start_col: str,
                           end_col: str) -> Dict:
        """בודק שתאריך התחלה לפני תאריך סיום"""
        if start_col not in df.columns or end_col not in df.columns:
            return {'valid': False, 'error': 'עמודות תאריך לא נמצאו'}
        
        invalid = df[df[start_col] > df[end_col]]
        
        return {
            'valid': len(invalid) == 0,
            'invalid_rows': len(invalid),
            'invalid_indices': invalid.index.tolist()
        }
    
    def get_validation_report(self) -> pd.DataFrame:
        """מחזיר דוח וולידציה"""
        return pd.DataFrame(self.validation_results)

