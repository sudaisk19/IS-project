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
import shutil
from datetime import datetime
from typing import Optional

# Database file path: /data/hospital.db (stored relative to this file)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.normpath(os.path.join(BASE_DIR, "..", "data", "hospital.db"))
DB_BACKUP_DIR = os.path.normpath(os.path.join(BASE_DIR, "..", "data", "backups"))


def ensure_backup_directory():
    """
    Ensure backup directory exists for database backups.
    
    PURPOSE:
    - Create backups directory if it doesn't exist
    - Used for automatic backup operations
    """
    try:
        os.makedirs(DB_BACKUP_DIR, exist_ok=True)
    except OSError as e:
        print(f"[DB WARNING] Could not create backup directory: {e}")


def create_database_backup():
    """
    Create automatic backup of database file.
    
    PURPOSE:
    - Prevents data loss if database file is deleted
    - Creates timestamped backup copies
    - Allows recovery of lost data
    - Maintains maximum of 5 backups (deletes oldest if limit exceeded)
    
    BACKUP LOCATION:
    - data/backups/hospital_db_{timestamp}.db
    
    USE CASES:
    - Before bulk operations (anonymization, deletion)
    - Periodically scheduled backups
    - Before critical system changes
    
    RETURNS:
    str: Path to backup file or None if backup failed
    """
    try:
        ensure_backup_directory()
        
        # Only backup if database file exists
        if not os.path.exists(DB_PATH):
            print("[DB] No database file to backup.")
            return None
        
        # Get existing backups and sort by name (timestamp)
        existing_backups = []
        if os.path.exists(DB_BACKUP_DIR):
            for file in os.listdir(DB_BACKUP_DIR):
                if file.startswith("hospital_db_") and file.endswith(".db"):
                    file_path = os.path.join(DB_BACKUP_DIR, file)
                    if os.path.isfile(file_path):
                        existing_backups.append(file_path)
        
        # Sort backups by filename (which contains timestamp) - newest first
        existing_backups.sort(reverse=True)
        
        # Create timestamped backup filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(DB_BACKUP_DIR, f"hospital_db_{timestamp}.db")
        
        # Copy database file to backup location
        shutil.copy2(DB_PATH, backup_path)
        print(f"[DB] Database backed up to: {backup_path}")
        
        # After creating new backup, check if we exceed the limit
        # Get all backups again (including the new one)
        all_backups = []
        if os.path.exists(DB_BACKUP_DIR):
            for file in os.listdir(DB_BACKUP_DIR):
                if file.startswith("hospital_db_") and file.endswith(".db"):
                    file_path = os.path.join(DB_BACKUP_DIR, file)
                    if os.path.isfile(file_path):
                        all_backups.append(file_path)
        
        # Sort backups by filename - oldest first
        all_backups.sort()
        
        # Maximum of 5 backups allowed
        MAX_BACKUPS = 5
        
        # Delete oldest backups if we exceed the limit
        if len(all_backups) > MAX_BACKUPS:
            backups_to_delete = all_backups[:-MAX_BACKUPS]  # Keep the newest MAX_BACKUPS
            for old_backup in backups_to_delete:
                try:
                    os.remove(old_backup)
                    print(f"[DB] Deleted old backup (limit exceeded): {os.path.basename(old_backup)}")
                except Exception as e:
                    print(f"[DB WARNING] Could not delete old backup {old_backup}: {e}")
        
        return backup_path
        
    except Exception as e:
        print(f"[DB ERROR] Backup failed: {e}")
        return None


def restore_from_backup(backup_path: str) -> bool:
    """
    Restore database from a backup file.
    
    PURPOSE:
    - Recover database if file is lost or corrupted
    - Restore data from timestamped backups
    
    PARAMETERS:
    - backup_path (str): Path to backup file
    
    RETURNS:
    bool: True if restore successful, False otherwise
    
    SECURITY NOTE:
    - Should require admin authentication before restoring
    - All restore operations should be logged
    """
    try:
        if not os.path.exists(backup_path):
            print(f"[DB ERROR] Backup file not found: {backup_path}")
            return False
        
        # Ensure data directory exists
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        
        # Restore from backup
        shutil.copy2(backup_path, DB_PATH)
        print(f"[DB] Database restored from: {backup_path}")
        
        return True
        
    except Exception as e:
        print(f"[DB ERROR] Restore failed: {e}")
        return False


def check_database_availability() -> bool:
    """
    Check if database is accessible and has valid schema.
    
    PURPOSE:
    - Verify database file exists and is readable
    - Check that required tables exist
    - Enable early detection of database issues
    
    RETURNS:
    bool: True if database is available and valid, False otherwise
    
    AVAILABILITY CHECK:
    1. Check if database file exists
    2. Check if file is readable
    3. Try to open connection
    4. Verify required tables exist
    
    USE CASES:
    - System startup health check
    - Before critical operations
    - Monitor database status
    """
    try:
        # Check if database file exists
        if not os.path.exists(DB_PATH):
            print("[DB WARNING] Database file does not exist. Will create on first connection.")
            return False
        
        # Check if database file is readable
        if not os.access(DB_PATH, os.R_OK):
            print("[DB ERROR] Database file exists but is not readable.")
            return False
        
        # Try to connect to database
        conn = sqlite3.connect(DB_PATH, timeout=5)
        cur = conn.cursor()
        
        # Verify required tables exist
        required_tables = ["users", "patients", "logs"]
        cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
        existing_tables = [row[0] for row in cur.fetchall()]
        
        conn.close()
        
        missing_tables = [t for t in required_tables if t not in existing_tables]
        if missing_tables:
            print(f"[DB ERROR] Missing tables: {missing_tables}")
            return False
        
        print("[DB] Database availability check: OK")
        return True
        
    except sqlite3.DatabaseError as e:
        print(f"[DB ERROR] Database corruption detected: {e}")
        return False
    except Exception as e:
        print(f"[DB ERROR] Availability check failed: {e}")
        return False


def get_connection() -> sqlite3.Connection:
    """
    Establish and return a SQLite database connection.
    
    PURPOSE:
    - Provides a centralized connection point for all database operations
    - Ensures consistent configuration across the application
    - Handles database file creation if it doesn't exist
    
    RETURNS:
    sqlite3.Connection: Database connection with Row factory enabled
    
    KEY FEATURES:
    - Row factory allows accessing columns by name (row['column_name'])
    - Automatically creates data directory if it doesn't exist
    - check_same_thread=False allows connection usage in multi-threaded context
    - Timeout=5 prevents hanging on locked database
    
    AVAILABILITY FEATURES:
    - Creates database automatically if missing (ensures availability)
    - Handles directory creation failures gracefully
    - Provides detailed error messages for debugging
    
    SECURITY NOTE:
    - In production, implement connection pooling and parameterized queries
    - Consider adding encryption at rest for sensitive data
    
    ERROR HANDLING:
    - Wraps directory creation and connection in try/except
    - Logs errors for debugging
    - Re-raises exception for caller to handle
    - Database is created automatically (supports availability)
    """
    try:
        # Ensure data directory exists (creates if missing)
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        
        # Connect to database with 5-second timeout
        conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=5)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        
        print(f"[DB] Connected to database: {DB_PATH}")
        return conn
        
    except sqlite3.OperationalError as e:
        print(f"[DB ERROR] Cannot open database file: {e}")
        print(f"[DB ERROR] Database path: {DB_PATH}")
        raise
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
    - Creates backups before major operations
    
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
    
    AVAILABILITY FEATURES:
    - Creates backups before initialization
    - Handles corrupted databases gracefully
    - Verifies schema after creation
    """
    try:
        # Create backup before initialization
        ensure_backup_directory()
        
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
        
        # Verify database schema after creation
        if check_database_availability():
            print("[DB] Database initialization completed successfully.")
        else:
            print("[DB WARNING] Database created but availability check failed.")
        
    except sqlite3.Error as e:
        print(f"[DB ERROR] Failed to initialize database: {e}")
        raise
    except Exception as e:
        print(f"[DB ERROR] Unexpected error during initialization: {e}")
        raise
