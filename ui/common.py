import streamlit as st
from datetime import datetime
import pandas as pd
from backend.db import get_connection


def show_header(user):
    pass

def show_gdpr_notice():
    pass


def show_footer():
    st.write("---")
    
    st.caption(
        "Last loaded: "
        + datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )


def show_sidebar_navigation(user):
    with st.sidebar:
        st.title("Hospital Management System")
        st.divider()
        
        st.write(f"**{user['username']}**")
        st.write(f"Role: {user['role']}")
        st.divider()
        
        if user["role"] == "admin":
            page = st.radio(
                "View",
                ["Dashboard", "Patient List", "Audit Logs"],
                key="page_selector",
                label_visibility="collapsed"
            )
        else:
            page = st.radio(
                "View",
                ["Dashboard", "Patient List"],
                key="page_selector",
                label_visibility="collapsed"
            )
        
        st.divider()
        
        if st.button("Logout", use_container_width=True, key="sidebar_logout"):
            st.session_state["user"] = None
            st.session_state["logged_in"] = False
            st.rerun()
        
        if "Dashboard" in page:
            return "dashboard"
        elif "Patient List" in page:
            return "patient_list"
        elif "Audit Logs" in page:
            return "logs"
        
        return "dashboard"


def show_dashboard_analytics(user):
    st.markdown("## Dashboard Analytics")
    
    try:
        conn = get_connection()
        cur = conn.cursor()
        
        cur.execute("SELECT COUNT(*) FROM patients;")
        total_patients = cur.fetchone()[0]
        
        cur.execute(
            """
            SELECT diagnosis, COUNT(*) as count 
            FROM patients 
            GROUP BY diagnosis;
            """
        )
        diagnosis_data = cur.fetchall()
        
        if user["role"] == "doctor":
            cur.execute(
                """
                SELECT id, anonymized_name, diagnosis, created_at 
                FROM patients 
                ORDER BY created_at DESC 
                LIMIT 5;
                """
            )
            column_names = ["ID", "Anonymized Name", "Diagnosis", "Created At"]
        else:
            cur.execute(
                """
                SELECT id, name, diagnosis, created_at 
                FROM patients 
                ORDER BY created_at DESC 
                LIMIT 5;
                """
            )
            column_names = ["ID", "Name", "Diagnosis", "Created At"]
        
        recent_patients = cur.fetchall()
        conn.close()
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Patients", total_patients)
        
        with col2:
            st.metric("System Status", "Operational")
        
        with col3:
            st.metric("Last Updated", datetime.now().strftime("%H:%M:%S"))
        
        st.divider()
        
        if diagnosis_data:
            st.markdown("### Patients by Diagnosis")
            df_diagnosis = pd.DataFrame(diagnosis_data, columns=["Diagnosis", "Count"])
            st.bar_chart(
                df_diagnosis.set_index("Diagnosis"),
                color=["#6eb52f"]
            )
        
        if recent_patients:
            st.markdown("### Recent Patients")
            patients_data = [dict(p) for p in recent_patients]
            df_recent = pd.DataFrame(patients_data)
            st.dataframe(df_recent, use_container_width=True)
        
    except Exception as e:
        st.markdown(f"Error loading dashboard data: {e}")
        print(f"[DASHBOARD ERROR] {e}")
