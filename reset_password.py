#!/usr/bin/env python3
"""
Reset/Create test user for EHS Kenya system (Oracle version)
"""

import oracledb
import hashlib

ORACLE_CONFIG = {
    'host':    'localhost',
    'port':    1521,
    'service': 'XEPDB1',
    'user':    'ehs_user',
    'password': 'ehs_password',
}

def get_db():
    cfg = ORACLE_CONFIG
    dsn = f"{cfg['host']}:{cfg['port']}/{cfg['service']}"
    return oracledb.connect(user=cfg['user'], password=cfg['password'], dsn=dsn)

def reset_user_password(username, new_password):
    """Reset a user's password"""
    try:
        conn = get_db()
        cur = conn.cursor()
        
        # Generate a simple salt for this user
        salt = f"SALT-{username.upper()}-TEST"
        # Hash password with salt
        pwd_hash = hashlib.sha256((salt + new_password).encode('utf-8')).hexdigest()
        
        # Update the user
        cur.execute(
            "UPDATE SystemUsers SET PasswordHash=:1, PasswordSalt=:2 WHERE Username=:3",
            {'1': pwd_hash, '2': salt, '3': username}
        )
        conn.commit()
        conn.close()
        
        print(f"SUCCESS: Password reset for user '{username}'")
        print(f"New password: {new_password}")
        return True
    except Exception as e:
        print(f"ERROR: {str(e)}")
        return False

# Test credentials
print("\nEHS Kenya - Password Reset Tool")
print("="*50)
print("\nAvailable test users:")
print("  - admin (Administrator)")
print("  - dispatcher.knh (Dispatcher)")
print("  - pilot.mwangi (Pilot)")
print("  - mgr.amref (Manager)")
print("\n" + "="*50)

username = input("\nEnter username to reset: ").strip()
new_password = input("Enter new password (default: 'test123'): ").strip() or "test123"

if reset_user_password(username, new_password):
    print(f"\nYou can now login with:")
    print(f"  Username: {username}")
    print(f"  Password: {new_password}")
else:
    print("\nPassword reset failed!")
