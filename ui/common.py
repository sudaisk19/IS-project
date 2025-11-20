# ui/common.py
"""
COMMON UI COMPONENTS MODULE
===========================

PURPOSE:
Provides shared UI components used across all dashboard views (admin, doctor, receptionist).
Ensures consistent branding, user feedback, and legal compliance messaging.

COMPONENTS PROVIDED:
- Sidebar navigation for all views
- Header with user info and logout button
- GDPR compliance notice banner
- Footer with system status information
- Dashboard utilities for data visualization

STREAMLIT CONTEXT:
- All functions use Streamlit (st) library for UI rendering
- session_state used to manage user authentication state
- st.rerun() used to refresh UI after logout
"""

import streamlit as st
from datetime import datetime
import pandas as pd
from backend.db import get_connection


def show_header(user):
    """
    Display application header.
    
    PURPOSE:
    - Provides visual layout for dashboard content
    
    PARAMETERS:
    - user (dict): Current logged-in user
    """
    # Header is now managed by sidebar
    pass
def show_gdpr_notice():
    """
    GDPR notice removed - no longer displayed.
    """
    pass


def show_footer():
    """
    Display application footer with system status information.
    
    PURPOSE:
    - Shows current system time
    - Provides system status reference point
    - Supports availability monitoring (CIA triad)
    
    UI COMPONENTS:
    1. Horizontal rule: Visual separator
    2. Caption: "Last loaded: YYYY-MM-DD HH:MM:SS"
       - ISO format for international compatibility
       - Updated on every page load
       - Useful for debugging and audit purposes
    
    AVAILABILITY BENEFITS:
    - Users see system is responding (real-time timestamp)
    - Administrators can verify last successful data sync
    - Useful for forensic analysis in case of issues
    
    GDPR AUDIT:
    - Timestamp proves system was operational
    - Supports data processing accountability
    - Can be checked against log entries for consistency
    
    FUTURE ENHANCEMENTS (Bonus):
    - Could display database connection status
    - Could show last backup timestamp
    - Could indicate ongoing anonymization tasks
    - Could show uptime statistics
    
    EXAMPLE OUTPUT:
    ─────────────────────────────────────────
    Last loaded: 2024-11-14 14:32:15
    """
    # Visual separator (horizontal rule)
    st.write("---")
    
    # Display current timestamp
    st.caption(
        "Last loaded: "
        + datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )


def show_sidebar_navigation(user):
    """
    Display sidebar navigation with role-specific menu items.
    
    PURPOSE:
    - Provide unified navigation across all dashboard views
    - Allow users to switch between dashboard and patient list
    - Display system status and user information
    
    PARAMETERS:
    - user (dict): Current logged-in user
      * {"username": str, "role": str}
    
    NAVIGATION ITEMS:
    - Dashboard: Default view with analytics and graphs
    - Patient List: Complete patient records view
    - Audit Logs: Available for admin only
    
    RETURNS:
    - str: Selected menu item ("dashboard", "patient_list", "logs")
    
    WORKFLOW:
    1. Display user info in sidebar
    2. Display role-specific menu items
    3. Return selected page for main view to handle
    """
    with st.sidebar:
        # Hospital title at top
        st.title("Hospital Management System")
        st.divider()
        
        # Display current user info
        st.write(f"**{user['username']}**")
        st.write(f"Role: {user['role']}")
        st.divider()
        
        # Radio buttons for navigation (no label)
        # Show different menu items based on role
        if user["role"] == "admin":
            # Admin sees all options
            page = st.radio(
                "View",
                ["Dashboard", "Patient List", "Audit Logs"],
                key="page_selector",
                label_visibility="collapsed"
            )
        else:
            # Doctor and Receptionist don't see Audit Logs
            page = st.radio(
                "View",
                ["Dashboard", "Patient List"],
                key="page_selector",
                label_visibility="collapsed"
            )
        
        st.divider()
        
        # Logout button in sidebar
        if st.button("Logout", use_container_width=True, key="sidebar_logout"):
            st.session_state["user"] = None
            st.session_state["logged_in"] = False
            st.rerun()
        
        # Parse selected page
        if "Dashboard" in page:
            return "dashboard"
        elif "Patient List" in page:
            return "patient_list"
        elif "Audit Logs" in page:
            return "logs"
        
        return "dashboard"


def show_dashboard_analytics(user):
    """
    Display dashboard with data analytics and graphs.
    
    PURPOSE:
    - Show key metrics and statistics
    - Visualize patient data trends
    - Provide quick overview of system status
    
    PARAMETERS:
    - user (dict): Current logged-in user
    
    DISPLAYS:
    - Total patients count
    - Recent activities
    - Data entry trends
    - Role-specific metrics
    """
    st.markdown("## Dashboard Analytics")
    
    try:
        conn = get_connection()
        cur = conn.cursor()
        
        # Get total patient count
        cur.execute("SELECT COUNT(*) FROM patients;")
        total_patients = cur.fetchone()[0]
        
        # Get patients by diagnosis
        cur.execute(
            """
            SELECT diagnosis, COUNT(*) as count 
            FROM patients 
            GROUP BY diagnosis;
            """
        )
        diagnosis_data = cur.fetchall()
        
        # Get recent patients - Show appropriate data based on role
        if user["role"] == "doctor":
            # Doctors see anonymized names only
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
            # Admin and receptionist see real names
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
        
        # Display metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Patients", total_patients)
        
        with col2:
            st.metric("System Status", "✅ Operational")
        
        with col3:
            st.metric("Last Updated", datetime.now().strftime("%H:%M:%S"))
        
        st.divider()
        
        # Display diagnosis breakdown chart
        if diagnosis_data:
            st.markdown("### Patients by Diagnosis")
            df_diagnosis = pd.DataFrame(diagnosis_data, columns=["Diagnosis", "Count"])
            st.bar_chart(
                df_diagnosis.set_index("Diagnosis"),
                color=["#6eb52f"]
            )
        
        # Display recent patients
        if recent_patients:
            st.markdown("### Recent Patients")
            patients_data = [dict(p) for p in recent_patients]
            df_recent = pd.DataFrame(patients_data)
            st.dataframe(df_recent, use_container_width=True)
        
    except Exception as e:
        st.markdown(f"Error loading dashboard data: {e}")
        print(f"[DASHBOARD ERROR] {e}")
