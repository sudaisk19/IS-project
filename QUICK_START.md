# 🚀 QUICK START GUIDE

## 5-Minute Setup

### Step 1: Install Python (if not already installed)
```bash
python --version  # Should be 3.8+
```

### Step 2: Navigate to Project Directory
```bash
cd d:\projects\hms
```

### Step 3: Create Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate
```

### Step 4: Install Dependencies
```bash
pip install -r requirements.txt
```

**What gets installed:**
- `streamlit` - Web framework
- `pandas` - Data tables
- `cryptography` - Fernet encryption (BONUS)

### Step 5: Run the Application
```bash
streamlit run app.py
```

**Output:**
```
Collecting usage statistics. To deactivate, set browser.gatherUsageStats to False.
You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
  Network URL: http://192.168.x.x:8501
```

Open browser to: **http://localhost:8501**

---

## 🧪 Test the System (2 minutes)

### Test Scenario 1: Check Role-Based Access Control

**Step 1: Login as Receptionist**
- Username: `reception`
- Password: `reception123`

**Expected Result:**
- See "Receptionist Dashboard"
- Can add new patients
- See raw patient data

**Step 2: Add a Test Patient**
- Name: `John Smith`
- Contact: `555-123-4567`
- Diagnosis: `Annual checkup`
- Click "Save Patient"

**Expected Result:**
✅ Patient saved with ID 1

**Step 3: Logout**
- Click "Logout" button

### Test Scenario 2: Verify Confidentiality

**Step 1: Login as Doctor**
- Username: `doctor`
- Password: `doctor123`

**Expected Result:**
- See "Doctor Dashboard"
- See anonymized patient: `PAT_0001` (not "John Smith")
- See masked contact: `XXX-XXX-4567` (not full number)
- See diagnosis and date

**Step 2: Logout**

### Test Scenario 3: Check Audit Logs

**Step 1: Login as Admin**
- Username: `admin`
- Password: `admin123`

**Expected Result:**
- See "Admin Dashboard"
- See patient data section with raw + anonymized info
- See "Anonymization Controls" button
- See "Audit Logs" with all recent actions

**Step 2: Review Audit Trail**
You should see log entries for:
- Receptionist login
- Receptionist added patient
- Doctor login
- Doctor viewed dashboard
- Admin login
- Admin viewed dashboard

**Step 3: Download Logs**
- Click "📥 Download Logs as CSV"
- File saves as `audit_logs.csv`

**Step 4: Test Anonymization**
- Click "🔐 Run anonymization for all patients"
- See success message
- Verify patient now has pseudonym and masked contact

---

## 📊 File Locations After Setup

```
d:\projects\hms\
├── app.py                    ← Main application (run this!)
├── requirements.txt          ← Dependencies
├── README.md                 ← Full documentation
├── IMPROVEMENTS_SUMMARY.md   ← What was improved
├── QUICK_START.md           ← This file
│
├── backend/
│   ├── db.py                ← Database operations
│   ├── auth.py              ← Authentication
│   ├── privacy.py           ← Anonymization + Fernet
│   └── logs.py              ← Audit trail
│
├── ui/
│   ├── common.py            ← Shared UI components
│   ├── admin_view.py        ← Admin dashboard
│   ├── doctor_view.py       ← Doctor dashboard
│   └── receptionist_view.py ← Receptionist dashboard
│
└── data/
    └── hospital.db          ← SQLite database (auto-created)
```

---

## 🔐 Demo Credentials

| Role | Username | Password | Can Do |
|------|----------|----------|--------|
| **Admin** | `admin` | `admin123` | See all data + controls |
| **Doctor** | `doctor` | `doctor123` | See anonymized data only |
| **Receptionist** | `reception` | `reception123` | Add patients |

---

## 🎯 What Each Dashboard Shows

### Admin Dashboard
```
┌─────────────────────────────────────────┐
│       ADMIN DASHBOARD                   │
├─────────────────────────────────────────┤
│ Patients – Full View                    │
│ ├─ Raw names: "John Smith"              │
│ ├─ Raw contacts: "555-123-4567"         │
│ └─ Anonymized: "PAT_0001", "XXX..."     │
│                                         │
│ Anonymization Controls                  │
│ └─ [🔐 Run anonymization...]            │
│                                         │
│ Audit Logs (Integrity)                  │
│ ├─ ID | Username | Role | Action | ... │
│ ├─ 1  | admin   | admin| login    | ... │
│ └─ [📥 Download Logs as CSV]            │
└─────────────────────────────────────────┘
```

### Doctor Dashboard
```
┌─────────────────────────────────────────┐
│       DOCTOR DASHBOARD                  │
├─────────────────────────────────────────┤
│ Patient Records (Anonymized View)       │
│ ├─ ID | PAT_ID   | Contact      | ...  │
│ ├─ 1  | PAT_0001 | XXX-XXX-4567 | ...  │
│ └─ (CANNOT see real names!)             │
│                                         │
│ ✅ Confidentiality enforced             │
└─────────────────────────────────────────┘
```

### Receptionist Dashboard
```
┌─────────────────────────────────────────┐
│   RECEPTIONIST DASHBOARD                │
├─────────────────────────────────────────┤
│ Add New Patient                         │
│ ├─ Full Name: [____________]            │
│ ├─ Contact Number: [____________]       │
│ ├─ Diagnosis: [____________]            │
│ └─ [✅ Save Patient]                    │
│                                         │
│ Existing Patients (basic view)          │
│ ├─ ID | Name       | Contact | ...     │
│ └─ 1  | John Smith | 555-... | ...     │
└─────────────────────────────────────────┘
```

---

## 🐛 Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'streamlit'"
**Solution:**
```bash
pip install -r requirements.txt
```

### Issue: "Database is locked"
**Solution:**
Delete `data/hospital.db` and restart:
```bash
rm data/hospital.db  # or delete from File Explorer
streamlit run app.py
```

### Issue: "Port 8501 already in use"
**Solution:**
```bash
streamlit run app.py --logger.level=debug --server.port 8502
```

### Issue: Passwords not working
**Solution:**
Make sure you're using exact credentials:
- Username: `admin` (not "Admin" or "ADMIN")
- Password: `admin123` (exactly)

---

## 📚 What to Review for Assignment

### **For Understanding**
1. **Read**: `README.md` - Full system overview
2. **Read**: `IMPROVEMENTS_SUMMARY.md` - All improvements made
3. **Review**: Code comments in each file

### **For Code Review**
1. **backend/db.py** - Database schema and constraints
2. **backend/auth.py** - Authentication and RBAC
3. **backend/privacy.py** - Anonymization techniques (including Fernet bonus)
4. **backend/logs.py** - Audit trail implementation
5. **app.py** - Main application flow

### **For Features Demo**
1. **Run the tests** from "Test the System" section above
2. **Download CSV** from admin dashboard
3. **Review audit logs** to verify tracking
4. **Test all 3 roles** to see RBAC in action

---

## ✨ Key Improvements Made

| # | Improvement | Status |
|---|---|---|
| 1 | Comprehensive code comments on every file | ✅ +1,235 lines |
| 2 | Error handling (try-except blocks) | ✅ Throughout code |
| 3 | Fernet encryption for reversible anonymization | ✅ BONUS |
| 4 | CSV export for audit logs | ✅ BONUS |
| 5 | System uptime monitoring | ✅ Last loaded timestamp |
| 6 | Enhanced user feedback messages | ✅ Better UX |
| 7 | Input validation on forms | ✅ Better UX |
| 8 | Complete README documentation | ✅ 400+ lines |
| 9 | Improvements summary document | ✅ This file |

---

## 🎓 Learning Outcomes

After completing this project, you'll understand:

✅ **GDPR Compliance** - How data protection laws work in practice
✅ **CIA Triad** - Confidentiality, Integrity, Availability in action
✅ **Data Anonymization** - Multiple techniques and their trade-offs
✅ **RBAC** - Role-based access control implementation
✅ **Audit Logging** - Why logging is critical for security
✅ **Python Security** - Password hashing, encryption, validation
✅ **Streamlit Apps** - Building web interfaces with Python
✅ **Database Design** - Schema design and constraints

---

## 📞 Need Help?

### Check These Files
- `README.md` - Full documentation
- `IMPROVEMENTS_SUMMARY.md` - Detailed explanation of changes
- Code comments - Each file has extensive inline documentation

### Common Questions
**Q: How do I add more test users?**
A: Edit `backend/auth.py` → `create_default_users()` function

**Q: How do I change the database location?**
A: Edit `backend/db.py` → `DB_PATH` variable

**Q: How do I export patient data (not just logs)?**
A: Implement in `admin_view.py` → Add button to download patients as CSV

**Q: How do I add encryption to patient data?**
A: Use `backend/privacy.py` → `encrypt_data()` function

---

## ✅ Verification Checklist

Before submitting, verify:

- [ ] Application starts without errors: `streamlit run app.py`
- [ ] Can login with all 3 user roles
- [ ] Receptionist can add patients
- [ ] Doctor sees anonymized data only
- [ ] Admin sees full data + controls
- [ ] Audit logs show all actions
- [ ] CSV export works
- [ ] No database errors
- [ ] All code files have comments
- [ ] README explains system clearly

---

**You're all set! 🎉**

Start with: `streamlit run app.py`

Then test the scenarios above to verify everything works.

Good luck with your assignment!
