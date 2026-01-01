# -*- coding: utf-8 -*-
"""
מערכת ניהול תקציב מדעי - אפליקציה ראשית
הרצה: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime

# הגדרת דף ראשי
st.set_page_config(
    page_title="מערכת ניהול תקציב מדעי",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS גלובלי
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Heebo:wght@300;400;500;700&display=swap');
    
    * {
        font-family: 'Heebo', sans-serif;
    }
    
    .main-title {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1a365d;
        text-align: center;
        padding: 1rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 2rem;
    }
    
    .metric-container {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        border-radius: 15px;
        padding: 1.5rem;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        text-align: center;
    }
    
    .project-card {
        background: white;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 0.5rem 0;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
        border-right: 4px solid #667eea;
        transition: transform 0.2s;
    }
    
    .project-card:hover {
        transform: translateX(-5px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
    }
    
    .alert-critical {
        background: linear-gradient(135deg, #fee2e2 0%, #fecaca 100%);
        border-right: 4px solid #ef4444;
        border-radius: 8px;
        padding: 1rem;
        margin: 0.5rem 0;
    }
    
    .alert-high {
        background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
        border-right: 4px solid #f59e0b;
        border-radius: 8px;
        padding: 1rem;
        margin: 0.5rem 0;
    }
    
    .alert-medium {
        background: linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%);
        border-right: 4px solid #3b82f6;
        border-radius: 8px;
        padding: 1rem;
        margin: 0.5rem 0;
    }
    
    .status-good {
        color: #10b981;
        font-weight: 600;
    }
    
    .status-warning {
        color: #f59e0b;
        font-weight: 600;
    }
    
    .status-bad {
        color: #ef4444;
        font-weight: 600;
    }
    
    .nav-link {
        display: block;
        padding: 0.75rem 1rem;
        margin: 0.25rem 0;
        background: #f1f5f9;
        border-radius: 8px;
        text-decoration: none;
        color: #1e293b;
        transition: all 0.2s;
    }
    
    .nav-link:hover {
        background: #e2e8f0;
        transform: translateX(-3px);
    }
    
    .rtl {
        direction: rtl;
        text-align: right;
    }
    
    .stButton > button {
        width: 100%;
        border-radius: 8px;
        font-weight: 500;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# אתחול Session State
# ==========================================

if 'data_loaded' not in st.session_state:
    st.session_state.data_loaded = False
    st.session_state.df = None
    st.session_state.results = None
    st.session_state.selected_project = None
    st.session_state.selected_alert = None
    st.session_state.current_page = 'main'


# ==========================================
# פונקציות עזר
# ==========================================

def generate_sample_data():
    """יוצר נתוני דוגמה ל-10 פרויקטים"""
    np.random.seed(42)
    
    projects = [
        ('PRJ-001', 'מחקר אקלים ים תיכוני', 'מחקר', 'GRT-BSF-2024'),
        ('PRJ-002', 'פיתוח חיישנים חכמים', 'פיתוח', 'GRT-ISF-2024'),
        ('PRJ-003', 'ניתוח נתוני לוויין', 'מחקר', 'GRT-EU-2024'),
        ('PRJ-004', 'מודל חיזוי מזג אוויר', 'פיתוח', 'GRT-INTERNAL'),
        ('PRJ-005', 'מיפוי מערכות אקולוגיות', 'מחקר', 'GRT-BSF-2024'),
        ('PRJ-006', 'בינה מלאכותית לרפואה', 'פיתוח', 'GRT-ISF-2024'),
        ('PRJ-007', 'חקר אנרגיה מתחדשת', 'מחקר', 'GRT-EU-2024'),
        ('PRJ-008', 'פלטפורמת למידה דיגיטלית', 'פיתוח', 'GRT-INTERNAL'),
        ('PRJ-009', 'מחקר ביוטכנולוגיה', 'מחקר', 'GRT-BSF-2024'),
        ('PRJ-010', 'פיתוח רובוטיקה', 'פיתוח', 'GRT-ISF-2024'),
    ]
    
    categories = ['כח אדם', 'ציוד', 'חומרים', 'נסיעות', 'שירותים', 'תשתיות']
    
    data = []
    
    for project_id, project_name, project_type, grant in projects:
        base_budget = np.random.randint(200000, 800000)
        
        for month in range(1, 13):
            for category in np.random.choice(categories, size=np.random.randint(2, 5), replace=False):
                planned = np.random.randint(5000, 50000)
                # יצירת חריגות אקראיות
                variance_factor = np.random.choice([0.8, 0.9, 1.0, 1.05, 1.1, 1.2, 1.5], p=[0.1, 0.15, 0.3, 0.2, 0.15, 0.08, 0.02])
                actual = int(planned * variance_factor)
                
                data.append({
                    'תאריך': datetime(2024, month, 15),
                    'קוד_פרויקט': project_id,
                    'שם_פרויקט': project_name,
                    'סוג_פרויקט': project_type,
                    'קטגוריה': category,
                    'סכום_מתוכנן': planned,
                    'סכום_בפועל': actual,
                    'מענק': grant,
                    'תאריך_סיום_מענק': datetime(2025, np.random.randint(6, 12), 28)
                })
    
    return pd.DataFrame(data)


def normalize_columns(df):
    """מנרמל שמות עמודות לפורמט אחיד"""
    column_mapping = {
        # תאריך
        'date': 'תאריך',
        'תאריך': 'תאריך',
        'Date': 'תאריך',
        
        # קוד פרויקט
        'project_id': 'קוד_פרויקט',
        'קוד פרויקט': 'קוד_פרויקט',
        'קוד_פרויקט': 'קוד_פרויקט',
        'Project ID': 'קוד_פרויקט',
        
        # שם פרויקט
        'project_name': 'שם_פרויקט',
        'שם פרויקט': 'שם_פרויקט',
        'שם_פרויקט': 'שם_פרויקט',
        'Project Name': 'שם_פרויקט',
        
        # קטגוריה
        'category': 'קטגוריה',
        'קטגוריה': 'קטגוריה',
        'Category': 'קטגוריה',
        
        # סכום מתוכנן
        'budget': 'סכום_מתוכנן',
        'planned': 'סכום_מתוכנן',
        'סכום מתוכנן': 'סכום_מתוכנן',
        'סכום_מתוכנן': 'סכום_מתוכנן',
        'תקציב': 'סכום_מתוכנן',
        'Budget': 'סכום_מתוכנן',
        'Planned': 'סכום_מתוכנן',
        
        # סכום בפועל
        'actual': 'סכום_בפועל',
        'סכום בפועל': 'סכום_בפועל',
        'סכום_בפועל': 'סכום_בפועל',
        'ביצוע': 'סכום_בפועל',
        'Actual': 'סכום_בפועל',
        
        # מענק
        'grant': 'מענק',
        'מענק': 'מענק',
        'Grant': 'מענק',
    }
    
    # ניקוי שמות עמודות
    df.columns = df.columns.str.strip()
    
    # החלפת שמות
    new_columns = {}
    for col in df.columns:
        if col in column_mapping:
            new_columns[col] = column_mapping[col]
    
    df = df.rename(columns=new_columns)
    
    return df


def analyze_data(df):
    """מנתח את הנתונים"""
    # נרמול שמות עמודות
    df = normalize_columns(df)
    
    # בדיקה שיש עמודות נדרשות
    required_cols = ['סכום_מתוכנן', 'סכום_בפועל']
    missing = [c for c in required_cols if c not in df.columns]
    
    if missing:
        # ניסיון למצוא עמודות נומריות
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if len(numeric_cols) >= 2:
            df['סכום_מתוכנן'] = df[numeric_cols[0]]
            df['סכום_בפועל'] = df[numeric_cols[1]]
    
    # ניתוח שונות
    df['variance'] = df['סכום_בפועל'] - df['סכום_מתוכנן']
    df['variance_pct'] = (df['variance'] / df['סכום_מתוכנן'].replace(0, 1)) * 100
    
    # סיווג חומרה
    df['severity'] = df['variance_pct'].abs().apply(
        lambda x: 'קריטי' if x > 20 else 'גבוה' if x > 10 else 'בינוני' if x > 5 else 'תקין'
    )
    
    # ניצול
    df['utilization'] = (df['סכום_בפועל'] / df['סכום_מתוכנן'].replace(0, 1)) * 100
    
    # יצירת עמודות חסרות אם צריך
    if 'קוד_פרויקט' not in df.columns:
        df['קוד_פרויקט'] = 'PRJ-001'
    if 'שם_פרויקט' not in df.columns:
        df['שם_פרויקט'] = df['קוד_פרויקט']
    if 'מענק' not in df.columns:
        df['מענק'] = 'לא מוגדר'
    if 'תאריך_סיום_מענק' not in df.columns:
        df['תאריך_סיום_מענק'] = datetime.now().replace(year=datetime.now().year + 1)
    
    # סיכום לפי פרויקט
    project_summary = df.groupby(['קוד_פרויקט', 'שם_פרויקט']).agg({
        'סכום_מתוכנן': 'sum',
        'סכום_בפועל': 'sum',
        'variance': 'sum',
        'מענק': 'first',
        'תאריך_סיום_מענק': 'first'
    }).reset_index()
    
    project_summary['variance_pct'] = (project_summary['variance'] / project_summary['סכום_מתוכנן'].replace(0, 1)) * 100
    project_summary['utilization'] = (project_summary['סכום_בפועל'] / project_summary['סכום_מתוכנן'].replace(0, 1)) * 100
    project_summary['status'] = project_summary['variance_pct'].abs().apply(
        lambda x: '🔴 חריגה' if x > 15 else '🟡 נדרשת בדיקה' if x > 5 else '🟢 תקין'
    )
    
    # יצירת התראות
    alerts = []
    alert_id = 1
    
    for _, row in project_summary.iterrows():
        # חריגה תקציבית
        if abs(row['variance_pct']) > 10:
            severity = 'קריטי' if abs(row['variance_pct']) > 20 else 'גבוה'
            alerts.append({
                'id': f'ALT-{alert_id:04d}',
                'type': 'חריגה תקציבית',
                'severity': severity,
                'project_id': row['קוד_פרויקט'],
                'project_name': row['שם_פרויקט'],
                'message': f"חריגה של {row['variance_pct']:.1f}% מהתקציב המתוכנן",
                'value': row['variance'],
                'recommendation': 'בדיקת הוצאות ועדכון תקציב' if row['variance'] > 0 else 'בחינת האצת ביצוע',
                'created_at': datetime.now()
            })
            alert_id += 1
        
        # בדיקת פקיעת מענק
        days_to_expiry = (row['תאריך_סיום_מענק'] - datetime.now()).days
        if 0 < days_to_expiry < 60:
            severity = 'קריטי' if days_to_expiry < 30 else 'גבוה'
            alerts.append({
                'id': f'ALT-{alert_id:04d}',
                'type': 'מענק עומד לפוג',
                'severity': severity,
                'project_id': row['קוד_פרויקט'],
                'project_name': row['שם_פרויקט'],
                'message': f"המענק {row['מענק']} יפוג בעוד {days_to_expiry} ימים",
                'value': days_to_expiry,
                'recommendation': 'ניצול יתרת המענק והכנת דיווח סופי',
                'created_at': datetime.now()
            })
            alert_id += 1
        
        # ניצול נמוך
        if row['utilization'] < 60:
            alerts.append({
                'id': f'ALT-{alert_id:04d}',
                'type': 'ניצול נמוך',
                'severity': 'בינוני',
                'project_id': row['קוד_פרויקט'],
                'project_name': row['שם_פרויקט'],
                'message': f"ניצול תקציב נמוך: {row['utilization']:.1f}%",
                'value': row['utilization'],
                'recommendation': 'בחינת לוח זמנים והאצת ביצוע',
                'created_at': datetime.now()
            })
            alert_id += 1
    
    alerts_df = pd.DataFrame(alerts)
    
    return {
        'df': df,
        'project_summary': project_summary,
        'alerts': alerts_df,
        'total_budget': df['סכום_מתוכנן'].sum(),
        'total_actual': df['סכום_בפועל'].sum(),
        'total_variance': df['variance'].sum(),
        'num_projects': len(project_summary),
        'critical_alerts': len(alerts_df[alerts_df['severity'] == 'קריטי']) if not alerts_df.empty else 0
    }


# ==========================================
# סיידבר - ניווט ראשי
# ==========================================

with st.sidebar:
    st.markdown("## 📊 ניהול תקציב")
    st.markdown("---")
    
    # טעינת/יצירת נתונים
    st.markdown("### 📁 נתונים")
    
    uploaded_file = st.file_uploader(
        "העלה קובץ אקסל",
        type=['xlsx', 'xls'],
        key='file_uploader'
    )
    
    if st.button("🔄 צור נתוני דוגמה", use_container_width=True):
        st.session_state.df = generate_sample_data()
        st.session_state.results = analyze_data(st.session_state.df)
        st.session_state.data_loaded = True
        st.success("נתוני דוגמה נוצרו!")
    
    if uploaded_file:
        try:
            # בדיקה אם יש מספר גיליונות
            xl = pd.ExcelFile(uploaded_file)
            
            if len(xl.sheet_names) > 1:
                # קובץ עם גיליון לכל פרויקט
                st.info(f"זוהו {len(xl.sheet_names)} גיליונות - פרויקט בכל גיליון")
                all_data = []
                
                for sheet_name in xl.sheet_names:
                    df = pd.read_excel(xl, sheet_name=sheet_name)
                    
                    # הוספת שם פרויקט מהגיליון אם לא קיים
                    if 'שם_פרויקט' not in df.columns:
                        df['שם_פרויקט'] = sheet_name
                    if 'קוד_פרויקט' not in df.columns:
                        df['קוד_פרויקט'] = f"PRJ-{xl.sheet_names.index(sheet_name)+1:03d}"
                    
                    all_data.append(df)
                
                st.session_state.df = pd.concat(all_data, ignore_index=True)
            else:
                # קובץ עם גיליון אחד
                st.session_state.df = pd.read_excel(xl, sheet_name=0)
            
            st.session_state.results = analyze_data(st.session_state.df)
            st.session_state.data_loaded = True
            st.success(f"נטענו {len(st.session_state.df)} שורות בהצלחה!")
        except Exception as e:
            st.error(f"שגיאה: {e}")
            import traceback
            st.code(traceback.format_exc())
    
    st.markdown("---")
    
    # ניווט
    st.markdown("### 🧭 ניווט")
    
    if st.button("🏠 מסך ראשי", use_container_width=True, type="primary" if st.session_state.current_page == 'main' else "secondary"):
        st.session_state.current_page = 'main'
        st.session_state.selected_project = None
        st.session_state.selected_alert = None
        st.rerun()
    
    if st.button("⚠️ מסך התראות", use_container_width=True, type="primary" if st.session_state.current_page == 'alerts' else "secondary"):
        st.session_state.current_page = 'alerts'
        st.session_state.selected_project = None
        st.session_state.selected_alert = None
        st.rerun()
    
    if st.button("📈 דוחות", use_container_width=True, type="primary" if st.session_state.current_page == 'reports' else "secondary"):
        st.session_state.current_page = 'reports'
        st.rerun()
    
    # מידע על פרויקט נבחר
    if st.session_state.selected_project:
        st.markdown("---")
        st.markdown(f"### 📌 פרויקט נבחר")
        st.info(st.session_state.selected_project)
        
        if st.button("❌ נקה בחירה", use_container_width=True):
            st.session_state.selected_project = None
            st.session_state.current_page = 'main'
            st.rerun()


# ==========================================
# תוכן ראשי - לפי דף נבחר
# ==========================================

if not st.session_state.data_loaded:
    # מסך פתיחה
    st.markdown('<h1 class="main-title">🎯 מערכת ניהול תקציב מדעי</h1>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("""
        <div style="text-align: center; padding: 3rem; background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%); border-radius: 20px;">
            <h2>ברוכים הבאים! 👋</h2>
            <p style="font-size: 1.2rem; color: #64748b;">
                מערכת זו מאפשרת ניהול, ניתוח ומעקב תקציבי<br>
                עבור פרויקטים מדעיים ומחקריים
            </p>
            <br>
            <p>
                <strong>להתחלה:</strong><br>
                העלה קובץ אקסל מהתפריט השמאלי<br>
                או לחץ על "צור נתוני דוגמה"
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        st.markdown("""
        ### ✨ יכולות המערכת:
        
        | יכולת | תיאור |
        |--------|--------|
        | 📊 **מסך ראשי** | סקירת כל הפרויקטים והתקציב הכולל |
        | 📋 **מסך פרויקט** | דוחות ומידע מפורט על כל פרויקט |
        | ⚠️ **מסך התראות** | כל ההתראות עם אפשרות להשתרשרות |
        | 📈 **דוחות** | ניתוחים וגרפים מתקדמים |
        """)

elif st.session_state.current_page == 'main':
    # ==========================================
    # מסך ראשי - כל הפרויקטים
    # ==========================================
    
    st.markdown('<h1 class="main-title">🏠 מסך ראשי - סקירת פרויקטים</h1>', unsafe_allow_html=True)
    
    results = st.session_state.results
    
    # KPIs ראשיים
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric(
            "📊 סה״כ פרויקטים",
            f"{results['num_projects']}"
        )
    
    with col2:
        st.metric(
            "💰 תקציב כולל",
            f"₪{results['total_budget']:,.0f}"
        )
    
    with col3:
        st.metric(
            "💸 ביצוע בפועל",
            f"₪{results['total_actual']:,.0f}"
        )
    
    with col4:
        variance_pct = (results['total_variance'] / results['total_budget']) * 100 if results['total_budget'] > 0 else 0
        st.metric(
            "📉 פער כולל",
            f"₪{results['total_variance']:,.0f}",
            f"{variance_pct:+.1f}%",
            delta_color="inverse"
        )
    
    with col5:
        st.metric(
            "🚨 התראות קריטיות",
            f"{results['critical_alerts']}",
            delta_color="off"
        )
    
    st.markdown("---")
    
    # רשימת פרויקטים
    st.markdown("## 📋 רשימת פרויקטים")
    
    # סינון
    col1, col2 = st.columns([3, 1])
    with col1:
        search = st.text_input("🔍 חיפוש פרויקט", placeholder="הקלד שם או קוד פרויקט...")
    with col2:
        status_filter = st.selectbox("סינון לפי סטטוס", ['הכל', '🔴 חריגה', '🟡 נדרשת בדיקה', '🟢 תקין'])
    
    project_summary = results['project_summary']
    
    # החלת סינון
    if search:
        project_summary = project_summary[
            project_summary['שם_פרויקט'].str.contains(search, case=False, na=False) |
            project_summary['קוד_פרויקט'].str.contains(search, case=False, na=False)
        ]
    
    if status_filter != 'הכל':
        project_summary = project_summary[project_summary['status'] == status_filter]
    
    # הצגת פרויקטים
    for _, project in project_summary.iterrows():
        col1, col2, col3, col4, col5 = st.columns([3, 2, 2, 2, 1])
        
        with col1:
            st.markdown(f"""
            **{project['שם_פרויקט']}**  
            <small style="color: #64748b;">{project['קוד_פרויקט']} | {project['מענק']}</small>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"💰 **תקציב:** ₪{project['סכום_מתוכנן']:,.0f}")
        
        with col3:
            st.markdown(f"💸 **ביצוע:** ₪{project['סכום_בפועל']:,.0f}")
        
        with col4:
            color = 'status-bad' if project['variance_pct'] > 10 else 'status-warning' if project['variance_pct'] > 5 else 'status-good'
            st.markdown(f"""
            <span class="{color}">{project['status']}</span><br>
            <small>פער: {project['variance_pct']:+.1f}%</small>
            """, unsafe_allow_html=True)
        
        with col5:
            if st.button("📋", key=f"btn_{project['קוד_פרויקט']}", help="צפה בפרטים"):
                st.session_state.selected_project = project['קוד_פרויקט']
                st.session_state.current_page = 'project_detail'
                st.rerun()
        
        st.markdown("---")


elif st.session_state.current_page == 'project_detail':
    # ==========================================
    # מסך פרויקט - פרטים מלאים
    # ==========================================
    
    import plotly.express as px
    import plotly.graph_objects as go
    
    project_id = st.session_state.selected_project
    results = st.session_state.results
    df = st.session_state.df
    
    # מידע על הפרויקט
    project_data = df[df['קוד_פרויקט'] == project_id]
    project_info = results['project_summary'][results['project_summary']['קוד_פרויקט'] == project_id].iloc[0]
    
    st.markdown(f'<h1 class="main-title">📋 {project_info["שם_פרויקט"]}</h1>', unsafe_allow_html=True)
    
    # לחצן חזרה
    if st.button("⬅️ חזור למסך ראשי"):
        st.session_state.current_page = 'main'
        st.session_state.selected_project = None
        st.rerun()
    
    st.markdown("---")
    
    # KPIs פרויקט
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("קוד פרויקט", project_id)
    
    with col2:
        st.metric("תקציב מאושר", f"₪{project_info['סכום_מתוכנן']:,.0f}")
    
    with col3:
        st.metric(
            "ביצוע בפועל",
            f"₪{project_info['סכום_בפועל']:,.0f}",
            f"{project_info['variance_pct']:+.1f}%",
            delta_color="inverse"
        )
    
    with col4:
        days_to_expiry = (project_info['תאריך_סיום_מענק'] - datetime.now()).days
        st.metric(
            "ימים לסיום מענק",
            f"{days_to_expiry}",
            "⚠️ קרוב" if days_to_expiry < 60 else "✅"
        )
    
    st.markdown("---")
    
    # טאבים
    tab1, tab2, tab3, tab4 = st.tabs(["📊 ניתוח תקציב", "📈 מגמות", "⚠️ התראות", "📋 פירוט"])
    
    with tab1:
        # ניתוח לפי קטגוריה
        st.markdown("### ניתוח לפי קטגוריה")
        
        category_data = project_data.groupby('קטגוריה').agg({
            'סכום_מתוכנן': 'sum',
            'סכום_בפועל': 'sum'
        }).reset_index()
        category_data['פער'] = category_data['סכום_בפועל'] - category_data['סכום_מתוכנן']
        category_data['פער_%'] = (category_data['פער'] / category_data['סכום_מתוכנן'].replace(0, 1)) * 100
        
        col1, col2 = st.columns(2)
        
        with col1:
            fig = go.Figure(data=[
                go.Bar(name='מתוכנן', x=category_data['קטגוריה'], y=category_data['סכום_מתוכנן'], marker_color='#3b82f6'),
                go.Bar(name='בפועל', x=category_data['קטגוריה'], y=category_data['סכום_בפועל'], marker_color='#ef4444')
            ])
            fig.update_layout(title='תקציב vs ביצוע לפי קטגוריה', barmode='group')
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            fig = px.pie(category_data, values='סכום_בפועל', names='קטגוריה', title='התפלגות הוצאות')
            st.plotly_chart(fig, use_container_width=True)
        
        # טבלת קטגוריות
        st.dataframe(
            category_data.style.format({
                'סכום_מתוכנן': '₪{:,.0f}',
                'סכום_בפועל': '₪{:,.0f}',
                'פער': '₪{:,.0f}',
                'פער_%': '{:+.1f}%'
            }),
            use_container_width=True
        )
    
    with tab2:
        # מגמות לאורך זמן
        st.markdown("### מגמת הוצאות לאורך זמן")
        
        monthly_data = project_data.groupby(pd.Grouper(key='תאריך', freq='M')).agg({
            'סכום_מתוכנן': 'sum',
            'סכום_בפועל': 'sum'
        }).reset_index()
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=monthly_data['תאריך'], y=monthly_data['סכום_מתוכנן'],
            name='מתוכנן', line=dict(color='#3b82f6', dash='dash')
        ))
        fig.add_trace(go.Scatter(
            x=monthly_data['תאריך'], y=monthly_data['סכום_בפועל'],
            name='בפועל', line=dict(color='#ef4444'), fill='tonexty'
        ))
        fig.update_layout(title='מגמת הוצאות חודשית', xaxis_title='חודש', yaxis_title='סכום (₪)')
        st.plotly_chart(fig, use_container_width=True)
        
        # ניצול מצטבר
        monthly_data['מתוכנן_מצטבר'] = monthly_data['סכום_מתוכנן'].cumsum()
        monthly_data['בפועל_מצטבר'] = monthly_data['סכום_בפועל'].cumsum()
        
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=monthly_data['תאריך'], y=monthly_data['מתוכנן_מצטבר'],
            name='מתוכנן מצטבר', line=dict(color='#3b82f6')
        ))
        fig2.add_trace(go.Scatter(
            x=monthly_data['תאריך'], y=monthly_data['בפועל_מצטבר'],
            name='בפועל מצטבר', line=dict(color='#ef4444')
        ))
        fig2.update_layout(title='ניצול תקציב מצטבר', xaxis_title='חודש', yaxis_title='סכום מצטבר (₪)')
        st.plotly_chart(fig2, use_container_width=True)
    
    with tab3:
        # התראות הפרויקט
        st.markdown("### התראות פרויקט")
        
        project_alerts = results['alerts'][results['alerts']['project_id'] == project_id]
        
        if project_alerts.empty:
            st.success("✅ אין התראות לפרויקט זה")
        else:
            for _, alert in project_alerts.iterrows():
                alert_class = 'alert-critical' if alert['severity'] == 'קריטי' else 'alert-high' if alert['severity'] == 'גבוה' else 'alert-medium'
                icon = '🚨' if alert['severity'] == 'קריטי' else '⚠️' if alert['severity'] == 'גבוה' else 'ℹ️'
                
                st.markdown(f"""
                <div class="{alert_class}">
                    <strong>{icon} {alert['type']}</strong> | {alert['severity']}<br>
                    {alert['message']}<br>
                    <small>📌 המלצה: {alert['recommendation']}</small>
                </div>
                """, unsafe_allow_html=True)
    
    with tab4:
        # פירוט מלא
        st.markdown("### פירוט הוצאות")
        
        display_df = project_data[['תאריך', 'קטגוריה', 'סכום_מתוכנן', 'סכום_בפועל', 'variance', 'variance_pct']].copy()
        display_df.columns = ['תאריך', 'קטגוריה', 'מתוכנן', 'בפועל', 'פער', 'פער %']
        
        st.dataframe(
            display_df.style.format({
                'מתוכנן': '₪{:,.0f}',
                'בפועל': '₪{:,.0f}',
                'פער': '₪{:,.0f}',
                'פער %': '{:+.1f}%'
            }),
            use_container_width=True,
            height=400
        )


elif st.session_state.current_page == 'alerts':
    # ==========================================
    # מסך התראות
    # ==========================================
    
    st.markdown('<h1 class="main-title">⚠️ מסך התראות</h1>', unsafe_allow_html=True)
    
    results = st.session_state.results
    alerts_df = results['alerts']
    
    if alerts_df.empty:
        st.success("✅ אין התראות פעילות")
    else:
        # סיכום התראות
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            critical = len(alerts_df[alerts_df['severity'] == 'קריטי'])
            st.metric("🚨 קריטי", critical)
        
        with col2:
            high = len(alerts_df[alerts_df['severity'] == 'גבוה'])
            st.metric("⚠️ גבוה", high)
        
        with col3:
            medium = len(alerts_df[alerts_df['severity'] == 'בינוני'])
            st.metric("ℹ️ בינוני", medium)
        
        with col4:
            st.metric("📊 סה״כ", len(alerts_df))
        
        st.markdown("---")
        
        # סינון
        col1, col2, col3 = st.columns(3)
        with col1:
            severity_filter = st.selectbox("סינון לפי חומרה", ['הכל', 'קריטי', 'גבוה', 'בינוני'])
        with col2:
            type_filter = st.selectbox("סינון לפי סוג", ['הכל'] + list(alerts_df['type'].unique()))
        with col3:
            search_alert = st.text_input("חיפוש", placeholder="שם פרויקט...")
        
        # החלת סינון
        filtered_alerts = alerts_df.copy()
        
        if severity_filter != 'הכל':
            filtered_alerts = filtered_alerts[filtered_alerts['severity'] == severity_filter]
        
        if type_filter != 'הכל':
            filtered_alerts = filtered_alerts[filtered_alerts['type'] == type_filter]
        
        if search_alert:
            filtered_alerts = filtered_alerts[
                filtered_alerts['project_name'].str.contains(search_alert, case=False, na=False)
            ]
        
        st.markdown("---")
        
        # הצגת התראות
        if st.session_state.selected_alert:
            # מסך פרטי התראה
            alert = alerts_df[alerts_df['id'] == st.session_state.selected_alert].iloc[0]
            
            if st.button("⬅️ חזור לרשימת התראות"):
                st.session_state.selected_alert = None
                st.rerun()
            
            st.markdown(f"## 🔔 פרטי התראה: {alert['id']}")
            
            alert_class = 'alert-critical' if alert['severity'] == 'קריטי' else 'alert-high' if alert['severity'] == 'גבוה' else 'alert-medium'
            
            st.markdown(f"""
            <div class="{alert_class}" style="padding: 2rem;">
                <h3>{alert['type']}</h3>
                <p><strong>חומרה:</strong> {alert['severity']}</p>
                <p><strong>פרויקט:</strong> {alert['project_name']} ({alert['project_id']})</p>
                <p><strong>הודעה:</strong> {alert['message']}</p>
                <p><strong>ערך:</strong> {alert['value']:,.2f}</p>
                <p><strong>תאריך:</strong> {alert['created_at'].strftime('%d/%m/%Y %H:%M')}</p>
                <hr>
                <p><strong>📌 המלצה לפעולה:</strong></p>
                <p>{alert['recommendation']}</p>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("---")
            
            # מעבר לפרויקט
            if st.button(f"📋 עבור לפרויקט: {alert['project_name']}", use_container_width=True):
                st.session_state.selected_project = alert['project_id']
                st.session_state.selected_alert = None
                st.session_state.current_page = 'project_detail'
                st.rerun()
        
        else:
            # רשימת התראות
            for _, alert in filtered_alerts.iterrows():
                alert_class = 'alert-critical' if alert['severity'] == 'קריטי' else 'alert-high' if alert['severity'] == 'גבוה' else 'alert-medium'
                icon = '🚨' if alert['severity'] == 'קריטי' else '⚠️' if alert['severity'] == 'גבוה' else 'ℹ️'
                
                col1, col2 = st.columns([5, 1])
                
                with col1:
                    st.markdown(f"""
                    <div class="{alert_class}">
                        <strong>{icon} {alert['type']}</strong> | {alert['severity']}<br>
                        <strong>פרויקט:</strong> {alert['project_name']}<br>
                        {alert['message']}
                    </div>
                    """, unsafe_allow_html=True)
                
                with col2:
                    if st.button("🔍", key=f"alert_{alert['id']}", help="צפה בפרטים"):
                        st.session_state.selected_alert = alert['id']
                        st.rerun()


elif st.session_state.current_page == 'reports':
    # ==========================================
    # מסך דוחות
    # ==========================================
    
    import plotly.express as px
    import plotly.graph_objects as go
    
    st.markdown('<h1 class="main-title">📈 דוחות וניתוחים</h1>', unsafe_allow_html=True)
    
    results = st.session_state.results
    df = st.session_state.df
    
    tab1, tab2, tab3 = st.tabs(["📊 סיכום כללי", "🔍 ניתוח חריגות", "📈 מגמות"])
    
    with tab1:
        st.markdown("### סיכום תקציבי כללי")
        
        # גרף התפלגות לפי פרויקט
        project_summary = results['project_summary']
        
        fig = px.bar(
            project_summary,
            x='שם_פרויקט',
            y=['סכום_מתוכנן', 'סכום_בפועל'],
            barmode='group',
            title='תקציב vs ביצוע לפי פרויקט'
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # גרף עוגה
        col1, col2 = st.columns(2)
        
        with col1:
            fig = px.pie(
                project_summary,
                values='סכום_מתוכנן',
                names='שם_פרויקט',
                title='התפלגות תקציב מתוכנן'
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            fig = px.pie(
                project_summary,
                values='סכום_בפועל',
                names='שם_פרויקט',
                title='התפלגות ביצוע בפועל'
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        st.markdown("### ניתוח חריגות")
        
        # גרף פער
        fig = go.Figure()
        
        colors = ['#ef4444' if v > 0 else '#10b981' for v in project_summary['variance']]
        
        fig.add_trace(go.Bar(
            x=project_summary['שם_פרויקט'],
            y=project_summary['variance'],
            marker_color=colors,
            text=project_summary['variance'].apply(lambda x: f'₪{x:,.0f}'),
            textposition='outside'
        ))
        
        fig.update_layout(title='פער תקציבי לפי פרויקט', yaxis_title='פער (₪)')
        st.plotly_chart(fig, use_container_width=True)
        
        # טבלת חריגות
        st.markdown("### פרויקטים לפי חומרת חריגה")
        
        display_summary = project_summary[['קוד_פרויקט', 'שם_פרויקט', 'סכום_מתוכנן', 'סכום_בפועל', 'variance', 'variance_pct', 'status']].copy()
        display_summary = display_summary.sort_values('variance_pct', ascending=False)
        
        st.dataframe(
            display_summary.style.format({
                'סכום_מתוכנן': '₪{:,.0f}',
                'סכום_בפועל': '₪{:,.0f}',
                'variance': '₪{:,.0f}',
                'variance_pct': '{:+.1f}%'
            }),
            use_container_width=True
        )
    
    with tab3:
        st.markdown("### מגמות כלליות")
        
        # מגמה חודשית כוללת
        monthly_total = df.groupby(pd.Grouper(key='תאריך', freq='M')).agg({
            'סכום_מתוכנן': 'sum',
            'סכום_בפועל': 'sum'
        }).reset_index()
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=monthly_total['תאריך'],
            y=monthly_total['סכום_מתוכנן'],
            name='מתוכנן',
            line=dict(color='#3b82f6', width=3)
        ))
        fig.add_trace(go.Scatter(
            x=monthly_total['תאריך'],
            y=monthly_total['סכום_בפועל'],
            name='בפועל',
            line=dict(color='#ef4444', width=3)
        ))
        fig.update_layout(title='מגמת הוצאות כוללת', xaxis_title='חודש', yaxis_title='סכום (₪)')
        st.plotly_chart(fig, use_container_width=True)
        
        # לפי קטגוריה
        category_monthly = df.groupby([pd.Grouper(key='תאריך', freq='M'), 'קטגוריה'])['סכום_בפועל'].sum().reset_index()
        
        fig = px.line(
            category_monthly,
            x='תאריך',
            y='סכום_בפועל',
            color='קטגוריה',
            title='מגמה לפי קטגוריה'
        )
        st.plotly_chart(fig, use_container_width=True)


# ==========================================
# פוטר
# ==========================================

st.markdown("---")
st.markdown(
    "<center><small>מערכת ניהול תקציב מדעי © 2025 | גרסה 1.0</small></center>",
    unsafe_allow_html=True
)

