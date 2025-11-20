# ui/doctor_view.py
"""
DOCTOR DASHBOARD VIEW MODULE
============================

PURPOSE:
Provides clinical interface for doctors to access anonymized patient data.
Implements role-based access control (RBAC) to restrict doctor visibility.

KEY PRINCIPLES:
- CONFIDENTIALITY: Doctors ONLY see anonymized identifiers (not real names/contacts)
- CLINICAL FOCUS: Can access diagnosis and medical data for patient care
- GDPR COMPLIANCE: Implements data minimization principle
- AUDIT TRAIL: All doctor actions are logged

ANONYMIZATION FOR DOCTORS:
- Real Name → Pseudonym (e.g., "John Smith" → "PAT_0001")
- Contact → Masked (e.g., "555-123-4567" → "XXX-XXX-4567")
- Diagnosis → Unchanged (clinical data needed for care)
- Timestamps → Visible (for medical record purposes)

CIA TRIAD IMPLEMENTATION:
- CONFIDENTIALITY: Identifiable info hidden from clinical staff
- INTEGRITY: All doctor views logged with timestamp
- AVAILABILITY: Fast query performance for clinical decision-making

GDPR ARTICLE 5 COMPLIANCE:
- Data Minimization: Doctors see only necessary data
- Purpose Limitation: Data restricted to clinical care
- Storage Limitation: Enables erasure while keeping clinical records
"""

import streamlit as st
import pandas as pd

from backend.db import get_connection
from backend.logs import log_action
from ui.common import show_sidebar_navigation, show_dashboard_analytics


def render_doctor_view(user):
    """
    Render the Doctor Dashboard with anonymized patient data.
    
    PURPOSE:
    - Provide clinical interface for medical staff
    - Display pseudonymized patient information
    - Support clinical decision-making without privacy compromise
    
    PARAMETERS:
    - user (dict): Authenticated doctor user
      * {"username": str, "role": "doctor"}
    
    SECURITY:
    - Doctor cannot see real names or contact information
    - All access attempts are logged with timestamp
    - Role-based access control ensures this function only shows anonymized data
    
    WORKFLOW:
    1. Display sidebar navigation
    2. Show selected page (dashboard or patient_list)
    3. Log all doctor actions
    
    ROLE RESTRICTION:
    - This view should only be called if user["role"] == "doctor"
    - Caller must enforce this restriction before calling render_doctor_view()
    """
    
    # Display sidebar and get selected page
    selected_page = show_sidebar_navigation(user)
    
    # --- Dashboard Page ---
    if selected_page == "dashboard":
        show_dashboard_analytics(user)
    
    # --- Patient List Page ---
    elif selected_page == "patient_list":
        st.header("Patient Records")
        st.markdown(
            "You are viewing anonymized patient data only. "
            "Real names and contacts are masked for privacy protection."
        )

        try:
            # Retrieve anonymized patient data from database
            conn = get_connection()
            cur = conn.cursor()
            
            # IMPORTANT: Query ONLY anonymized columns
            cur.execute(
                """
                SELECT id, anonymized_name, anonymized_contact, diagnosis, created_at
                FROM patients;
                """
            )
            patients = cur.fetchall()
            conn.close()

            if patients:
                patients_data = [dict(p) for p in patients]
                df = pd.DataFrame(patients_data)
                st.dataframe(df, use_container_width=True)
                st.markdown(f"Viewing {len(patients)} patient records (anonymized)")
            else:
                st.markdown("No patients in the system yet.")
                
        except Exception as e:
            st.error(f"Error loading patient data: {e}")
            try:
                log_action(
                    user["username"],
                    user["role"],
                    "patient_list_error",
                    f"Failed to load anonymized patients: {str(e)[:100]}",
                )
            except:
                pass
            print(f"[DOCTOR VIEW ERROR] Failed to load patients: {e}")
    
    # --- Log this doctor dashboard view ---
    try:
        log_action(
            user["username"],
            user["role"],
            "view_doctor_dashboard",
            f"Doctor viewed {selected_page} page.",
        )
    except Exception as e:
        print(f"Could not log dashboard view: {e}")
