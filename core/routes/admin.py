import hashlib, secrets
from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from core.db import query, execute
from core.utils import admin_required, audit_log, hash_password

admin = Blueprint('admin', __name__)


@admin.route('/admin/users')
@admin_required
def users():
    user_list = query("""SELECT SU.UserID,SU.Username,SU.RoleID,R.RoleName,SU.IsActive,
                         SU.FailedAttempts,SU.LockedUntil,SU.LastLogin,SU.CreatedDate,
                         SU.LinkedPilotID,SU.LinkedAgencyID
                         FROM SystemUsers SU LEFT JOIN Roles R ON SU.RoleID=R.RoleID
                         ORDER BY SU.CreatedDate DESC""")
    return render_template('users.html', users=user_list)


@admin.route('/admin/users/add', methods=['GET', 'POST'])
@admin_required
def add_user():
    roles = query("SELECT RoleID,RoleName FROM Roles ORDER BY RoleID")
    pilots = query("SELECT PilotID,PilotFirstName,PilotLastName FROM PilotDetails ORDER BY PilotLastName")
    agencies = query("SELECT AgencyID,AgencyName FROM Agencies ORDER BY AgencyName")
    if request.method == 'POST':
        f = request.form
        uid = f['user_id'].strip()
        username = f['username'].strip()
        password = f['password']
        if query("SELECT 1 FROM SystemUsers WHERE UserID=:1", [uid]):
            flash('User ID already exists.', 'danger')
        elif query("SELECT 1 FROM SystemUsers WHERE Username=:1", [username]):
            flash('Username already exists.', 'danger')
        elif len(password) < 4:
            flash('Password must be at least 4 characters.', 'danger')
        else:
            salt = f"SALT-{username.upper()}-{secrets.token_hex(4).upper()}"
            pwd_hash = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
            execute("""INSERT INTO SystemUsers(UserID,Username,PasswordHash,PasswordSalt,RoleID,
                       LinkedPilotID,LinkedAgencyID,IsActive,MustChangePwd,FailedAttempts,CreatedDate,CreatedBy)
                       VALUES(:1,:2,:3,:4,:5,:6,:7,1,0,0,SYSDATE,:8)""",
                    [uid, username, pwd_hash, salt, f['role_id'],
                     f.get('linked_pilot') or None, f.get('linked_agency') or None,
                     session.get('user_id', '')])
            audit_log('INSERT', 'SystemUsers', uid, f'Created user {username}')
            flash(f'User "{username}" created successfully.', 'success')
            return redirect(url_for('admin.users'))
    return render_template('user_form.html', roles=roles, pilots=pilots, agencies=agencies, form=request.form, mode='add')


@admin.route('/admin/users/<uid>/edit', methods=['GET', 'POST'])
@admin_required
def edit_user(uid):
    user = query("SELECT * FROM SystemUsers WHERE UserID=:1", [uid])
    if not user:
        flash('User not found.', 'danger')
        return redirect(url_for('admin.users'))
    user = user[0]
    roles = query("SELECT RoleID,RoleName FROM Roles ORDER BY RoleID")
    pilots = query("SELECT PilotID,PilotFirstName,PilotLastName FROM PilotDetails ORDER BY PilotLastName")
    agencies = query("SELECT AgencyID,AgencyName FROM Agencies ORDER BY AgencyName")
    if request.method == 'POST':
        f = request.form
        execute("""UPDATE SystemUsers SET RoleID=:1,LinkedPilotID=:2,LinkedAgencyID=:3,
                   IsActive=:4 WHERE UserID=:5""",
                [f['role_id'], f.get('linked_pilot') or None, f.get('linked_agency') or None,
                 int(f.get('is_active', 0)), uid])
        # Reset password if provided
        new_pwd = f.get('new_password', '').strip()
        if new_pwd:
            salt = user.get('PasswordSalt', f"SALT-{user['Username'].upper()}-RESET")
            pwd_hash = hashlib.sha256((salt + new_pwd).encode('utf-8')).hexdigest()
            execute("UPDATE SystemUsers SET PasswordHash=:1,PasswordSalt=:2 WHERE UserID=:3",
                    [pwd_hash, salt, uid])
        audit_log('EDIT', 'SystemUsers', uid, f'Edited user {user["Username"]}')
        flash('User updated.', 'success')
        return redirect(url_for('admin.users'))
    return render_template('user_form.html', roles=roles, pilots=pilots, agencies=agencies, user=user, mode='edit')


@admin.route('/admin/users/<uid>/toggle', methods=['POST'])
@admin_required
def toggle_user(uid):
    user = query("SELECT Username,IsActive FROM SystemUsers WHERE UserID=:1", [uid])
    if user:
        new_status = 0 if user[0].get('IsActive') else 1
        execute("UPDATE SystemUsers SET IsActive=:1 WHERE UserID=:2", [new_status, uid])
        action = 'Activated' if new_status else 'Deactivated'
        audit_log('EDIT', 'SystemUsers', uid, f'{action} user {user[0]["Username"]}')
        flash(f'User {action.lower()}.', 'success')
    return redirect(url_for('admin.users'))


@admin.route('/admin/users/<uid>/unlock', methods=['POST'])
@admin_required
def unlock_user(uid):
    execute("UPDATE SystemUsers SET FailedAttempts=0,LockedUntil=NULL WHERE UserID=:1", [uid])
    audit_log('EDIT', 'SystemUsers', uid, 'Unlocked user')
    flash('User unlocked.', 'success')
    return redirect(url_for('admin.users'))
