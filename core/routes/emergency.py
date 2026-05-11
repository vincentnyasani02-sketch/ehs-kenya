from flask import Blueprint, render_template, request, flash, redirect, url_for
from core.db import query, execute
from core.utils import login_required, audit_log

emergency = Blueprint('emergency', __name__)

@emergency.route('/emergency-calls')
@login_required
def emergency_calls():
    calls = query("SELECT EC.Emergency_ID,EC.Caller_name,EC.Caller_number,EC.Brief_description,EC.Calltime,L.LocationName,CASE WHEN D.DispatchID IS NOT NULL THEN 'Dispatched' ELSE 'Pending' END AS DispatchStatus FROM Emergency_Call EC LEFT JOIN Locations L ON EC.County=L.LocationID LEFT JOIN Dispatch D ON EC.Emergency_ID=D.EmergencyID ORDER BY EC.Calltime DESC")
    return render_template('emergency_calls.html', calls=calls)

@emergency.route('/emergency-calls/add', methods=['GET', 'POST'])
@login_required
def add_emergency_call():
    locations = query("SELECT LocationID,LocationName FROM Locations ORDER BY LocationName")
    if request.method == 'POST':
        f = request.form
        eid = f['id'].strip()
        if query("SELECT 1 FROM Emergency_Call WHERE Emergency_ID=:1", [eid]):
            flash('Emergency ID already exists.', 'danger')
        else:
            execute("INSERT INTO Emergency_Call(Emergency_ID,Caller_name,Caller_number,Brief_description,County,Calltime)VALUES(:1,:2,:3,:4,:5,SYSDATE)",
                    [eid, f['caller_name'], f['caller_number'], f['description'], f['county']])
            audit_log('INSERT', 'Emergency_Call', eid, f'Logged emergency from {f["caller_name"]}')
            flash('Emergency logged.', 'success')
            return redirect(url_for('emergency.emergency_calls'))
    return render_template('emergency_call_form.html', locations=locations, form=request.form, mode='add')

@emergency.route('/emergency-calls/<eid>')
@login_required
def view_emergency(eid):
    call = query("SELECT EC.*,L.LocationName FROM Emergency_Call EC LEFT JOIN Locations L ON EC.County=L.LocationID WHERE EC.Emergency_ID=:1", [eid])
    if not call:
        flash('Not found.', 'danger')
        return redirect(url_for('emergency.emergency_calls'))
    dispatches = query("SELECT D.*,A.AgencyName FROM Dispatch D LEFT JOIN Agencies A ON D.AgencyID=A.AgencyID WHERE D.EmergencyID=:1", [eid])
    return render_template('emergency_detail.html', call=call[0], dispatches=dispatches)

@emergency.route('/emergency-calls/<eid>/edit', methods=['GET', 'POST'])
@login_required
def edit_emergency(eid):
    call = query("SELECT * FROM Emergency_Call WHERE Emergency_ID=:1", [eid])
    if not call:
        flash('Not found.', 'danger')
        return redirect(url_for('emergency.emergency_calls'))
    locations = query("SELECT LocationID,LocationName FROM Locations ORDER BY LocationName")
    if request.method == 'POST':
        f = request.form
        execute("UPDATE Emergency_Call SET Caller_name=:1,Caller_number=:2,Brief_description=:3,County=:4 WHERE Emergency_ID=:5",
                [f['caller_name'], f['caller_number'], f['description'], f['county'], eid])
        audit_log('EDIT', 'Emergency_Call', eid, f'Updated emergency call')
        flash('Emergency call updated.', 'success')
        return redirect(url_for('emergency.view_emergency', eid=eid))
    return render_template('emergency_call_form.html', locations=locations, call=call[0], mode='edit')

@emergency.route('/emergency-calls/<eid>/delete', methods=['POST'])
@login_required
def delete_emergency(eid):
    execute("DELETE FROM Emergency_Call WHERE Emergency_ID=:1", [eid])
    audit_log('DELETE', 'Emergency_Call', eid, 'Deleted emergency call')
    flash('Emergency call deleted.', 'success')
    return redirect(url_for('emergency.emergency_calls'))
