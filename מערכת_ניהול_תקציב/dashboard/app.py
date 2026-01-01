# -*- coding: utf-8 -*-
"""
Dashboard אינטראקטיבי למערכת ניהול תקציב
הרצה: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import sys
from pathlib import Path

# הוספת נתיב למודולים
sys.path.append(str(Path(__file__).parent.parent))

from main import UnifiedBudgetIntelligence


# ==========================================
# הגדרות דף
# ==========================================

st.set_page_config(
    page_title="מערכת ניהול תקציב מדעי",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS מותאם
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1E3A5F;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
    }
    .alert-critical {
        background-color: #fee2e2;
        border-left: 4px solid #ef4444;
        padding: 1rem;
        margin: 0.5rem 0;
    }
    .alert-warning {
        background-color: #fef3c7;
        border-left: 4px solid #f59e0b;
        padding: 1rem;
        margin: 0.5rem 0;
    }
    .rtl {
        direction: rtl;
        text-align: right;
    }
</style>
""", unsafe_allow_html=True)


# ==========================================
# פונקציות עזר
# ==========================================

@st.cache_data
def load_and_analyze(uploaded_file):
    """טוען ומנתח נתונים"""
    df = pd.read_excel(uploaded_file)
    
    system = UnifiedBudgetIntelligence()
    system.historical_data = system._clean_data(df)
    
    try:
        results = system.run_full_analysis()
    except Exception as e:
        st.error(f"שגיאה בניתוח: {e}")
        results = None
    
    return df, results


def create_variance_chart(df):
    """גרף שונות לפי קטגוריה"""
    if 'קטגוריה' not in df.columns:
        return None
    
    category_data = df.groupby('קטגוריה').agg({
        'סכום_מתוכנן': 'sum',
        'סכום_בפועל': 'sum'
    }).reset_index()
    
    category_data['פער'] = category_data['סכום_בפועל'] - category_data['סכום_מתוכנן']
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name='מתוכנן',
        x=category_data['קטגוריה'],
        y=category_data['סכום_מתוכנן'],
        marker_color='#3b82f6'
    ))
    
    fig.add_trace(go.Bar(
        name='בפועל',
        x=category_data['קטגוריה'],
        y=category_data['סכום_בפועל'],
        marker_color='#ef4444'
    ))
    
    fig.update_layout(
        title='תקציב מתוכנן vs בפועל לפי קטגוריה',
        barmode='group',
        xaxis_title='קטגוריה',
        yaxis_title='סכום (₪)',
        legend=dict(orientation='h', yanchor='bottom', y=1.02)
    )
    
    return fig


def create_trend_chart(df):
    """גרף מגמות לאורך זמן"""
    if 'תאריך' not in df.columns:
        return None
    
    df['תאריך'] = pd.to_datetime(df['תאריך'])
    
    monthly = df.groupby(pd.Grouper(key='תאריך', freq='M')).agg({
        'סכום_מתוכנן': 'sum',
        'סכום_בפועל': 'sum'
    }).reset_index()
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=monthly['תאריך'],
        y=monthly['סכום_מתוכנן'],
        name='מתוכנן',
        line=dict(color='#3b82f6', dash='dash')
    ))
    
    fig.add_trace(go.Scatter(
        x=monthly['תאריך'],
        y=monthly['סכום_בפועל'],
        name='בפועל',
        line=dict(color='#ef4444'),
        fill='tonexty'
    ))
    
    fig.update_layout(
        title='מגמת הוצאות לאורך זמן',
        xaxis_title='תאריך',
        yaxis_title='סכום (₪)'
    )
    
    return fig


def create_pie_chart(df, column='קטגוריה', value='סכום_בפועל'):
    """גרף עוגה"""
    if column not in df.columns or value not in df.columns:
        return None
    
    data = df.groupby(column)[value].sum().reset_index()
    
    fig = px.pie(
        data,
        values=value,
        names=column,
        title=f'התפלגות הוצאות לפי {column}',
        color_discrete_sequence=px.colors.qualitative.Set3
    )
    
    return fig


def display_alerts(alerts):
    """הצגת התראות"""
    if not alerts:
        st.success("✅ אין התראות פעילות")
        return
    
    for alert in alerts[:10]:  # מקסימום 10
        if alert.severity in ['קריטית', 'CRITICAL']:
            st.markdown(f"""
            <div class="alert-critical">
                <strong>🚨 {alert.type}</strong><br>
                {alert.message}<br>
                <small>פרויקט: {alert.project} | המלצה: {alert.recommended_action}</small>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="alert-warning">
                <strong>⚠️ {alert.type}</strong><br>
                {alert.message}<br>
                <small>פרויקט: {alert.project}</small>
            </div>
            """, unsafe_allow_html=True)


# ==========================================
# סיידבר
# ==========================================

st.sidebar.image("https://via.placeholder.com/150x50?text=Logo", width=150)
st.sidebar.title("📊 ניהול תקציב")
st.sidebar.markdown("---")

# העלאת קובץ
st.sidebar.header("📁 טעינת נתונים")
uploaded_file = st.sidebar.file_uploader(
    "העלה קובץ אקסל",
    type=['xlsx', 'xls'],
    help="העלה קובץ עם עמודות: תאריך, קוד_פרויקט, שם_פרויקט, קטגוריה, סכום_מתוכנן, סכום_בפועל"
)

# הגדרות
st.sidebar.markdown("---")
st.sidebar.header("⚙️ הגדרות")
variance_threshold = st.sidebar.slider(
    "סף חריגה (%)",
    min_value=5,
    max_value=30,
    value=10
)

show_forecasts = st.sidebar.checkbox("הצג תחזיות", value=True)
show_anomalies = st.sidebar.checkbox("הצג חריגות", value=True)


# ==========================================
# תוכן ראשי
# ==========================================

st.markdown('<h1 class="main-header">🎯 מערכת ניהול תקציב מדעי</h1>', unsafe_allow_html=True)

if uploaded_file is None:
    # מסך פתיחה
    st.info("👈 העלה קובץ אקסל מהתפריט השמאלי כדי להתחיל")
    
    st.markdown("""
    ### ברוכים הבאים!
    
    מערכת זו מאפשרת:
    - 📊 **ניתוח תקציבי** - השוואת תכנון מול ביצוע
    - 🔍 **זיהוי חריגות** - איתור תבניות חריגות אוטומטית
    - 📈 **תחזיות** - חיזוי הוצאות עתידיות
    - ⚠️ **התראות** - הודעות על בעיות פוטנציאליות
    
    ### מבנה קובץ נדרש:
    | עמודה | תיאור |
    |--------|--------|
    | תאריך | תאריך ההוצאה |
    | קוד_פרויקט | מזהה פרויקט |
    | שם_פרויקט | שם הפרויקט |
    | קטגוריה | קטגוריית הוצאה |
    | סכום_מתוכנן | תקציב מאושר |
    | סכום_בפועל | הוצאה בפועל |
    """)

else:
    # ניתוח
    with st.spinner('מנתח נתונים...'):
        df, results = load_and_analyze(uploaded_file)
    
    if results is None:
        st.error("לא ניתן לנתח את הקובץ. וודא שהעמודות הנדרשות קיימות.")
        st.stop()
    
    # ==========================================
    # מדדים עיקריים (KPIs)
    # ==========================================
    
    st.header("📌 מדדים עיקריים")
    
    summary = results['summary']
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="תקציב כולל",
            value=f"₪{summary['total_budget']:,.0f}"
        )
    
    with col2:
        st.metric(
            label="ביצוע בפועל",
            value=f"₪{summary['total_actual']:,.0f}"
        )
    
    with col3:
        variance = summary['total_variance']
        st.metric(
            label="פער",
            value=f"₪{variance:,.0f}",
            delta=f"{summary['avg_variance_pct']:.1f}%",
            delta_color="inverse"
        )
    
    with col4:
        utilization = (summary['total_actual'] / summary['total_budget'] * 100) if summary['total_budget'] > 0 else 0
        st.metric(
            label="אחוז ניצול",
            value=f"{utilization:.1f}%"
        )
    
    st.markdown("---")
    
    # ==========================================
    # גרפים
    # ==========================================
    
    st.header("📊 ניתוח גרפי")
    
    tab1, tab2, tab3 = st.tabs(["📊 שונות", "📈 מגמות", "🥧 התפלגות"])
    
    with tab1:
        variance_fig = create_variance_chart(df)
        if variance_fig:
            st.plotly_chart(variance_fig, use_container_width=True)
        else:
            st.warning("לא ניתן ליצור גרף - חסרה עמודת קטגוריה")
    
    with tab2:
        trend_fig = create_trend_chart(df)
        if trend_fig:
            st.plotly_chart(trend_fig, use_container_width=True)
        else:
            st.warning("לא ניתן ליצור גרף - חסרה עמודת תאריך")
    
    with tab3:
        pie_fig = create_pie_chart(df)
        if pie_fig:
            st.plotly_chart(pie_fig, use_container_width=True)
    
    st.markdown("---")
    
    # ==========================================
    # התראות
    # ==========================================
    
    st.header("⚠️ התראות")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        display_alerts(results['alerts'])
    
    with col2:
        st.markdown("### סיכום")
        st.write(f"🔴 התראות קריטיות: {summary['critical_alerts']}")
        st.write(f"🟡 סה\"כ התראות: {summary['total_alerts']}")
        st.write(f"⚠️ פרויקטים בסיכון: {summary['high_risk_projects']}")
    
    st.markdown("---")
    
    # ==========================================
    # תחזיות
    # ==========================================
    
    if show_forecasts and 'forecast' in results and not results['forecast'].empty:
        st.header("📈 תחזית")
        
        forecast_df = results['forecast']
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=forecast_df['תאריך'],
            y=forecast_df['תחזית'],
            name='תחזית',
            line=dict(color='#3b82f6')
        ))
        
        fig.add_trace(go.Scatter(
            x=forecast_df['תאריך'],
            y=forecast_df['גבול_עליון'],
            name='גבול עליון',
            line=dict(color='rgba(59, 130, 246, 0.2)'),
            showlegend=False
        ))
        
        fig.add_trace(go.Scatter(
            x=forecast_df['תאריך'],
            y=forecast_df['גבול_תחתון'],
            name='גבול תחתון',
            fill='tonexty',
            fillcolor='rgba(59, 130, 246, 0.2)',
            line=dict(color='rgba(59, 130, 246, 0.2)'),
            showlegend=False
        ))
        
        if 'בפועל' in forecast_df.columns:
            fig.add_trace(go.Scatter(
                x=forecast_df['תאריך'],
                y=forecast_df['בפועל'],
                name='בפועל',
                mode='markers',
                marker=dict(color='#ef4444', size=8)
            ))
        
        fig.update_layout(
            title='תחזית תקציבית',
            xaxis_title='תאריך',
            yaxis_title='סכום (₪)'
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    
    # ==========================================
    # נתונים גולמיים
    # ==========================================
    
    with st.expander("📋 צפייה בנתונים"):
        st.dataframe(df, use_container_width=True)
    
    # ==========================================
    # ייצוא
    # ==========================================
    
    st.sidebar.markdown("---")
    st.sidebar.header("📥 ייצוא")
    
    if st.sidebar.button("ייצא דוח לאקסל"):
        # יצירת קובץ אקסל בזיכרון
        from io import BytesIO
        
        output = BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            pd.DataFrame([results['summary']]).to_excel(
                writer, sheet_name='סיכום', index=False
            )
            results['variance_analysis'].to_excel(
                writer, sheet_name='ניתוח_שונות', index=False
            )
            if not results['forecast'].empty:
                results['forecast'].to_excel(
                    writer, sheet_name='תחזית', index=False
                )
        
        st.sidebar.download_button(
            label="💾 הורד דוח",
            data=output.getvalue(),
            file_name=f"דוח_תקציב_{datetime.now().strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )


# ==========================================
# פוטר
# ==========================================

st.markdown("---")
st.markdown(
    "<center><small>מערכת ניהול תקציב מדעי © 2025</small></center>",
    unsafe_allow_html=True
)

