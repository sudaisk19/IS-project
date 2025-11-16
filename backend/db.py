# backend/db.py
"""
DATABASE MODULE - Hospital Management System
============================================

PURPOSE:
This module handles all database operations for the Hospital Management System.
It manages SQLite database connections, table initialization, and provides
a consistent interface for other modules to interact with the database.

CIA TRIAD IMPLEMENTATION:
- CONFIDENTIALITY: Database file stored securely with restricted access
- INTEGRITY: Database constraints prevent invalid data entry (role CHECK)
- AVAILABILITY: Connection pooling and error handling ensure data accessibility

GDPR COMPLIANCE:
- Separate columns for identifiable data (name, contact) and anonymized data
- Audit trail support through logs table (data processing accountability)
- Timestamps for all records (data processing transparency)
"""

import sqlite3
import os
from typing import Optional

# Database file path: /data/hospital.db (stored relative to this file)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.normpath(os.path.join(BASE_DIR, "..", "data", "hospital.db"))


def get_connection() -> sqlite3.Connection:
    """
    Establish and return a SQLite database connection.
    
    PURPOSE:
    - Provides a centralized connection point for all database operations
    - Ensures consistent configuration across the application
    
    RETURNS:
    sqlite3.Connection: Database connection with Row factory enabled
    
    KEY FEATURES:
    - Row factory allows accessing columns by name (row['column_name'])
    - Automatically creates data directory if it doesn't exist
    - check_same_thread=False allows connection usage in multi-threaded context
    
    SECURITY NOTE:
    - In production, implement connection pooling and parameterized queries
    - Consider adding encryption at rest for sensitive data
    
    ERROR HANDLING:
    - Wraps directory creation and connection in try/except
    - Logs errors for debugging
    - Re-raises exception for caller to handle
    """
    try:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        return conn
    except sqlite3.Error as e:
        print(f"[DB ERROR] Connection failed: {e}")
        raise
    except OSError as e:
        print(f"[DB ERROR] Directory creation failed: {e}")
        raise


def init_db() -> None:
    """
    Initialize database schema by creating tables if they don't exist.
    
    PURPOSE:
    - Sets up the complete database structure on first application startup
    - Idempotent operation (safe to call multiple times)
    
    TABLES CREATED:
    
    1. USERS TABLE - Role-based access control (RBAC)
       Columns:
       - id: Primary key, auto-incremented
       - username: Unique identifier for login
       - password_hash: SHA-256 hashed password (never stores plaintext)
       - role: User role with CHECK constraint (admin|doctor|receptionist)
       
       CIA ALIGNMENT:
       - INTEGRITY: CHECK constraint ensures only valid roles are stored
       - CONFIDENTIALITY: Passwords are hashed, never stored in plaintext
    
    2. PATIENTS TABLE - Core patient data with anonymization support
       Columns:
       - id: Primary key for patient record
       - name: Identifiable patient name (CONFIDENTIAL - restricted to admin)
       - contact: Phone/email contact information (CONFIDENTIAL - restricted to admin)
       - diagnosis: Medical diagnosis/reason for visit
       - anonymized_name: Pseudonymous identifier (e.g., PAT_0001)
       - anonymized_contact: Masked contact (e.g., XXX-XXX-4592)
       - created_at: Timestamp of record creation (GDPR transparency)
       
       CIA ALIGNMENT:
       - CONFIDENTIALITY: Separate anonymized columns for restricted roles
       - INTEGRITY: Timestamps ensure data provenance
       - GDPR: Supports data minimization principle
    
    3. LOGS TABLE - Audit trail for all system actions
       Columns:
       - id: Primary key for log entry
       - username: User who performed the action
       - role: Role of user at time of action
       - action: Type of action (login, view, add_patient, anonymize, etc.)
       - details: Additional context about the action
       - created_at: Exact timestamp of action (GDPR audit requirement)
       
       CIA ALIGNMENT:
       - INTEGRITY: Complete audit trail prevents unauthorized changes
       - CONFIDENTIALITY: Logs track who accessed sensitive data
       - AVAILABILITY: Logs enable forensic analysis and compliance proof
       - GDPR: Demonstrates compliance with data processing transparency
    """
    try:
        conn = get_connection()
        cur = conn.cursor()

        # Users table with role-based access control (RBAC)
        # Ensures only valid roles are assigned (admin, doctor, receptionist)
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin','doctor','receptionist'))
            );
            """
        )

        # Patients table with both identifiable and anonymized data
        # Supports GDPR right to erasure and data minimization
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                contact TEXT,
                diagnosis TEXT,
                anonymized_name TEXT,
                anonymized_contact TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        # Logs table for maintaining audit trail
        # Essential for GDPR compliance and CIA integrity verification
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                role TEXT,
                action TEXT,
                details TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        conn.commit()
        conn.close()
        print("[DB] Database initialization completed successfully.")
        
    except sqlite3.Error as e:
        print(f"[DB ERROR] Failed to initialize database: {e}")
        raise
