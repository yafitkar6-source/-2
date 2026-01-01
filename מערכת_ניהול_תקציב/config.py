# -*- coding: utf-8 -*-
"""
הגדרות מערכת ניהול תקציב
"""

# הגדרות Prophet
PROPHET_CONFIG = {
    'yearly_seasonality': True,
    'weekly_seasonality': False,
    'daily_seasonality': False,
    'changepoint_prior_scale': 0.05,
    'seasonality_prior_scale': 10,
    'interval_width': 0.95
}

# הגדרות Isolation Forest
ISOLATION_FOREST_CONFIG = {
    'contamination': 0.05,  # אחוז חריגות צפוי
    'n_estimators': 100,
    'random_state': 42
}

# הגדרות Z-Score
ZSCORE_CONFIG = {
    'threshold': 3.0
}

# הגדרות IQR
IQR_CONFIG = {
    'multiplier': 1.5
}

# ספי התראות
ALERT_THRESHOLDS = {
    'variance_warning': 10,      # 10% - התראה
    'variance_critical': 20,     # 20% - קריטי
    'burn_rate_warning': 1.2,    # 120% מקצב צפוי
    'utilization_high': 90,      # 90% ניצול
    'utilization_low': 50,       # 50% ניצול נמוך
    'grant_expiry_warning_days': 30
}

# סכמת קבצי אקסל
EXCEL_SCHEMA = {
    'expenses': {
        'required_columns': [
            'תאריך',
            'קוד_פרויקט',
            'שם_פרויקט',
            'קטגוריה',
            'סכום_מתוכנן',
            'סכום_בפועל'
        ],
        'optional_columns': [
            'תת_קטגוריה',
            'מטבע',
            'שער_המרה',
            'הערות',
            'מענק'
        ],
        'date_format': '%d/%m/%Y'
    },
    'grants': {
        'required_columns': [
            'מזהה_מענק',
            'שם_מענק',
            'גוף_מממן',
            'סכום_כולל',
            'תאריך_התחלה',
            'תאריך_סיום'
        ],
        'optional_columns': [
            'עלויות_מותרות',
            'תדירות_דיווח',
            'הערות'
        ]
    }
}

# הגדרות מטבע
CURRENCY_CONFIG = {
    'base_currency': 'ILS',
    'supported_currencies': ['USD', 'EUR', 'GBP', 'ILS']
}

# הגדרות דוחות
REPORT_CONFIG = {
    'output_folder': 'reports',
    'date_format': '%Y-%m-%d',
    'decimal_places': 2
}

# חומרת התראות
class AlertSeverity:
    LOW = "נמוכה"
    MEDIUM = "בינונית"
    HIGH = "גבוהה"
    CRITICAL = "קריטית"

# קטגוריות הוצאות נפוצות
EXPENSE_CATEGORIES = [
    'כח אדם',
    'ציוד',
    'חומרים מתכלים',
    'נסיעות',
    'שירותים חיצוניים',
    'תשתיות',
    'אחר'
]

# מדדי KPI
KPI_DEFINITIONS = {
    'CPI': 'Cost Performance Index - יעילות עלות',
    'SPI': 'Schedule Performance Index - יעילות לוח זמנים',
    'EAC': 'Estimate at Completion - הערכת עלות סופית',
    'Burn_Rate': 'קצב שריפת תקציב',
    'Utilization': 'אחוז ניצול תקציב'
}

