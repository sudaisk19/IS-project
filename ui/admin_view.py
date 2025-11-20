# ui/admin_view.py
"""
ADMIN DASHBOARD VIEW MODULE
===========================

PURPOSE:
Provides comprehensive administration interface for Hospital Management System.
Admins have full access to:
- Raw patient data (identifiable information)
- Anonymized patient data
- Audit logs for compliance verification
- Anonymization controls

ROLES & PERMISSIONS:
- ADMIN ONLY: This view is restricted to users with role="admin"
- Full Data Access: Can see both identifiable and pseudonymized data
- System Control: Can trigger anonymization and access audit logs

KEY FEATURES:
1. Complete Patient Data View (Confidentiality + Anonymization Status)
2. Anonymization Controls (Trigger bulk anonymization)
3. Audit Log Viewer (Integrity verification & GDPR compliance)
4. Action Logging (All admin activities are recorded)

CIA TRIAD IMPLEMENTATION:
- CONFIDENTIALITY: Full data only visible to admin role
- INTEGRITY: Comprehensive audit logs track all changes
- AVAILABILITY: Logs enable forensic recovery if needed
"""

import streamlit as st
import pandas as pd

from backend.db import get_connection
from backend.logs import get_logs, log_action, export_logs_to_csv
from backend.privacy import anonymize_all_patients
from backend.db import check_database_availability, create_database_backup, restore_from_backup
import os
from ui.common import show_sidebar_navigation, show_dashboard_analytics


def render_admin_view(user):
    """
    Render the Admin Dashboard with full system controls.
    
    PURPOSE:
    - Provide administrative interface for system management
    - Display raw and anonymized patient data
    - Trigger anonymization processes
    - Review audit trails
    
    PARAMETERS:
    - user (dict): Authenticated user object
      * {"username": str, "role": "admin"}
    
    WORKFLOW:
    1. Display sidebar navigation
    2. Show selected page (dashboard, patient_list, or logs)
    3. Log this admin action
    
    SECURITY NOTE:
    - This function assumes user has already been authenticated as admin
    - Caller should verify user["role"] == "admin" before calling this
    - All admin actions are logged in audit trail
    """
    
    # Display sidebar and get selected page
    selected_page = show_sidebar_navigation(user)
    
    # --- Dashboard Page ---
    if selected_page == "dashboard":
        try:
            show_dashboard_analytics(user)
        except Exception as e:
            st.error(f"Error loading dashboard analytics: {e}")
            try:
                log_action(
                    user["username"],
                    user["role"],
                    "dashboard_error",
                    f"Failed to load dashboard: {str(e)[:100]}",
                )
            except:
                pass
        
        st.divider()
        st.markdown("### Quick Actions")
        
        # Create two columns for actions
        col1, col2 = st.columns(2)
        
        with col1:
            # Anonymization button
            if st.button("Run Anonymization for All Patients", use_container_width=True):
                try:
                    # Create backup before anonymization
                    backup = create_database_backup()
                    if backup:
                        st.info(f"Backup created: {os.path.basename(backup)}")
                    
                    anonymize_all_patients()
                    log_action(
                        user["username"],
                        user["role"],
                        "anonymize_all_patients",
                        "Admin triggered anonymization for all patients",
                    )
                    
                    # Display success message
                    st.success("Anonymization Completed Successfully!")
                    
                except Exception as e:
                    st.error(f"Anonymization failed: {e}")
                    log_action(
                        user["username"],
                        user["role"],
                        "anonymize_all_patients_failed",
                        f"Anonymization error: {str(e)[:100]}",
                    )
        
        with col2:
            # Database availability check button
            if st.button("Check Database Status", use_container_width=True):
                if check_database_availability():
                    st.success("Database is available and healthy")
                    log_action(
                        user["username"],
                        user["role"],
                        "check_database_status",
                        "Database availability check: OK",
                    )
                else:
                    st.error("Database is not available or corrupted")
                    log_action(
                        user["username"],
                        user["role"],
                        "check_database_status_failed",
                        "Database availability check: FAILED",
                    )
        
        st.divider()
        st.markdown("### System Management")
        
        # Backup and Restore section
        col3, col4 = st.columns(2)
        
        with col3:
            if st.button("Create Database Backup", use_container_width=True):
                try:
                    backup_path = create_database_backup()
                    if backup_path:
                        st.success(f"Backup created: {os.path.basename(backup_path)}")
                        log_action(
                            user["username"],
                            user["role"],
                            "create_backup",
                            f"Backup created: {backup_path}",
                        )
                    else:
                        st.warning("Backup creation failed")
                except Exception as e:
                    st.error(f"Backup failed: {e}")
                    log_action(
                        user["username"],
                        user["role"],
                        "backup_failed",
                        f"Backup error: {str(e)[:100]}",
                    )
        
        with col4:
            st.markdown("**Restore from Backup**")
            # List available backups
            backup_dir = os.path.normpath(os.path.join(
                os.path.dirname(os.path.dirname(__file__)), "data", "backups"
            ))
            
            if os.path.exists(backup_dir):
                backups = sorted(os.listdir(backup_dir), reverse=True)
                if backups:
                    selected_backup = st.selectbox(
                        "Select backup to restore",
                        backups,
                        key="backup_select"
                    )
                    
                    if st.button("Restore Selected Backup", use_container_width=True):
                        backup_path = os.path.join(backup_dir, selected_backup)
                        try:
                            if restore_from_backup(backup_path):
                                st.success(f"Restored from: {selected_backup}")
                                log_action(
                                    user["username"],
                                    user["role"],
                                    "restore_backup",
                                    f"Restored from: {selected_backup}",
                                )
                                st.rerun()
                            else:
                                st.error("Restore failed")
                                log_action(
                                    user["username"],
                                    user["role"],
                                    "restore_backup_failed",
                                    f"Failed to restore: {selected_backup}",
                                )
                        except Exception as e:
                            st.error(f"Restore error: {e}")
                            log_action(
                                user["username"],
                                user["role"],
                                "restore_backup_error",
                                f"Restore error: {str(e)[:100]}",
                            )
                else:
                    st.info("No backups available yet")
            else:
                st.info("Backup directory not created yet")
                log_action(
                    user["username"],
                    user["role"],
                    "anonymize_all_patients_failed",
                    f"Anonymization error: {str(e)[:100]}",
                )
    
    # --- Patient List Page ---
    elif selected_page == "patient_list":
        st.header("Patient Records")
        st.subheader("Full View (Identifiable + Anonymized)")
        
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(
                """
                SELECT id, name, contact, diagnosis, anonymized_name, anonymized_contact, created_at
                FROM patients;
                """
            )
            patients = cur.fetchall()
            conn.close()

            if patients:
                patients_data = [dict(p) for p in patients]
                df_patients = pd.DataFrame(patients_data)
                st.dataframe(df_patients, use_container_width=True)
                
                # Export patients as CSV
                csv_data = df_patients.to_csv(index=False)
                st.download_button(
                    label="Download Patients as CSV",
                    data=csv_data,
                    file_name="patient_records.csv",
                    mime="text/csv",
                )
                
                st.markdown(f"Showing {len(patients)} patients")
            else:
                st.markdown("No patients in the system yet.")
                
        except Exception as e:
            st.error(f"Error loading patient data: {e}")
            try:
                log_action(
                    user["username"],
                    user["role"],
                    "patient_list_error",
                    f"Failed to load patients: {str(e)[:100]}",
                )
            except:
                pass
    
    # --- Audit Logs Page ---
    elif selected_page == "logs":
        st.header("Audit Logs")
        st.write("Complete audit trail of all system activities for GDPR compliance and forensic analysis.")
        
        try:
            logs = get_logs(100)
            
            if logs:
                # Convert sqlite3.Row objects to list of dicts for better DataFrame compatibility
                logs_data = [dict(log) for log in logs]
                df_logs = pd.DataFrame(logs_data)
                st.dataframe(df_logs, use_container_width=True)
                
                # Create two columns for export buttons
                col1, col2 = st.columns(2)
                
                with col1:
                    # Export logs as CSV
                    csv_data = df_logs.to_csv(index=False)
                    st.download_button(
                        label="Download Logs as CSV",
                        data=csv_data,
                        file_name="audit_logs.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
                
                with col2:
                    # Export patients as CSV
                    try:
                        conn = get_connection()
                        cur = conn.cursor()
                        cur.execute("SELECT * FROM patients;")
                        patients = cur.fetchall()
                        conn.close()
                        
                        if patients:
                            patients_data = [dict(p) for p in patients]
                            df_patients = pd.DataFrame(patients_data)
                            csv_patients = df_patients.to_csv(index=False)
                            st.download_button(
                                label="Download Patients as CSV",
                                data=csv_patients,
                                file_name="patients.csv",
                                mime="text/csv",
                                use_container_width=True
                            )
                    except Exception as e:
                        st.warning(f"Could not export patients: {e}")
                
                st.divider()
                
                # Activity overview chart - Full width
                st.markdown("### Activity Overview")
                if "action" in df_logs.columns:
                    action_counts = df_logs["action"].value_counts()
                    # Create bar chart with custom styling - full width
                    st.bar_chart(
                        action_counts,
                        use_container_width=True,
                        color="#6eb52f"  # Theme green color
                    )
                else:
                    st.warning("Action column not found in logs")
                
                st.markdown(f"Showing {len(logs)} most recent log entries")
            else:
                st.markdown("No log entries yet.")
                
        except Exception as e:
            st.error(f"Error loading audit logs: {e}")
            try:
                log_action(
                    user["username"],
                    user["role"],
                    "logs_view_error",
                    f"Failed to load logs: {str(e)[:100]}",
                )
            except:
                pass
    
    # Log this admin dashboard view
    try:
        log_action(
            user["username"],
            user["role"],
            "view_admin_dashboard",
            f"Admin viewed {selected_page} page.",
        )
    except Exception as e:
        print(f"Could not log dashboard view: {e}")
