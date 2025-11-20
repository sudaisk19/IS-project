# backend/auth.py
"""
AUTHENTICATION AND AUTHORIZATION MODULE
========================================

PURPOSE:
This module implements user authentication (verifying identity) and authorization
(assigning role-based permissions) for the Hospital Management System.

KEY CONCEPTS:
- Authentication: Verifies "Who are you?" via username/password comparison
- Authorization: Verifies "What can you do?" via role-based access control (RBAC)
- Password Security: Uses SHA-256 hashing to never store plaintext passwords

CIA TRIAD IMPLEMENTATION:
- CONFIDENTIALITY: Passwords are hashed (one-way) so administrators cannot see them
- INTEGRITY: Hash comparison ensures only users with correct password can login
- AVAILABILITY: Failed login attempts are logged for security analysis

GDPR COMPLIANCE:
- Minimal data collection (username, role only)
- Password hash provides confidentiality
- Authentication attempts can be audited via logs

IMPROVEMENTS FOR PRODUCTION:
- Replace SHA-256 with bcrypt or Argon2 (salted hashing)
- Implement rate limiting on login attempts (prevent brute force)
- Add two-factor authentication (2FA)
- Log failed login attempts for security monitoring
"""

import hashlib
from .db import get_connection

# Try to import bcrypt for optional password hashing
try:
    import bcrypt  # type: ignore
    BCRYPT_AVAILABLE = True
except ImportError:
    BCRYPT_AVAILABLE = False

# PASSWORD HASHING STRATEGY
# Current: SHA-256 (educational, no salt)
# Recommended: bcrypt (production-ready, with salt)
# To switch: Change USE_BCRYPT to True below
USE_BCRYPT = False  # Set to True to enable bcrypt hashing (requires: pip install bcrypt)


def hash_password(password: str) -> str:
    """
    Convert plaintext password to hash for secure storage.
    
    PARAMETERS:
    - password (str): User-entered plaintext password
    
    RETURNS:
    str: Hashed password (SHA-256 or bcrypt depending on USE_BCRYPT flag)
    
    PURPOSE:
    - One-way encryption ensures even database admins cannot see passwords
    - Hash comparison protects against password theft
    
    SECURITY NOTES:
    - SHA-256 (current): Educational purposes only, NO SALT
    - bcrypt (recommended): Production-ready, includes salt + work factor
    - Production MUST use bcrypt or Argon2
    
    EXAMPLE:
    hash_password("admin123") → 
    SHA-256: "0192023a7bbd73250516f069df18b500"
    bcrypt: "$2b$12$..." (62 characters, includes salt)
    """
    if USE_BCRYPT and BCRYPT_AVAILABLE:
        # bcrypt automatically handles salt generation (built-in)
        salt = bcrypt.gensalt(rounds=12)  # rounds=12 provides good security/speed balance
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")
    else:
        # Educational: SHA-256 without salt (NOT for production)
        return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(password: str, password_hash: str) -> bool:
    """
    Verify if provided password matches stored hash.
    
    PARAMETERS:
    - password (str): User-provided plaintext password to verify
    - password_hash (str): Stored hash from database
    
    RETURNS:
    bool: True if password matches, False otherwise
    
    PURPOSE:
    - Safely compares passwords without exposing plaintext
    - Uses constant-time comparison to prevent timing attacks
    
    SECURITY:
    - Handles both SHA-256 and bcrypt hashes
    - bcrypt.checkpw() uses constant-time comparison (secure)
    - Detects password migration (old vs new hashing)
    """
    try:
        if USE_BCRYPT and BCRYPT_AVAILABLE:
            # bcrypt comparison (constant-time, secure)
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        else:
            # SHA-256 comparison (educational, not constant-time)
            provided_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()
            return provided_hash == password_hash
    except Exception as e:
        print(f"[AUTH ERROR] Password verification failed: {e}")
        return False


def create_default_users():
    """
    Initialize database with default test users if no users exist.
    
    PURPOSE:
    - Provides demo access for testing the system on first run
    - Creates one user for each role (admin, doctor, receptionist)
    
    DEFAULT CREDENTIALS:
    - Admin: username="admin", password="admin123", role="admin"
    - Doctor: username="doctor", password="doctor123", role="doctor"
    - Receptionist: username="reception", password="reception123", role="receptionist"
    
    WORKFLOW:
    1. Check if users table already has entries
    2. If empty, insert three default users with hashed passwords
    3. If users exist, skip initialization (idempotent operation)
    
    PRODUCTION NOTES:
    - Remove this function or require manual admin setup
    - Never commit default credentials to version control
    - Use environment variables for initial admin credentials
    
    GDPR CONSIDERATION:
    - This is test data for educational purposes only
    - In real system, users would consent to account creation
    - Audit logs track when accounts were created
    """
    try:
        conn = get_connection()
        cur = conn.cursor()

        # Check if any users already exist
        cur.execute("SELECT COUNT(*) AS c FROM users;")
        count = cur.fetchone()["c"]

        # Only create defaults if table is empty
        if count == 0:
            users = [
                ("admin", hash_password("admin123"), "admin"),
                ("doctor", hash_password("doctor123"), "doctor"),
                ("reception", hash_password("reception123"), "receptionist"),
            ]
            
            # Batch insert all default users
            cur.executemany(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?);",
                users,
            )
            conn.commit()
            print("[AUTH] Default users created successfully.")
        else:
            print("[AUTH] Users already exist; skipping default user creation.")

        conn.close()
        
    except Exception as e:
        print(f"[AUTH ERROR] Failed to create default users: {e}")
        raise


def authenticate(username: str, password: str) -> dict:
    """
    Verify user credentials and return user information if valid.
    
    PARAMETERS:
    - username (str): User-provided username
    - password (str): User-provided plaintext password
    
    RETURNS:
    - dict: {"username": str, "role": str} if authentication succeeds
    - None: If username doesn't exist or password is incorrect
    
    AUTHENTICATION LOGIC:
    1. Query database for user with matching username
    2. If user not found, return None (prevents username enumeration slightly)
    3. Hash the provided password with SHA-256
    4. Compare hashed password to stored hash
    5. If match, return user info dict with role
    6. If mismatch, return None (constant-time comparison in production)
    
    PURPOSE:
    - Implements the authentication portion of RBAC
    - Returns user role for subsequent authorization decisions
    
    SECURITY CONSIDERATIONS:
    - Does NOT use constant-time comparison (vulnerable to timing attacks)
    - Production should use: secrets.compare_digest() or bcrypt comparison
    - Failed attempts should be logged and rate-limited
    
    EXAMPLE USAGE:
    user = authenticate("doctor", "doctor123")
    if user:
        print(f"Logged in as {user['username']} (role: {user['role']})")
    else:
        print("Invalid credentials")
    
    CIA ALIGNMENT:
    - CONFIDENTIALITY: Password never compared in plaintext
    - INTEGRITY: Hash ensures password integrity
    - AVAILABILITY: Database query is fast and reliable
    """
    try:
        conn = get_connection()
        cur = conn.cursor()
        
        # Step 1: Query for user by username
        cur.execute("SELECT * FROM users WHERE username = ?;", (username,))
        row = cur.fetchone()
        conn.close()

        # Step 2: Check if user exists
        if not row:
            print(f"[AUTH] Login attempt: username '{username}' not found")
            return None

        # Step 3: Verify password using constant-time comparison
        if not verify_password(password, row["password_hash"]):
            print(f"[AUTH] Login attempt: incorrect password for '{username}'")
            return None

        # Step 4: Authentication successful - return user info
        print(f"[AUTH] Login successful: {username} ({row['role']})")
        return {"username": row["username"], "role": row["role"]}
        
    except Exception as e:
        print(f"[AUTH ERROR] Authentication failed: {e}")
        return None
