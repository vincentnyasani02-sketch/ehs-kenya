import oracledb
import hashlib

conn = oracledb.connect(user='system', password='viin2026', dsn='localhost:1521/XEPDB1')
cur = conn.cursor()

# Insert admin role
try:
    cur.execute("INSERT INTO Roles(RoleID, RoleName, Description) VALUES(:1, :2, :3)",
                {'1': 'ROL-001', '2': 'Administrator', '3': 'Full system access'})
    print("Inserted role: ROL-001 (Administrator)")
except Exception as e:
    print(f"Role insert skipped: {e}")

# Insert dispatcher role
try:
    cur.execute("INSERT INTO Roles(RoleID, RoleName, Description) VALUES(:1, :2, :3)",
                {'1': 'ROL-002', '2': 'Dispatcher', '3': 'Dispatch operations'})
    print("Inserted role: ROL-002 (Dispatcher)")
except Exception as e:
    print(f"Role insert skipped: {e}")

# Create admin user with password 'test123'
username = 'admin'
password = 'test123'
salt = f"SALT-{username.upper()}-TEST"
pwd_hash = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()

try:
    cur.execute("""INSERT INTO SystemUsers(UserID, Username, PasswordHash, PasswordSalt, 
                   RoleID, IsActive, MustChangePwd, FailedAttempts, CreatedDate, CreatedBy) 
                   VALUES(:1, :2, :3, :4, :5, :6, :7, :8, SYSDATE, :9)""",
                {'1': 'USR-001', '2': username, '3': pwd_hash, '4': salt,
                 '5': 'ROL-001', '6': 1, '7': 0, '8': 0, '9': 'SYSTEM'})
    print(f"Created user: {username} / {password} (Administrator)")
except Exception as e:
    print(f"User insert error: {e}")

conn.commit()
conn.close()
print("\nDone! You can now login with admin / test123")
