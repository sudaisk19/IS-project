# backend/logs.py
"""
LOGGING & AUDIT TRAIL MODULE
============================

PURPOSE:
This module maintains a complete audit trail of all user actions in the system.
Essential for GDPR compliance, security monitoring, and system integrity verification.

KEY FUNCTIONS:
- log_action(): Records when users perform actions (login, view, add, anonymize)
- get_logs(): Retrieves audit logs for admin review and forensic analysis

CIA TRIAD ROLE:
- INTEGRITY: Complete audit trail ensures changes can be tracked and verified
- CONFIDENTIALITY: Logs track WHO accessed WHAT data and WHEN (access control audit)
- AVAILABILITY: Forensic analysis enables recovery from security incidents

GDPR COMPLIANCE:
- Article 5: Ensures accountability through data processing logs
- Article 32: Demonstrates security measures through comprehensive audit trail
- Right to Know: Users can request logs showing who accessed their data
- Data Breach Response: Logs help identify scope and nature of incidents
"""

from .db import get_connection


def log_action(username: str, role: str, action: str, details: str = ""):
    """
    Record a user action in the audit log.
    
    PURPOSE:
    - Creates immutable record of every significant system action
    - Enables forensic analysis and compliance verification
    - Tracks data access patterns for security monitoring
    
    PARAMETERS:
    - username (str): User who performed the action
    - role (str): User's role at time of action (admin|doctor|receptionist)
    - action (str): Type of action performed
      * "login" - User authentication
      * "logout" - Session termination
      * "view_admin_dashboard" - Admin viewed full patient data
      * "view_doctor_dashboard" - Doctor accessed anonymized data
      * "view_receptionist_dashboard" - Receptionist viewed patients
      * "add_patient" - Receptionist added new patient record
      * "anonymize_all_patients" - Admin triggered bulk anonymization
      * "export_logs" - Admin exported audit trail
    - details (str): Optional context about the action
      * Example: "Added patient ID 42"
      * Example: "Accessed patient records for clinic visit #123"
    
    DATABASE OPERATION:
    - Inserts row into logs table with:
      * username, role, action, details (provided parameters)
      * created_at (automatic timestamp: CURRENT_TIMESTAMP)
    
    GDPR COMPLIANCE:
    - Timestamp proves when data was accessed
    - Role stored ensures compliance verification ("who could see what")
    - Details provide context for legitimate purpose verification
    
    AVAILABILITY CONSIDERATION:
    - Should complete quickly to not impact user experience
    - Database insert is lightweight operation
    - In production with high volume, consider async logging queue
    
    EXAMPLE USAGE:
    log_action(
        username="doctor",
        role="doctor",
        action="view_doctor_dashboard",
        details="Viewed anonymized patient data"
    )
    # Creates log entry:
    # id: 5
    # username: "doctor"
    # role: "doctor"
    # action: "view_doctor_dashboard"
    # details: "Viewed anonymized patient data"
    # created_at: "2024-11-14 14:32:15.123456"
    """
    try:
        conn = get_connection()
        cur = conn.cursor()
        
        # Insert log entry with automatic timestamp
        cur.execute(
            """
            INSERT INTO logs (username, role, action, details)
            VALUES (?, ?, ?, ?);
            """,
            (username, role, action, details),
        )
        
        conn.commit()
        conn.close()
        print(f"[LOG] Action logged: {username} ({role}) - {action}")
        
    except Exception as e:
        print(f"[LOG ERROR] Failed to log action: {e}")


def get_logs(limit: int = 100):
    """
    Retrieve most recent audit log entries.
    
    PURPOSE:
    - Provides admin with ability to review user activities
    - Enables compliance verification and security monitoring
    - Supports forensic analysis in case of security incidents
    
    PARAMETERS:
    - limit (int): Maximum number of log entries to return (default: 100)
      * Prevents loading entire log table in memory
      * Can be adjusted based on storage capacity and UI performance
    
    RETURNS:
    list[sqlite3.Row]: List of log entries, ordered newest first
    
    EACH LOG ENTRY CONTAINS:
    - id: Unique log entry identifier
    - username: User who performed action
    - role: User's role at time of action
    - action: Type of action
    - details: Additional context
    - created_at: ISO timestamp of action
    
    QUERY OPTIMIZATION:
    - ORDER BY created_at DESC: Newest logs first (typical admin use case)
    - LIMIT ?: Prevents loading excessive data
    - Index on created_at recommended in production for fast sorting
    
    AVAILABILITY NOTE:
    - Should complete quickly even with large log tables
    - Consider pagination for UI showing 100+ entries
    - Archive old logs to separate table for long-term retention
    
    GDPR DATA RETENTION:
    - Logs should retain for ~90 days (adjust per institutional policy)
    - After retention period, delete automatically or archive offline
    - Provide mechanism for users to request their data from logs
    
    EXAMPLE USAGE:
    logs = get_logs(50)  # Get 50 most recent entries
    
    # Returns:
    # [
    #   Row(id=100, username="admin", role="admin", action="anonymize_all_patients", ...),
    #   Row(id=99, username="doctor", role="doctor", action="view_doctor_dashboard", ...),
    #   Row(id=98, username="receptionist", role="receptionist", action="add_patient", ...),
    # ]
    """
    try:
        conn = get_connection()
        cur = conn.cursor()
        
        # Query logs ordered by most recent first, limited by parameter
        cur.execute(
            """
            SELECT * FROM logs
            ORDER BY created_at DESC
            LIMIT ?;
            """,
            (limit,),
        )
        
        rows = cur.fetchall()
        conn.close()
        
        print(f"[LOG] Retrieved {len(rows)} log entries.")
        return rows
        
    except Exception as e:
        print(f"[LOG ERROR] Failed to retrieve logs: {e}")
        return []


def export_logs_to_csv(filename: str = "audit_logs.csv") -> bool:
    """
    Export audit logs to CSV file for admin review and compliance reporting.
    
    PURPOSE:
    - Provides data export capability (GDPR data portability)
    - Enables offline analysis and compliance documentation
    - Creates backup of audit trail
    
    PARAMETERS:
    - filename (str): Output CSV filename
    
    RETURNS:
    bool: True if export successful, False otherwise
    
    BONUS FEATURE:
    - Supports data retention and compliance reporting
    - Useful for creating PDF audit reports
    - Enables data analysis for security trends
    """
    try:
        import csv
        
        conn = get_connection()
        cur = conn.cursor()
        
        # Get all logs
        cur.execute("SELECT * FROM logs ORDER BY created_at DESC;")
        rows = cur.fetchall()
        conn.close()
        
        if not rows:
            print("[LOG] No logs to export.")
            return False
        
        # Write to CSV
        with open(filename, "w", newline="") as f:
            writer = csv.writer(f)
            # Write header
            writer.writerow(["ID", "Username", "Role", "Action", "Details", "Timestamp"])
            # Write data rows
            for row in rows:
                writer.writerow([row["id"], row["username"], row["role"], 
                               row["action"], row["details"], row["created_at"]])
        
        print(f"[LOG] Logs exported to {filename}")
        return True
        
    except Exception as e:
        print(f"[LOG ERROR] Failed to export logs: {e}")
        return False
