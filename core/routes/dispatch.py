from flask import Blueprint, render_template, request, flash, redirect, url_for
from core.db import query, execute
from core.utils import login_required, audit_log

dispatch = Blueprint('dispatch', __name__)

@dispatch.route('/dispatch')
@login_required
def dispatch_list():
    dispatches = query("SELECT D.DispatchID,D.Dispatchtime,D.Returntime,D.Duration,D.Dispatcher_name,A.AgencyName,HF.FacilityName,EC.Caller_name,EC.Brief_description,PD.PilotFirstName,PD.PilotLastName,HD.HelicopterBrand,HD.HelicopterModel,B.Amount,B.TotalAmount,B.PaymentStatus FROM Dispatch D LEFT JOIN Agencies A ON D.AgencyID=A.AgencyID LEFT JOIN HealthFacilityDetails HF ON D.FacilityID=HF.FacilityID LEFT JOIN Emergency_Call EC ON D.EmergencyID=EC.Emergency_ID LEFT JOIN DispatchAssignments DA ON D.DispatchID=DA.DispatchID LEFT JOIN PilotDetails PD ON DA.PilotID=PD.PilotID LEFT JOIN HelicopterDetails HD ON DA.HelicopterID=HD.HelicopterID LEFT JOIN Bill B ON D.DispatchID=B.DispatchID ORDER BY D.Dispatchtime DESC")
    return render_template('dispatch.html', dispatches=dispatches)

@dispatch.route('/dispatch/add', methods=['GET', 'POST'])
@login_required
def add_dispatch():
    agencies = query("SELECT AgencyID,AgencyName FROM Agencies ORDER BY AgencyName")
    facilities = query("SELECT FacilityID,FacilityName FROM HealthFacilityDetails ORDER BY FacilityName")
    emergencies = query("SELECT EC.Emergency_ID,EC.Caller_name FROM Emergency_Call EC WHERE EC.Emergency_ID NOT IN(SELECT EmergencyID FROM Dispatch WHERE EmergencyID IS NOT NULL) ORDER BY EC.Calltime DESC")
    helicopters = query("SELECT HD.HelicopterID,HD.HelicopterBrand,HD.HelicopterModel,HT.HeliCategory,HT.Heli_hourlyrate FROM HelicopterDetails HD LEFT JOIN Helitypes HT ON HD.HelicopterCategory=HT.HeliCode ORDER BY HD.HelicopterBrand")
    pilots = query("SELECT PilotID,PilotFirstName,PilotLastName,AgencyID FROM PilotDetails ORDER BY PilotLastName")
    
    if request.method == 'POST':
        f = request.form
        did = f['dispatch_id'].strip()
        qual = query("SELECT 1 FROM PilotQualifications WHERE PilotID=:1 AND HelicopterID=:2", [f['pilot_id'], f['helicopter_id']])
        if not qual:
            flash('Pilot NOT qualified for this helicopter!', 'danger')
            return render_template('dispatch_form.html', agencies=agencies, facilities=facilities, emergencies=emergencies, helicopters=helicopters, pilots=pilots, form=f)
        ok = execute("INSERT INTO Dispatch(DispatchID,AgencyID,FacilityID,Dispatcher_name,Dispatchtime,EmergencyID,Returntime)VALUES(:1,:2,:3,:4,SYSDATE,:5,:6)",
                     [did, f['agency_id'], f['facility_id'], f['dispatcher_name'], f['emergency_id'], f.get('return_time') or None])
        if ok:
            execute("INSERT INTO DispatchAssignments(DispatchID,HelicopterID,PilotID,PilotAcceptance)VALUES(:1,:2,:3,:4)",
                    [did, f['helicopter_id'], f['pilot_id'], int(f.get('pilot_acceptance', 0))])
            if f.get('payer_type') and f.get('payer_name'):
                execute("INSERT INTO Bill(BillID,DispatchID,EmergencyID,PayerType,PayerName,InsurancePolicyNumber,PaymentStatus,BillDate)VALUES(:1,:2,:3,:4,:5,:6,:7,SYSDATE)",
                        ['BIL-'+did[4:], did, f['emergency_id'], f['payer_type'], f['payer_name'], f.get('policy_number') or None, 'Pending'])
            audit_log('INSERT', 'Dispatch', did, 'Created dispatch')
            flash('Dispatch created!', 'success')
            return redirect(url_for('dispatch.dispatch_list'))
        else:
            flash('Error — check Dispatch ID is unique.', 'danger')
    return render_template('dispatch_form.html', agencies=agencies, facilities=facilities, emergencies=emergencies, helicopters=helicopters, pilots=pilots, form={})

@dispatch.route('/dispatch/<did>/edit', methods=['GET', 'POST'])
@login_required
def edit_dispatch(did):
    d = query("SELECT * FROM Dispatch WHERE DispatchID=:1", [did])
    if not d:
        flash('Dispatch not found.', 'danger')
        return redirect(url_for('dispatch.dispatch_list'))
    d = d[0]
    agencies = query("SELECT AgencyID,AgencyName FROM Agencies ORDER BY AgencyName")
    facilities = query("SELECT FacilityID,FacilityName FROM HealthFacilityDetails ORDER BY FacilityName")
    if request.method == 'POST':
        f = request.form
        execute("UPDATE Dispatch SET AgencyID=:1,FacilityID=:2,Dispatcher_name=:3,Returntime=:4 WHERE DispatchID=:5",
                [f['agency_id'], f['facility_id'], f['dispatcher_name'], f.get('return_time') or None, did])
        audit_log('EDIT', 'Dispatch', did, 'Updated dispatch')
        flash('Dispatch updated.', 'success')
        return redirect(url_for('dispatch.dispatch_list'))
    return render_template('dispatch_edit_form.html', d=d, agencies=agencies, facilities=facilities)

@dispatch.route('/dispatch/<did>/complete', methods=['POST'])
@login_required
def complete_dispatch(did):
    execute("UPDATE Dispatch SET Returntime=SYSDATE WHERE DispatchID=:1", [did])
    audit_log('EDIT', 'Dispatch', did, 'Completed dispatch')
    flash('Dispatch completed. Bill calculated.', 'success')
    return redirect(url_for('dispatch.dispatch_list'))

@dispatch.route('/dispatch/<did>/delete', methods=['POST'])
@login_required
def delete_dispatch(did):
    execute("DELETE FROM Bill WHERE DispatchID=:1", [did])
    execute("DELETE FROM DispatchAssignments WHERE DispatchID=:1", [did])
    execute("DELETE FROM Dispatch WHERE DispatchID=:1", [did])
    audit_log('DELETE', 'Dispatch', did, 'Deleted dispatch and related records')
    flash('Dispatch deleted.', 'success')
    return redirect(url_for('dispatch.dispatch_list'))
