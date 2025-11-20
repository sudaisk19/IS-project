# app.py
"""
HOSPITAL MANAGEMENT SYSTEM - Main Application
==============================================

PURPOSE:
Streamlit-based Hospital Management Dashboard implementing:
1. Role-Based Access Control (RBAC) for confidentiality
2. Data Anonymization/Pseudonymization for privacy
3. Comprehensive Audit Logging for integrity
4. CIA Triad security principles
5. GDPR compliance framework

SYSTEM ARCHITECTURE:

┌─────────────────────────────────────────┐
│   STREAMLIT FRONTEND (app.py)           │
├─────────────────────────────────────────┤
│   • Login Page (Authentication)         │
│   • Role-Based Dashboard Routing        │
│   • Session State Management            │
│   • UI Components (header, footer)      │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│   BACKEND MODULES                       │
├─────────────────────────────────────────┤
│   • auth.py (Authentication/RBAC)       │
│   • db.py (Database Operations)         │
│   • privacy.py (Anonymization)          │
│   • logs.py (Audit Trail)               │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│   ROLE-SPECIFIC VIEWS                   │
├─────────────────────────────────────────┤
│   • admin_view.py (Full Access)         │
│   • doctor_view.py (Anonymized Data)    │
│   • receptionist_view.py (Data Entry)   │
└─────────────────────────────────────────┘

AUTHENTICATION WORKFLOW:
1. User enters credentials on login page
2. authenticate() verifies username/password
3. User role determined from database
4. Session state stores {"username", "role"}
5. Appropriate dashboard loaded based on role

DATA FLOW FOR CONFIDENTIALITY:
Receptionist adds patient:
├─ Name, Contact stored in database
├─ Automatically anonymized (PAT_ID, XXX-XXX-4567)
├─ Logged in audit trail
└─ Receptionist sees raw data, Doctor sees anonymized only

CIA TRIAD IMPLEMENTATION:
- CONFIDENTIALITY: Role-based access, data masking, anonymization
- INTEGRITY: Database constraints, audit logs, role validation
- AVAILABILITY: Error handling, fast queries, reliable database

GDPR COMPLIANCE FEATURES:
- Data Minimization: Role-based access limits data exposure
- Purpose Limitation: Audit logs show intended use
- Storage Limitation: Anonymization enables record deletion
- Integrity & Confidentiality: Encryption and validation
- Accountability: Complete audit trail of all actions
- Transparency: Users informed of data handling practices
"""

import streamlit as st
from backend.db import init_db, check_database_availability, create_database_backup
from backend.auth import create_default_users, authenticate
from backend.logs import log_action
from ui.common import show_header, show_footer
from ui.admin_view import render_admin_view
from ui.doctor_view import render_doctor_view
from ui.receptionist_view import render_receptionist_view


# === CUSTOM CSS STYLING ===
# Override Streamlit's default blue highlight colors to match green theme
st.markdown(
    """
    <style>
        /* Highlighted text selection color - change from blue to green */
        ::selection {
            background-color: #6eb52f;
            color: white;
        }
        
        /* Input field focus color */
        ::-webkit-scrollbar-thumb:hover {
            background: #6eb52f;
        }
        
        /* Active link color */
        a {
            color: #6eb52f;
        }
        
        a:hover {
            color: #5a9024;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# === STREAMLIT PAGE CONFIGURATION ===
# Configure page title, icon, and layout for better UX
st.set_page_config(
    page_title="Hospital Management System",
    page_icon="H",
    layout="wide",
    initial_sidebar_state="expanded",
)


# === APPLICATION INITIALIZATION ===
def initialize_app():
    """
    Initialize application on first run with availability checks.
    
    PURPOSE:
    - Set up database schema
    - Create default test users
    - Verify database availability
    - Create backup before critical operations
    - Called once per session on app startup
    
    OPERATIONS:
    1. check_database_availability(): Verify DB exists and is valid
    2. init_db(): Create tables if they don't exist
    3. create_default_users(): Add test credentials
    4. create_database_backup(): Create automatic backup
    
    AVAILABILITY HANDLING:
    - Checks database before operations
    - Creates backups for data protection
    - Handles missing/corrupted databases gracefully
    - Provides detailed error messages
    """
    try:
        # Step 1: Check if database exists and is valid
        db_available = check_database_availability()
        
        # Step 2: Initialize database schema
        init_db()
        
        # Step 3: Create default users
        create_default_users()
        
        # Step 4: Create backup for data protection
        backup_path = create_database_backup()
        
        if db_available and backup_path:
            print("[APP] Application initialized with backup protection.")
        elif db_available:
            print("[APP] Application initialized (backup not created).")
        else:
            print("[APP] Application initialized with new database created.")
            
    except Exception as e:
        st.error(f"Failed to initialize application: {e}")
        print(f"[APP ERROR] Initialization failed: {e}")
        st.warning(
            "Database initialization failed. "
            "Please check permissions and ensure the data directory is writable."
        )


# === SESSION STATE MANAGEMENT ===
# Streamlit session_state persists across reruns within same user session
if "user" not in st.session_state:
    st.session_state["user"] = None


# === LOGIN PAGE ===
def render_login_page():
    """
    Display login page for user authentication.
    
    PURPOSE:
    - Collect user credentials (username, password)
    - Authenticate user against database
    - Redirect to appropriate dashboard based on role
    
    WORKFLOW:
    1. Display login form with username/password fields
    2. User submits credentials
    3. authenticate() function validates against database
    4. If valid: session_state["user"] = {"username", "role"}
    5. If invalid: Show error, remain on login page
    6. st.rerun() to refresh with user data
    
    SECURITY:
    - Passwords never stored in plain text (SHA-256 hashing)
    - Failed attempts logged for security monitoring
    - Session state cleared on logout
    
    GDPR:
    - Minimal data collected (username only)
    - Authentication attempts can be audited
    - User can logout at any time
    """
    
    # Center login form on page
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.title("Hospital Management System")
        st.subheader("Login")

        # Username input field
        username = st.text_input(
            "Username",
            help="Enter your username (e.g., 'admin', 'doctor', 'reception')"
        )

        # Password input field (masked)
        password = st.text_input(
            "Password",
            type="password",
            help="Enter your password"
        )

        # Login button
        if st.button("Login", use_container_width=True):
            # Strip whitespace from inputs
            username_clean = username.strip()
            password_clean = password.strip()
            
            if not username_clean or not password_clean:
                st.error("Please enter both username and password.")
            else:
                try:
                    # Attempt authentication with cleaned inputs
                    user = authenticate(username_clean, password_clean)
                    
                    if user:
                        # Authentication successful
                        st.session_state["user"] = user
                        
                        # Log successful login
                        log_action(
                            user["username"],
                            user["role"],
                            "login",
                            "User successfully authenticated",
                        )
                        
                        st.success(f"Welcome, {user['username']}!")
                        
                        # Rerun to show appropriate dashboard
                        st.rerun()
                    else:
                        # Authentication failed
                        st.error("Invalid username or password.")
                        
                        # Log failed attempt (security monitoring)
                        try:
                            log_action(
                                username_clean,
                                "unknown",
                                "failed_login",
                                "Failed authentication attempt",
                            )
                        except:
                            pass  # Don't fail if logging fails
                            
                except Exception as e:
                    st.error(f"Login error: {e}")
                    print(f"[LOGIN ERROR] Authentication failed: {e}")

        # Footer
        show_footer()


# === MAIN APPLICATION ===
def render_dashboard():
    """
    Display role-based dashboard after authentication.
    
    PURPOSE:
    - Route to appropriate view based on user role
    - Implement role-based access control (RBAC)
    - Display common UI components (header, footer)
    
    RBAC ROUTING:
    - "admin" → render_admin_view(): Full data access + system controls
    - "doctor" → render_doctor_view(): Anonymized data only
    - "receptionist" → render_receptionist_view(): Data entry interface
    
    ROLE ENFORCEMENT:
    - Each view checks user["role"] before displaying sensitive data
    - Role-restricted SQL queries ensure database-level protection
    - All view access is logged in audit trail
    """
    
    # Show header with user info and logout button
    user = st.session_state["user"]
    show_header(user)

    # Route to appropriate dashboard based on role
    try:
        if user["role"] == "admin":
            # Admin dashboard: Full data access + system controls
            render_admin_view(user)
            
        elif user["role"] == "doctor":
            # Doctor dashboard: Anonymized patient data only
            render_doctor_view(user)
            
        elif user["role"] == "receptionist":
            # Receptionist dashboard: Patient data entry
            render_receptionist_view(user)
            
        else:
            # Should not reach here if authentication worked
            st.error(f"Unknown role: {user['role']}")
            
    except Exception as e:
        st.error(f"Error loading dashboard: {e}")
        print(f"[DASHBOARD ERROR] Failed to render dashboard: {e}")

    # Show footer with system status
    show_footer()


# === MAIN APPLICATION ENTRY POINT ===
def main():
    """
    Main application entry point.
    
    WORKFLOW:
    1. Initialize application (database, default users)
    2. Check if user is logged in (session_state["user"])
    3. If logged in: Display dashboard
    4. If not logged in: Display login page
    
    This simple check determines which view the user sees.
    """
    
    # Initialize database and default users on first run
    initialize_app()

    # Route based on authentication status
    if st.session_state["user"] is None:
        # User not logged in: Show login page
        render_login_page()
    else:
        # User logged in: Show appropriate dashboard
        render_dashboard()


# === STREAMLIT ENTRY POINT ===
# This runs when the script starts
if __name__ == "__main__":
    main()
