# -*- coding: utf-8 -*-
"""
מודול ניהול מענקים מחקריים
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class Grant:
    """מבנה מענק"""
    grant_id: str
    name: str
    funder: str
    total_amount: float
    start_date: datetime
    end_date: datetime
    eligible_costs: List[str]
    reporting_frequency: str
    notes: str = ""


class GrantManager:
    """ניהול מענקים ומימון מחקרי"""
    
    def __init__(self):
        self.grants: Dict[str, Grant] = {}
        self.expenses_by_grant: Dict[str, pd.DataFrame] = {}
    
    def load_grants(self, grants_df: pd.DataFrame) -> None:
        """טוען מידע על מענקים מאקסל"""
        for _, row in grants_df.iterrows():
            grant_id = str(row.get('מזהה_מענק', row.get('grant_id', '')))
            
            eligible_costs = row.get('עלויות_מותרות', '')
            if isinstance(eligible_costs, str):
                eligible_costs = [c.strip() for c in eligible_costs.split(',')]
            else:
                eligible_costs = []
            
            self.grants[grant_id] = Grant(
                grant_id=grant_id,
                name=row.get('שם_מענק', ''),
                funder=row.get('גוף_מממן', ''),
                total_amount=float(row.get('סכום_כולל', 0)),
                start_date=pd.to_datetime(row.get('תאריך_התחלה')),
                end_date=pd.to_datetime(row.get('תאריך_סיום')),
                eligible_costs=eligible_costs,
                reporting_frequency=row.get('תדירות_דיווח', 'רבעוני'),
                notes=row.get('הערות', '')
            )
    
    def add_grant(self, grant: Grant) -> None:
        """מוסיף מענק"""
        self.grants[grant.grant_id] = grant
    
    def get_grant(self, grant_id: str) -> Optional[Grant]:
        """מחזיר מענק לפי מזהה"""
        return self.grants.get(grant_id)
    
    def check_eligibility(self, expense: Dict,
                         grant_id: str) -> Dict:
        """בודק אם הוצאה מותרת במענק"""
        grant = self.grants.get(grant_id)
        
        if not grant:
            return {
                'eligible': False,
                'reason': 'מענק לא נמצא',
                'grant_id': grant_id
            }
        
        # בדיקת קטגוריה
        category = expense.get('קטגוריה', expense.get('category', ''))
        if grant.eligible_costs and category not in grant.eligible_costs:
            return {
                'eligible': False,
                'reason': f"קטגוריה '{category}' לא מותרת במענק זה",
                'allowed_categories': grant.eligible_costs
            }
        
        # בדיקת תאריך
        expense_date = pd.to_datetime(expense.get('תאריך', expense.get('date')))
        
        if expense_date < grant.start_date:
            return {
                'eligible': False,
                'reason': 'תאריך ההוצאה לפני תחילת המענק',
                'grant_start': grant.start_date
            }
        
        if expense_date > grant.end_date:
            return {
                'eligible': False,
                'reason': 'תאריך ההוצאה אחרי סיום המענק',
                'grant_end': grant.end_date
            }
        
        return {
            'eligible': True,
            'grant_id': grant_id,
            'grant_name': grant.name
        }
    
    def calculate_utilization(self, grant_id: str,
                              expenses_df: pd.DataFrame) -> Dict:
        """מחשב ניצול מענק"""
        grant = self.grants.get(grant_id)
        
        if not grant:
            return {'error': 'מענק לא נמצא'}
        
        # סינון הוצאות למענק זה
        grant_col = 'מענק' if 'מענק' in expenses_df.columns else 'grant_id'
        
        if grant_col in expenses_df.columns:
            grant_expenses = expenses_df[
                expenses_df[grant_col] == grant_id
            ]['סכום_בפועל'].sum()
        else:
            grant_expenses = 0
        
        remaining = grant.total_amount - grant_expenses
        utilization_pct = (grant_expenses / grant.total_amount * 100) if grant.total_amount > 0 else 0
        days_remaining = (grant.end_date - datetime.now()).days
        
        # חישוב קצב שריפה
        days_elapsed = (datetime.now() - grant.start_date).days
        burn_rate = grant_expenses / max(days_elapsed, 1)
        
        # תחזית ניצול עד סוף המענק
        projected_utilization = burn_rate * (grant.end_date - grant.start_date).days
        
        return {
            'grant_id': grant_id,
            'grant_name': grant.name,
            'total_amount': grant.total_amount,
            'spent': grant_expenses,
            'remaining': remaining,
            'utilization_pct': round(utilization_pct, 1),
            'days_remaining': days_remaining,
            'burn_rate_daily': round(burn_rate, 2),
            'projected_final_utilization': round(projected_utilization, 0),
            'status': self._get_utilization_status(utilization_pct, days_remaining)
        }
    
    def _get_utilization_status(self, utilization_pct: float,
                                days_remaining: int) -> str:
        """מחזיר סטטוס ניצול"""
        if days_remaining < 0:
            return 'פג תוקף'
        
        if utilization_pct >= 100:
            return 'ניצול מלא'
        
        if utilization_pct >= 90:
            return 'כמעט מנוצל'
        
        if days_remaining < 30 and utilization_pct < 80:
            return 'נדרש ניצול מהיר'
        
        if utilization_pct < 50 and days_remaining < 90:
            return 'ניצול נמוך - נדרשת בדיקה'
        
        return 'תקין'
    
    def get_expiring_grants(self, days_ahead: int = 30) -> List[Dict]:
        """מחזיר מענקים שעומדים לפוג"""
        expiring = []
        now = datetime.now()
        
        for grant_id, grant in self.grants.items():
            days_to_expiry = (grant.end_date - now).days
            
            if 0 <= days_to_expiry <= days_ahead:
                expiring.append({
                    'grant_id': grant_id,
                    'name': grant.name,
                    'end_date': grant.end_date,
                    'days_remaining': days_to_expiry,
                    'funder': grant.funder
                })
        
        return sorted(expiring, key=lambda x: x['days_remaining'])
    
    def get_reporting_schedule(self) -> pd.DataFrame:
        """מחזיר לוח דיווחים"""
        schedule = []
        now = datetime.now()
        
        for grant_id, grant in self.grants.items():
            if grant.end_date < now:
                continue
            
            # חישוב תאריכי דיווח
            freq_days = {
                'חודשי': 30,
                'רבעוני': 90,
                'חצי-שנתי': 180,
                'שנתי': 365
            }.get(grant.reporting_frequency, 90)
            
            next_report = grant.start_date
            while next_report <= grant.end_date:
                if next_report > now:
                    schedule.append({
                        'grant_id': grant_id,
                        'grant_name': grant.name,
                        'report_date': next_report,
                        'report_type': grant.reporting_frequency,
                        'funder': grant.funder
                    })
                next_report += timedelta(days=freq_days)
        
        df = pd.DataFrame(schedule)
        if not df.empty:
            df = df.sort_values('report_date')
        
        return df
    
    def generate_grant_report(self, grant_id: str,
                              expenses_df: pd.DataFrame) -> Dict:
        """יוצר דוח מענק מפורט"""
        grant = self.grants.get(grant_id)
        
        if not grant:
            return {'error': 'מענק לא נמצא'}
        
        utilization = self.calculate_utilization(grant_id, expenses_df)
        
        # סיכום לפי קטגוריה
        grant_col = 'מענק' if 'מענק' in expenses_df.columns else 'grant_id'
        
        if grant_col in expenses_df.columns:
            grant_expenses = expenses_df[expenses_df[grant_col] == grant_id]
            
            by_category = grant_expenses.groupby('קטגוריה').agg({
                'סכום_בפועל': 'sum'
            }).to_dict()['סכום_בפועל'] if 'קטגוריה' in grant_expenses.columns else {}
            
            by_month = grant_expenses.groupby(
                pd.Grouper(key='תאריך', freq='M')
            ).agg({
                'סכום_בפועל': 'sum'
            }).to_dict()['סכום_בפועל'] if 'תאריך' in grant_expenses.columns else {}
        else:
            by_category = {}
            by_month = {}
        
        return {
            'grant_info': {
                'id': grant.grant_id,
                'name': grant.name,
                'funder': grant.funder,
                'total': grant.total_amount,
                'start': grant.start_date.strftime('%Y-%m-%d'),
                'end': grant.end_date.strftime('%Y-%m-%d'),
                'eligible_costs': grant.eligible_costs
            },
            'utilization': utilization,
            'by_category': by_category,
            'by_month': {k.strftime('%Y-%m'): v for k, v in by_month.items()},
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M')
        }
    
    def get_all_grants_summary(self, expenses_df: pd.DataFrame) -> pd.DataFrame:
        """סיכום כל המענקים"""
        summaries = []
        
        for grant_id in self.grants.keys():
            util = self.calculate_utilization(grant_id, expenses_df)
            if 'error' not in util:
                summaries.append(util)
        
        return pd.DataFrame(summaries)

