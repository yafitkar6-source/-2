# -*- coding: utf-8 -*-
"""
מערכת התראות חכמה
"""

import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from enum import Enum


class AlertSeverity(Enum):
    """רמות חומרה"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class AlertType(Enum):
    """סוגי התראות"""
    BUDGET_OVERRUN = "חריגה תקציבית"
    BUDGET_UNDERRUN = "ניצול נמוך"
    ANOMALY_DETECTED = "חריגה זוהתה"
    GRANT_EXPIRING = "מענק עומד לפוג"
    FORECAST_DEVIATION = "סטייה מתחזית"
    HIGH_BURN_RATE = "קצב שריפה גבוה"
    REPORTING_DUE = "דיווח נדרש"


@dataclass
class Alert:
    """מבנה התראה"""
    id: str
    type: AlertType
    severity: AlertSeverity
    title: str
    message: str
    entity_id: str
    entity_name: str
    value: float
    threshold: float
    recommended_action: str
    created_at: datetime = field(default_factory=datetime.now)
    acknowledged: bool = False
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None


class AlertSystem:
    """מערכת התראות חכמה"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {
            'budget_variance_warning': 10,
            'budget_variance_critical': 20,
            'utilization_low': 50,
            'utilization_high': 90,
            'burn_rate_warning': 1.2,
            'forecast_deviation': 15,
            'grant_expiry_warning_days': 30
        }
        
        self.alerts: List[Alert] = []
        self.alert_history: List[Alert] = []
        self._alert_counter = 0
    
    def _generate_id(self) -> str:
        """יוצר מזהה ייחודי"""
        self._alert_counter += 1
        return f"ALT-{datetime.now().strftime('%Y%m%d')}-{self._alert_counter:04d}"
    
    def check_all(self, data: Dict) -> List[Alert]:
        """מריץ את כל בדיקות ההתראה"""
        self.alerts = []
        
        if 'variance_df' in data:
            self._check_budget_variance(data['variance_df'])
        
        if 'anomaly_df' in data:
            self._check_anomalies(data['anomaly_df'])
        
        if 'grants' in data and 'expenses_df' in data:
            self._check_grants(data['grants'], data['expenses_df'])
        
        if 'forecast_df' in data and 'actual_df' in data:
            self._check_forecast_deviation(data['forecast_df'], data['actual_df'])
        
        # מיון לפי חומרה
        self.alerts.sort(key=lambda x: x.severity.value, reverse=True)
        
        return self.alerts
    
    def _check_budget_variance(self, df: pd.DataFrame) -> None:
        """בדיקת חריגות תקציביות"""
        if 'variance_pct' not in df.columns:
            return
        
        for _, row in df.iterrows():
            variance_pct = abs(row.get('variance_pct', 0))
            
            if variance_pct > self.config['budget_variance_critical']:
                self.alerts.append(Alert(
                    id=self._generate_id(),
                    type=AlertType.BUDGET_OVERRUN,
                    severity=AlertSeverity.CRITICAL,
                    title='חריגה תקציבית קריטית',
                    message=f"חריגה של {variance_pct:.1f}% מהתקציב המאושר",
                    entity_id=str(row.get('קוד_פרויקט', '')),
                    entity_name=row.get('שם_פרויקט', 'לא ידוע'),
                    value=row.get('variance', 0),
                    threshold=self.config['budget_variance_critical'],
                    recommended_action='נדרשת בחינה מיידית והגדלת תקציב או צמצום הוצאות'
                ))
            
            elif variance_pct > self.config['budget_variance_warning']:
                self.alerts.append(Alert(
                    id=self._generate_id(),
                    type=AlertType.BUDGET_OVERRUN,
                    severity=AlertSeverity.HIGH,
                    title='חריגה תקציבית',
                    message=f"חריגה של {variance_pct:.1f}% מהתקציב",
                    entity_id=str(row.get('קוד_פרויקט', '')),
                    entity_name=row.get('שם_פרויקט', 'לא ידוע'),
                    value=row.get('variance', 0),
                    threshold=self.config['budget_variance_warning'],
                    recommended_action='בדיקת הוצאות ושקילת עדכון תקציב'
                ))
            
            # ניצול נמוך
            utilization = row.get('utilization_pct', 0)
            if 0 < utilization < self.config['utilization_low']:
                self.alerts.append(Alert(
                    id=self._generate_id(),
                    type=AlertType.BUDGET_UNDERRUN,
                    severity=AlertSeverity.MEDIUM,
                    title='ניצול תקציב נמוך',
                    message=f"ניצול של {utilization:.1f}% בלבד",
                    entity_id=str(row.get('קוד_פרויקט', '')),
                    entity_name=row.get('שם_פרויקט', 'לא ידוע'),
                    value=utilization,
                    threshold=self.config['utilization_low'],
                    recommended_action='בדיקת לוח זמנים והאצת ביצוע'
                ))
    
    def _check_anomalies(self, df: pd.DataFrame) -> None:
        """בדיקת חריגות שזוהו"""
        anomaly_col = 'is_anomaly' if 'is_anomaly' in df.columns else 'anomaly_if'
        
        if anomaly_col not in df.columns:
            return
        
        anomalies = df[df[anomaly_col] == True]
        
        for _, row in anomalies.iterrows():
            score = row.get('anomaly_score', row.get('ensemble_score', 0))
            
            severity = (AlertSeverity.HIGH if score < -0.3 
                       else AlertSeverity.MEDIUM)
            
            self.alerts.append(Alert(
                id=self._generate_id(),
                type=AlertType.ANOMALY_DETECTED,
                severity=severity,
                title='חריגה סטטיסטית זוהתה',
                message='זוהתה תבנית הוצאות חריגה',
                entity_id=str(row.get('קוד_פרויקט', '')),
                entity_name=row.get('שם_פרויקט', 'לא ידוע'),
                value=score,
                threshold=0,
                recommended_action='בדיקת פירוט הוצאות וזיהוי הסיבה'
            ))
    
    def _check_grants(self, grants: Dict, expenses_df: pd.DataFrame) -> None:
        """בדיקת מענקים"""
        now = datetime.now()
        
        for grant_id, grant in grants.items():
            # בדיקת פקיעה
            if hasattr(grant, 'end_date'):
                days_to_expiry = (grant.end_date - now).days
            else:
                days_to_expiry = (grant.get('end_date', now) - now).days
            
            if 0 <= days_to_expiry <= self.config['grant_expiry_warning_days']:
                severity = (AlertSeverity.CRITICAL if days_to_expiry <= 7 
                           else AlertSeverity.HIGH if days_to_expiry <= 14
                           else AlertSeverity.MEDIUM)
                
                grant_name = grant.name if hasattr(grant, 'name') else grant.get('name', grant_id)
                
                self.alerts.append(Alert(
                    id=self._generate_id(),
                    type=AlertType.GRANT_EXPIRING,
                    severity=severity,
                    title='מענק עומד לפוג',
                    message=f"מענק יפוג בעוד {days_to_expiry} ימים",
                    entity_id=grant_id,
                    entity_name=grant_name,
                    value=days_to_expiry,
                    threshold=self.config['grant_expiry_warning_days'],
                    recommended_action='ניצול יתרת מענק והגשת דיווח סופי'
                ))
    
    def _check_forecast_deviation(self, forecast_df: pd.DataFrame,
                                  actual_df: pd.DataFrame) -> None:
        """בדיקת סטייה מתחזית"""
        if 'תחזית' not in forecast_df.columns:
            return
        
        # השוואת תחזית לבפועל
        # (יישום בסיסי - ניתן להרחיב)
        pass
    
    def add_alert(self, alert: Alert) -> None:
        """מוסיף התראה ידנית"""
        self.alerts.append(alert)
    
    def acknowledge_alert(self, alert_id: str, user: str = None) -> bool:
        """מסמן התראה כנקראה"""
        for alert in self.alerts:
            if alert.id == alert_id:
                alert.acknowledged = True
                alert.acknowledged_at = datetime.now()
                alert.acknowledged_by = user
                self.alert_history.append(alert)
                return True
        return False
    
    def get_alerts_by_severity(self, severity: AlertSeverity) -> List[Alert]:
        """מחזיר התראות לפי חומרה"""
        return [a for a in self.alerts if a.severity == severity]
    
    def get_alerts_by_type(self, alert_type: AlertType) -> List[Alert]:
        """מחזיר התראות לפי סוג"""
        return [a for a in self.alerts if a.type == alert_type]
    
    def get_unacknowledged_alerts(self) -> List[Alert]:
        """מחזיר התראות שלא נקראו"""
        return [a for a in self.alerts if not a.acknowledged]
    
    def get_summary(self) -> Dict:
        """סיכום התראות"""
        return {
            'total': len(self.alerts),
            'critical': len(self.get_alerts_by_severity(AlertSeverity.CRITICAL)),
            'high': len(self.get_alerts_by_severity(AlertSeverity.HIGH)),
            'medium': len(self.get_alerts_by_severity(AlertSeverity.MEDIUM)),
            'low': len(self.get_alerts_by_severity(AlertSeverity.LOW)),
            'unacknowledged': len(self.get_unacknowledged_alerts()),
            'by_type': {
                t.value: len(self.get_alerts_by_type(t))
                for t in AlertType
            }
        }
    
    def export_to_dataframe(self) -> pd.DataFrame:
        """מייצא התראות ל-DataFrame"""
        if not self.alerts:
            return pd.DataFrame()
        
        return pd.DataFrame([
            {
                'מזהה': a.id,
                'סוג': a.type.value,
                'חומרה': a.severity.name,
                'כותרת': a.title,
                'הודעה': a.message,
                'ישות': a.entity_name,
                'ערך': a.value,
                'המלצה': a.recommended_action,
                'תאריך': a.created_at,
                'נקרא': 'כן' if a.acknowledged else 'לא'
            }
            for a in self.alerts
        ])
    
    def clear_old_alerts(self, days: int = 30) -> int:
        """מנקה התראות ישנות"""
        cutoff = datetime.now().replace(hour=0, minute=0, second=0)
        cutoff = cutoff.replace(day=cutoff.day - days)
        
        old_alerts = [a for a in self.alerts if a.created_at < cutoff]
        self.alert_history.extend(old_alerts)
        
        self.alerts = [a for a in self.alerts if a.created_at >= cutoff]
        
        return len(old_alerts)

