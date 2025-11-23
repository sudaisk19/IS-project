from .db import get_connection


def log_action(username: str, role: str, action: str, details: str = ""):
    try:
        conn = get_connection()
        cur = conn.cursor()
        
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
    try:
        conn = get_connection()
        cur = conn.cursor()
        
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
    try:
        import csv
        
        conn = get_connection()
        cur = conn.cursor()
        
        cur.execute("SELECT * FROM logs ORDER BY created_at DESC;")
        rows = cur.fetchall()
        conn.close()
        
        if not rows:
            print("[LOG] No logs to export.")
            return False
        
        with open(filename, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Username", "Role", "Action", "Details", "Timestamp"])
            for row in rows:
                writer.writerow([row["id"], row["username"], row["role"], 
                               row["action"], row["details"], row["created_at"]])
        
        print(f"[LOG] Logs exported to {filename}")
        return True
        
    except Exception as e:
        print(f"[LOG ERROR] Failed to export logs: {e}")
        return False
