from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from core.db import query, execute
from core.utils import hash_password, login_required, audit_log
from core.logger import log
import hashlib, secrets

auth = Blueprint('auth', __name__)


@auth.route('/', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            error = 'Please enter both username and password'
        else:
            user_rows = query("SELECT * FROM SystemUsers WHERE Username=:1", [username])

            if not user_rows:
                error = 'Invalid username or password'
            else:
                user = user_rows[0]
                if not user.get('IsActive'):
                    error = 'Account is inactive — contact your administrator'
                else:
                    salt = user.get('PasswordSalt', '')
                    stored_hash = user.get('PasswordHash', '')
                    pwd_hash = hash_password(username, password, salt)

                    if pwd_hash != stored_hash:
                        # Increment failed attempts
                        current_fails = (user.get('FailedAttempts') or 0) + 1
                        execute("UPDATE SystemUsers SET FailedAttempts=:1 WHERE UserID=:2",
                                [current_fails, user['UserID']])
                        error = 'Invalid username or password'
                    else:
                        # Successful login
                        session['user']      = user['Username']
                        session['role_id']   = user['RoleID']
                        session['user_id']   = user['UserID']
                        session['pilot_id']  = user.get('LinkedPilotID') or ''
                        session['agency_id'] = user.get('LinkedAgencyID') or ''
                        execute(
                            "UPDATE SystemUsers SET FailedAttempts=0, LastLogin=SYSDATE WHERE UserID=:1",
                            [user['UserID']]
                        )
                        audit_log('LOGIN', 'SystemUsers', user['UserID'], f'User {username} logged in')
                        log.info(f"User {username} logged in successfully.")
                        return redirect(url_for('dashboard.dashboard_view'))

    return render_template('login.html', error=error)


@auth.route('/logout')
def logout():
    username = session.get('user', 'Unknown')
    audit_log('LOGOUT', 'SystemUsers', session.get('user_id', ''), f'User {username} logged out')
    session.clear()
    log.info(f"User {username} logged out.")
    return redirect(url_for('auth.login'))


@auth.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    uid = session.get('user_id')
    user = query("""SELECT SU.*,R.RoleName FROM SystemUsers SU
                    LEFT JOIN Roles R ON SU.RoleID=R.RoleID WHERE SU.UserID=:1""", [uid])
    if not user:
        flash('User not found.', 'danger')
        return redirect(url_for('dashboard.dashboard_view'))
    user = user[0]

    if request.method == 'POST':
        current_pwd = request.form.get('current_password', '')
        new_pwd = request.form.get('new_password', '')
        confirm_pwd = request.form.get('confirm_password', '')

        salt = user.get('PasswordSalt', '')
        stored_hash = user.get('PasswordHash', '')
        check = hashlib.sha256((salt + current_pwd).encode('utf-8')).hexdigest()

        if check != stored_hash:
            flash('Current password is incorrect.', 'danger')
        elif len(new_pwd) < 4:
            flash('New password must be at least 4 characters.', 'danger')
        elif new_pwd != confirm_pwd:
            flash('New passwords do not match.', 'danger')
        else:
            new_salt = f"SALT-{user['Username'].upper()}-{secrets.token_hex(4).upper()}"
            new_hash = hashlib.sha256((new_salt + new_pwd).encode('utf-8')).hexdigest()
            execute("UPDATE SystemUsers SET PasswordHash=:1,PasswordSalt=:2 WHERE UserID=:3",
                    [new_hash, new_salt, uid])
            audit_log('EDIT', 'SystemUsers', uid, 'Changed own password')
            flash('Password changed successfully.', 'success')
            return redirect(url_for('auth.profile'))

    return render_template('profile.html', user=user)
