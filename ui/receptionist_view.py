# ui/receptionist_view.py
"""
RECEPTIONIST DASHBOARD VIEW MODULE
==================================

PURPOSE:
Provides interface for administrative staff to manage patient records.
Receptionists can add new patients and see basic details, but cannot view
sensitive anonymized data (role-based access control).

RECEPTIONIST RESPONSIBILITIES:
- Add new patient records with name, contact, and initial diagnosis
- View patient list for appointment scheduling and check-ins
- Cannot view anonymized or diagnostic details beyond basic info

DATA ACCESS:
- CAN SEE: Patient ID, name, contact, diagnosis, creation date
- CANNOT SEE: Anonymized identifiers, internal system details
- Can add new records but cannot modify existing ones

CIA TRIAD ALIGNMENT:
- CONFIDENTIALITY: Receptionists see only operational data needed for admin tasks
- INTEGRITY: All patient additions logged and timestamped
- AVAILABILITY: Fast data entry to improve patient workflow

GDPR COMPLIANCE:
- Minimal data collection (basic patient info only)
- All additions timestamped for accountability
- Audit logs track who added which records
"""

import streamlit as st
import pandas as pd

from backend.db import get_connection
from backend.logs import log_action
from backend.privacy import anonymize_name, anonymize_contact
from ui.common import show_sidebar_navigation, show_dashboard_analytics


def render_receptionist_view(user):
    """
    Render the Receptionist Dashboard for patient record management.
    
    PURPOSE:
    - Provide interface for front-desk staff to manage patient intake
    - Allow adding new patient records with basic information
    - Display patient list for daily operations
    
    PARAMETERS:
    - user (dict): Authenticated receptionist user
      * {"username": str, "role": "receptionist"}
    
    WORKFLOW:
    1. Display sidebar navigation
    2. If dashboard: Show analytics overview
    3. If patient_list: Show form to add patient and patient list
    4. Log all actions
    
    PATIENT ADDITION PROCESS:
    - User fills form with: Name, Contact, Diagnosis
    - Form validates that Name and Contact are not empty
    - Patient record is inserted into database
    - System automatically generates pseudonymous name (PAT_ID)
    - System automatically masks contact info (XXX-XXX-XXXX)
    - Success message shows patient ID for reference
    """
    
    # Display sidebar and get selected page
    selected_page = show_sidebar_navigation(user)
    
    # --- Dashboard Page ---
    if selected_page == "dashboard":
        show_dashboard_analytics(user)
    
    # --- Patient List Page (with Add Patient Form) ---
    elif selected_page == "patient_list":
        st.header("Patient Management")
        st.markdown(
            "As a receptionist, you can add new patients and see all records. "
            "Patient records are automatically anonymized for privacy protection."
        )

        # --- Form to Add New Patient ---
        st.subheader("Add New Patient")

        with st.form("add_patient_form"):
            # Input field 1: Patient full name
            name = st.text_input(
                "Full Name",
                help="Patient's legal name"
            )
            
            # Input field 2: Contact number or email
            contact = st.text_input(
                "Contact Number",
                help="Phone number or email address for follow-up"
            )
            
            # Input field 3: Initial diagnosis/reason for visit
            diagnosis = st.text_input(
                "Diagnosis / Reason for visit",
                help="Brief description of chief complaint or reason for visit"
            )
            
            # Submit button
            submitted = st.form_submit_button("Save Patient")

        # Process form submission
        if submitted:
            # Validate required fields
            if not name or not contact:
                st.error("Name and contact are required.")
            else:
                try:
                    # Step 1: Insert patient record into database
                    conn = get_connection()
                    cur = conn.cursor()
                    
                    cur.execute(
                        """
                        INSERT INTO patients (name, contact, diagnosis)
                        VALUES (?, ?, ?);
                        """,
                        (name, contact, diagnosis),
                    )
                    
                    # Get auto-generated patient ID
                    patient_id = cur.lastrowid

                    # Step 2: Generate anonymized values for privacy
                    anon_name = anonymize_name(name, patient_id)
                    anon_contact = anonymize_contact(contact)

                    # Step 3: Update patient record with anonymized data
                    cur.execute(
                        """
                        UPDATE patients
                        SET anonymized_name = ?, anonymized_contact = ?
                        WHERE id = ?;
                        """,
                        (anon_name, anon_contact, patient_id),
                    )
                    
                    conn.commit()
                    conn.close()

                    # Show success message
                    st.success(f"Patient saved with ID {patient_id}.")

                    # Log this action
                    log_action(
                        user["username"],
                        user["role"],
                        "add_patient",
                        f"Receptionist added patient {patient_id}: {name}",
                    )
                    
                except Exception as e:
                    st.error(f"Error saving patient: {e}")
                    try:
                        log_action(
                            user["username"],
                            user["role"],
                            "add_patient_error",
                            f"Failed to add patient: {str(e)[:100]}",
                        )
                    except:
                        pass
                    print(f"[RECEPTIONIST VIEW ERROR] Failed to add patient: {e}")

        # --- Display Existing Patients List ---
        st.subheader("All Patients")

        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(
                """
                SELECT id, name, contact, diagnosis, created_at
                FROM patients;
                """
            )
            patients = cur.fetchall()
            conn.close()

            if patients:
                # Convert to dataframe for display
                patients_data = [dict(p) for p in patients]
                df = pd.DataFrame(patients_data)
                
                # Mask contact numbers for receptionist view (Confidentiality)
                df['contact_masked'] = df['contact'].apply(anonymize_contact)
                # Keep original columns but show masked contact
                df = df[['id', 'name', 'contact_masked', 'diagnosis', 'created_at']]
                df.rename(columns={'contact_masked': 'contact'}, inplace=True)
                
                st.dataframe(df, use_container_width=True)
                st.markdown(f"Total patients: {len(patients)}")
            else:
                st.markdown("No patients in the system yet.")
                
        except Exception as e:
            st.error(f"Error loading patient list: {e}")
            try:
                log_action(
                    user["username"],
                    user["role"],
                    "patient_list_error",
                    f"Failed to load patient list: {str(e)[:100]}",
                )
            except:
                pass
    
    # Log dashboard view
    try:
        log_action(
            user["username"],
            user["role"],
            "view_receptionist_dashboard",
            f"Receptionist viewed {selected_page} page.",
        )
    except Exception as e:
        print(f"Could not log dashboard view: {e}")
