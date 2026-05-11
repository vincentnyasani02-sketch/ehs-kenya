import hashlib
from functools import wraps
from flask import session, redirect, url_for, flash
from core.db import execute
from core.logger import log


def hash_password(username, password, salt=None):
    """Hash password with optional salt. If salt provided, use it for verification."""
    if salt:
        return hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    else:
        return hashlib.sha256((username + password).encode('utf-8')).hexdigest()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Restrict route to administrators only (ROL-001)."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('auth.login'))
        if session.get('role_id') != 'ROL-001':
            flash('Access denied — administrator privileges required.', 'danger')
            return redirect(url_for('dashboard.dashboard_view'))
        return f(*args, **kwargs)
    return decorated


def audit_log(action, object_name, record_id=None, notes=None):
    """Insert an entry into the AuditLog table."""
    try:
        execute(
            """INSERT INTO AuditLog(LogID, LogTime, UserID, Username, Action, ObjectName, RecordID, Notes)
               VALUES((SELECT NVL(MAX(LogID),0)+1 FROM AuditLog), SYSDATE, :1, :2, :3, :4, :5, :6)""",
            [session.get('user_id', ''), session.get('user', ''), action,
             object_name, record_id or '', notes or '']
        )
    except Exception as e:
        log.error(f"Audit log failed: {e}")
