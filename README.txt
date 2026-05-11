================================================================
  Emergency Helicopter Services Kenya — Flask Web App
  Setup & Installation Guide
================================================================

FOLDER STRUCTURE REQUIRED:
  EHS_Web/
  ├── app.py
  ├── requirements.txt
  └── templates/
      ├── base.html
      ├── login.html
      ├── dashboard.html
      ├── emergency_calls.html
      ├── emergency_call_form.html
      ├── emergency_detail.html
      ├── dispatch.html
      ├── dispatch_form.html
      ├── billing.html
      ├── helicopters.html
      ├── pilots.html
      ├── pilot_detail.html
      ├── agencies.html
      ├── facilities.html
      ├── landing_areas.html
      ├── reports.html
      └── audit_log.html

================================================================
STEP 1 — SPLIT all_templates.html INTO SEPARATE FILES
================================================================
The file all_templates.html contains all templates separated
by comments like:
  <!-- emergency_calls.html -->
  <!-- dispatch.html -->
  etc.

Split each section into its own file in the templates/ folder.
Each section starts with {% extends 'base.html' %} and the
comment tells you the filename.

================================================================
STEP 2 — INSTALL PYTHON REQUIREMENTS
================================================================
Open a terminal in the EHS_Web folder:

  pip install -r requirements.txt

================================================================
STEP 3 — UPDATE DATABASE CONNECTION
================================================================
Open app.py and update DB_CONFIG at the top:

  DB_CONFIG = {
      'server':   'localhost\\SQLEXPRESS01',   ← your server name
      'database': 'EmergencyHelicopterServices',
      'driver':   'ODBC Driver 17 for SQL Server',
      'trusted_connection': 'yes',             ← Windows auth
  }

For SQL Server auth instead:
  Remove 'trusted_connection' line and add:
      'username': 'your_username',
      'password': 'your_password',

================================================================
STEP 4 — RUN THE APP
================================================================
  python app.py

Then open your browser at:
  http://127.0.0.1:5000

================================================================
LOGIN CREDENTIALS
================================================================
Use any username/password from your SystemUsers table.
Default admin: username=admin, password=TempPass@123

The login checks SystemUsers.PasswordHash using SHA-256 of
(username + password). If you have not set passwords via
the Access frontend yet, temporarily change the login route
in app.py to check the old USERS table:

  rows = query("SELECT * FROM USERS WHERE Username=? AND User_password=?",
               [username, password])

================================================================
ALL FEATURES INCLUDED
================================================================
✓ Login with SHA-256 hash verification
✓ Dashboard with live stats
✓ Emergency Calls — log, view, track dispatch status
✓ Dispatch — create with pilot qualification check, complete
✓ Billing — view all bills, update payment status
✓ Helicopters — fleet list with rates
✓ Pilots — directory with dispatch history per pilot
✓ Agencies — with pilot and dispatch counts
✓ Facilities — with dispatch counts
✓ Landing Areas
✓ Reports — monthly revenue, by county, by helicopter type
✓ Audit Log — admin only
✓ AJAX — when selecting a pilot, helicopter combo filters to
           only qualified aircraft for that pilot
================================================================
