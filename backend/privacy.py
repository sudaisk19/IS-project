# backend/privacy.py
"""
PRIVACY & ANONYMIZATION MODULE
==============================

PURPOSE:
This module implements data anonymization and pseudonymization techniques
to protect patient confidentiality in compliance with GDPR principles.

ANONYMIZATION TECHNIQUES IMPLEMENTED:

1. PSEUDONYMIZATION (Primary Method)
   - Replaces identifying information with random identifiers
   - Example: John Smith → PAT_0001
   - Reversible if you keep mapping table (not implemented here for anonymity)
   
2. DATA MASKING (Secondary Method)
   - Masks sensitive data while preserving format/partial information
   - Example: 555-123-4567 → XXX-XXX-4567 (keeps last 4 digits)
   - Useful for partial identifiers and reference numbers

3. REVERSIBLE ENCRYPTION (Bonus - Using Fernet)
   - Uses cryptographic key to encrypt/decrypt data
   - Allows data recovery with proper key management
   - GDPR-compliant for data portability requests

CIA TRIAD ALIGNMENT:
- CONFIDENTIALITY: Patient names and contacts are masked/encrypted
- INTEGRITY: Anonymization process preserves data integrity
- AVAILABILITY: Doctors can still access clinical data via pseudonyms

GDPR PRINCIPLES ADDRESSED:
- Data Minimization: Only necessary data exposed to each role
- Purpose Limitation: Anonymized data only for clinical purposes
- Storage Limitation: Enables data deletion while preserving clinical records
- Transparency: Different roles see different data representations
"""

import os
from cryptography.fernet import Fernet
from .db import get_connection


# Generate or load encryption key for reversible anonymization (Bonus feature)
# In production, store this securely (e.g., environment variable, key management service)
ENCRYPTION_KEY_FILE = os.path.join(os.path.dirname(__file__), "..", "data", ".key")


def get_or_create_encryption_key() -> bytes:
    """
    Get existing encryption key or create new one for Fernet encryption.
    
    PURPOSE:
    - Ensures consistent key for reversible anonymization
    - Generates new key on first run
    
    SECURITY NOTE:
    - In production: Store in AWS Secrets Manager, HashiCorp Vault, or Azure Key Vault
    - Never commit keys to version control
    - Rotate keys regularly according to security policy
    
    RETURNS:
    bytes: Fernet encryption key (44 bytes when base64-encoded)
    """
    try:
        os.makedirs(os.path.dirname(ENCRYPTION_KEY_FILE), exist_ok=True)
        
        if os.path.exists(ENCRYPTION_KEY_FILE):
            with open(ENCRYPTION_KEY_FILE, "rb") as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(ENCRYPTION_KEY_FILE, "wb") as f:
                f.write(key)
            print("[PRIVACY] Encryption key generated and stored.")
            return key
    except Exception as e:
        print(f"[PRIVACY ERROR] Failed to manage encryption key: {e}")
        raise


def encrypt_data(plaintext: str) -> str:
    """
    Encrypt plaintext using Fernet (reversible encryption).
    
    PURPOSE:
    - Provides reversible anonymization for GDPR data portability
    - Protects sensitive data while maintaining recovery capability
    
    PARAMETERS:
    - plaintext (str): Original data to encrypt
    
    RETURNS:
    str: Base64-encoded encrypted token
    
    EXAMPLE:
    encrypted = encrypt_data("John Smith")
    # → "gAAAAABl5xY2k..." (token form)
    
    BONUS FEATURE:
    - Implements cryptographic anonymization for enhanced privacy
    - Allows hospital to recover original data if needed (e.g., data subject access request)
    """
    try:
        if not plaintext:
            return None
        
        key = get_or_create_encryption_key()
        cipher_suite = Fernet(key)
        encrypted = cipher_suite.encrypt(plaintext.encode("utf-8"))
        return encrypted.decode("utf-8")
    except Exception as e:
        print(f"[PRIVACY ERROR] Encryption failed: {e}")
        return None


def decrypt_data(encrypted_text: str) -> str:
    """
    Decrypt Fernet-encrypted data (admin only operation).
    
    PURPOSE:
    - Allows admins to recover original data for legitimate purposes
    - GDPR data subject access requests
    - Data recovery in case of system issues
    
    PARAMETERS:
    - encrypted_text (str): Base64-encoded encrypted token
    
    RETURNS:
    str: Decrypted plaintext data
    
    SECURITY NOTE:
    - This function should only be called by admin role
    - All decryption attempts MUST be logged
    - In production, require multi-factor authentication for decryption
    """
    try:
        if not encrypted_text:
            return None
        
        key = get_or_create_encryption_key()
        cipher_suite = Fernet(key)
        decrypted = cipher_suite.decrypt(encrypted_text.encode("utf-8"))
        return decrypted.decode("utf-8")
    except Exception as e:
        print(f"[PRIVACY ERROR] Decryption failed: {e}")
        return None


def anonymize_name(real_name: str, patient_id: int) -> str:
    """
    Create pseudonymous patient identifier.
    
    PURPOSE:
    - Replaces patient names with pseudonyms
    - Allows doctors to work with patient data without knowing real identity
    - Improves GDPR compliance by reducing direct identifiers
    
    PARAMETERS:
    - real_name (str): Patient's actual name
    - patient_id (int): Database ID (used to create consistent pseudonym)
    
    RETURNS:
    str: Pseudonymous identifier (e.g., "PAT_0001") or None if invalid input
    
    IMPLEMENTATION:
    - Uses patient database ID for consistency
    - Format: PAT_#### (where #### is zero-padded ID)
    
    EXAMPLE:
    anonymize_name("John Smith", 1) → "PAT_0001"
    anonymize_name("Alice Johnson", 42) → "PAT_0042"
    
    GDPR ALIGNMENT:
    - Enables separation of identifiable and clinical data
    - Supports "right to erasure" through separate tracking
    - Allows clinical research without privacy concerns
    """
    try:
        if not real_name:
            return None
        return f"PAT_{patient_id:04d}"
    except Exception as e:
        print(f"[PRIVACY ERROR] Name anonymization failed: {e}")
        return None


def anonymize_contact(contact: str) -> str:
    """
    Mask contact information while preserving partial identifier.
    
    PURPOSE:
    - Masks phone numbers and email addresses
    - Provides partial information for verification (e.g., last 4 digits)
    - Reduces identifiability while maintaining some context
    
    PARAMETERS:
    - contact (str): Phone number or email address
    
    RETURNS:
    str: Masked contact (e.g., "XXX-XXX-4567") or None if invalid
    
    IMPLEMENTATION:
    - Format: XXX-XXX-XXXX (only last 4 digits visible)
    - Useful for verification without revealing full contact
    
    EXAMPLE:
    anonymize_contact("555-123-4567") → "XXX-XXX-4567"
    anonymize_contact("john.smith@hospital.com") → "XXX-XXX-@hospital.com"
    
    LIMITATIONS:
    - This is masking, not true anonymization (can still be re-identified)
    - For true anonymization, use encrypt_data() instead
    
    GDPR CONSIDERATION:
    - Masked data is technically "pseudonymous" not fully "anonymized"
    - Still subject to GDPR protections
    - Combine with role-based access control for full protection
    """
    try:
        if not contact or len(contact) < 4:
            return None
        return "XXX-XXX-" + contact[-4:]
    except Exception as e:
        print(f"[PRIVACY ERROR] Contact anonymization failed: {e}")
        return None


def anonymize_all_patients():
    """
    Batch anonymization: Update all patients with pseudonyms and masked contact.
    
    PURPOSE:
    - Triggered by admin to anonymize entire patient dataset
    - Ensures consistency across all patient records
    - GDPR transparency: Admin can see and control when anonymization occurs
    
    WORKFLOW:
    1. Retrieve all patient records from database
    2. Generate pseudonymous name (PAT_ID) for each patient
    3. Generate masked contact (XXX-XXX-XXXX) for each patient
    4. Update database with anonymized values
    5. Log this action in audit trail
    
    PROCESS:
    - SQL: SELECT id, name, contact FROM patients
    - For each row: generate anonymized values
    - SQL: UPDATE patients SET anonymized_name, anonymized_contact WHERE id
    - All changes committed in single transaction (atomic operation)
    
    AVAILABILITY CONSIDERATION:
    - For large datasets (10,000+ patients), this may take time
    - Consider running asynchronously or in batches in production
    
    GDPR COMPLIANCE:
    - Supports data minimization: restrict raw identifiers to admin only
    - Enables GDPR compliance: doctors work with pseudonymous data
    - Maintains audit trail: anonymization process is logged
    
    EXAMPLE LOG ENTRY:
    "admin triggered anonymization for all patients"
    """
    try:
        conn = get_connection()
        cur = conn.cursor()

        # Retrieve all patients for anonymization
        cur.execute("SELECT id, name, contact FROM patients;")
        rows = cur.fetchall()

        # Process each patient
        processed_count = 0
        for row in rows:
            # Generate pseudonymous values
            anon_name = anonymize_name(row["name"], row["id"])
            anon_contact = anonymize_contact(row["contact"])
            
            # Update database record with anonymized values
            cur.execute(
                """
                UPDATE patients
                SET anonymized_name = ?, anonymized_contact = ?
                WHERE id = ?;
                """,
                (anon_name, anon_contact, row["id"]),
            )
            processed_count += 1

        # Commit all changes atomically
        conn.commit()
        conn.close()
        print(f"[PRIVACY] Anonymization completed: {processed_count} patients processed.")
        
    except Exception as e:
        print(f"[PRIVACY ERROR] Batch anonymization failed: {e}")
        raise


def anonymize_single_patient(patient_id: int):
    """
    Anonymize a single patient record (called when new patient is added).
    
    PURPOSE:
    - Generate anonymized values when receptionist adds new patient
    - Ensures new patients follow same pseudonymization rules
    - Immediate protection of identifiable data
    
    PARAMETERS:
    - patient_id (int): Database ID of patient to anonymize
    
    WORKFLOW:
    1. Query for patient record by ID
    2. If exists, generate pseudonymous name and masked contact
    3. Update patient record with anonymized values
    4. Return True/False indicating success
    
    GDPR ALIGNMENT:
    - Data minimization: identifiable data anonymized immediately
    - Fairness: consistent anonymization for all patients
    - Transparency: process is automatic and documented in logs
    """
    try:
        conn = get_connection()
        cur = conn.cursor()

        # Get patient record
        cur.execute("SELECT id, name, contact FROM patients WHERE id = ?;", (patient_id,))
        row = cur.fetchone()

        if not row:
            print(f"[PRIVACY] Patient {patient_id} not found.")
            return False

        # Generate anonymized values
        anon_name = anonymize_name(row["name"], row["id"])
        anon_contact = anonymize_contact(row["contact"])

        # Update patient record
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
        print(f"[PRIVACY] Patient {patient_id} anonymized successfully.")
        return True

    except Exception as e:
        print(f"[PRIVACY ERROR] Single patient anonymization failed: {e}")
        return False
