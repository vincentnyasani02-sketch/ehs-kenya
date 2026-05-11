from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from core.db import query, execute
from core.utils import login_required, audit_log

fleet = Blueprint('fleet', __name__)

# ════════════════════════════════════════════════
#  HELICOPTERS
# ════════════════════════════════════════════════

@fleet.route('/helicopters')
@login_required
def helicopters():
    helis = query("SELECT HD.HelicopterID,HD.HelicopterBrand,HD.HelicopterModel,HT.HeliCategory,HT.Heli_hourlyrate,L.LocationName FROM HelicopterDetails HD LEFT JOIN Helitypes HT ON HD.HelicopterCategory=HT.HeliCode LEFT JOIN Locations L ON HD.TakeoffLocation=L.LocationID ORDER BY HD.HelicopterBrand")
    helitypes = query("SELECT * FROM Helitypes ORDER BY HeliCategory")
    return render_template('helicopters.html', helis=helis, helitypes=helitypes)

@fleet.route('/helicopters/add', methods=['GET', 'POST'])
@login_required
def add_helicopter():
    helitypes = query("SELECT HeliCode,HeliCategory FROM Helitypes ORDER BY HeliCategory")
    locations = query("SELECT LocationID,LocationName FROM Locations ORDER BY LocationName")
    if request.method == 'POST':
        f = request.form
        hid = f['helicopter_id'].strip()
        if query("SELECT 1 FROM HelicopterDetails WHERE HelicopterID=:1", [hid]):
            flash('Helicopter ID already exists.', 'danger')
        else:
            execute("INSERT INTO HelicopterDetails(HelicopterID,HelicopterBrand,HelicopterModel,HelicopterCategory,TakeoffLocation)VALUES(:1,:2,:3,:4,:5)",
                    [hid, f['brand'], f['model'], f['category'], f.get('location') or None])
            audit_log('INSERT', 'HelicopterDetails', hid, f'Added helicopter {f["brand"]} {f["model"]}')
            flash('Helicopter added.', 'success')
            return redirect(url_for('fleet.helicopters'))
    return render_template('helicopter_form.html', helitypes=helitypes, locations=locations, form=request.form, mode='add')

@fleet.route('/helicopters/<hid>/edit', methods=['GET', 'POST'])
@login_required
def edit_helicopter(hid):
    heli = query("SELECT * FROM HelicopterDetails WHERE HelicopterID=:1", [hid])
    if not heli:
        flash('Helicopter not found.', 'danger')
        return redirect(url_for('fleet.helicopters'))
    helitypes = query("SELECT HeliCode,HeliCategory FROM Helitypes ORDER BY HeliCategory")
    locations = query("SELECT LocationID,LocationName FROM Locations ORDER BY LocationName")
    if request.method == 'POST':
        f = request.form
        execute("UPDATE HelicopterDetails SET HelicopterBrand=:1,HelicopterModel=:2,HelicopterCategory=:3,TakeoffLocation=:4 WHERE HelicopterID=:5",
                [f['brand'], f['model'], f['category'], f.get('location') or None, hid])
        audit_log('EDIT', 'HelicopterDetails', hid, 'Updated helicopter')
        flash('Helicopter updated.', 'success')
        return redirect(url_for('fleet.helicopters'))
    return render_template('helicopter_form.html', helitypes=helitypes, locations=locations, heli=heli[0], mode='edit')

@fleet.route('/helicopters/<hid>/delete', methods=['POST'])
@login_required
def delete_helicopter(hid):
    execute("DELETE FROM HelicopterDetails WHERE HelicopterID=:1", [hid])
    audit_log('DELETE', 'HelicopterDetails', hid, 'Deleted helicopter')
    flash('Helicopter deleted.', 'success')
    return redirect(url_for('fleet.helicopters'))

# ════════════════════════════════════════════════
#  PILOTS
# ════════════════════════════════════════════════

@fleet.route('/pilots')
@login_required
def pilots():
    pilot_list = query("SELECT PD.PilotID,PD.PilotFirstName,PD.PilotLastName,PD.Contact,PD.Email,A.AgencyName,HD.HelicopterBrand,HD.HelicopterModel,COUNT(DA.DispatchID) AS TotalDispatches FROM PilotDetails PD LEFT JOIN Agencies A ON PD.AgencyID=A.AgencyID LEFT JOIN HelicopterDetails HD ON PD.AssignedHelicopter=HD.HelicopterID LEFT JOIN DispatchAssignments DA ON PD.PilotID=DA.PilotID GROUP BY PD.PilotID,PD.PilotFirstName,PD.PilotLastName,PD.Contact,PD.Email,A.AgencyName,HD.HelicopterBrand,HD.HelicopterModel ORDER BY PD.PilotLastName")
    return render_template('pilots.html', pilots=pilot_list)

@fleet.route('/pilots/add', methods=['GET', 'POST'])
@login_required
def add_pilot():
    agencies = query("SELECT AgencyID,AgencyName FROM Agencies ORDER BY AgencyName")
    helicopters = query("SELECT HelicopterID,HelicopterBrand,HelicopterModel FROM HelicopterDetails ORDER BY HelicopterBrand")
    if request.method == 'POST':
        f = request.form
        pid = f['pilot_id'].strip()
        if query("SELECT 1 FROM PilotDetails WHERE PilotID=:1", [pid]):
            flash('Pilot ID already exists.', 'danger')
        else:
            execute("""INSERT INTO PilotDetails(PilotID,PilotFirstName,PilotLastName,ID_Number,Contact,Email,AgencyID,AssignedHelicopter)
                       VALUES(:1,:2,:3,:4,:5,:6,:7,:8)""",
                    [pid, f['first_name'], f['last_name'], int(f['id_number']),
                     f.get('contact'), f.get('email'), f.get('agency_id') or None, f.get('helicopter_id') or None])
            audit_log('INSERT', 'PilotDetails', pid, f'Added pilot {f["first_name"]} {f["last_name"]}')
            flash('Pilot added.', 'success')
            return redirect(url_for('fleet.pilots'))
    return render_template('pilot_form.html', agencies=agencies, helicopters=helicopters, form=request.form, mode='add')

@fleet.route('/pilots/<pid>')
@login_required
def view_pilot(pid):
    pilot = query("SELECT PD.*,A.AgencyName,HD.HelicopterBrand,HD.HelicopterModel FROM PilotDetails PD LEFT JOIN Agencies A ON PD.AgencyID=A.AgencyID LEFT JOIN HelicopterDetails HD ON PD.AssignedHelicopter=HD.HelicopterID WHERE PD.PilotID=:1", [pid])
    if not pilot:
        flash('Pilot not found.', 'danger')
        return redirect(url_for('fleet.pilots'))
    qualifications = query("SELECT PQ.*,HT.HeliCategory,HD.HelicopterBrand,HD.HelicopterModel FROM PilotQualifications PQ LEFT JOIN HelicopterDetails HD ON PQ.HelicopterID=HD.HelicopterID LEFT JOIN Helitypes HT ON PQ.Helicopter_Code=HT.HeliCode WHERE PQ.PilotID=:1", [pid])
    dispatch_history = query("SELECT D.DispatchID,D.Dispatchtime,D.Returntime,D.Duration,HD.HelicopterBrand,HD.HelicopterModel,EC.Brief_description,B.TotalAmount,B.PaymentStatus FROM DispatchAssignments DA JOIN Dispatch D ON DA.DispatchID=D.DispatchID LEFT JOIN HelicopterDetails HD ON DA.HelicopterID=HD.HelicopterID LEFT JOIN Emergency_Call EC ON D.EmergencyID=EC.Emergency_ID LEFT JOIN Bill B ON D.DispatchID=B.DispatchID WHERE DA.PilotID=:1 ORDER BY D.Dispatchtime DESC FETCH FIRST 10 ROWS ONLY", [pid])
    all_helis = query("SELECT HD.HelicopterID,HD.HelicopterBrand,HD.HelicopterModel,HD.HelicopterCategory FROM HelicopterDetails HD ORDER BY HD.HelicopterBrand")
    helitypes = query("SELECT HeliCode,HeliCategory FROM Helitypes ORDER BY HeliCategory")
    return render_template('pilot_detail.html', pilot=pilot[0], qualifications=qualifications, dispatch_history=dispatch_history, all_helis=all_helis, helitypes=helitypes)

@fleet.route('/pilots/<pid>/edit', methods=['GET', 'POST'])
@login_required
def edit_pilot(pid):
    pilot = query("SELECT * FROM PilotDetails WHERE PilotID=:1", [pid])
    if not pilot:
        flash('Pilot not found.', 'danger')
        return redirect(url_for('fleet.pilots'))
    agencies = query("SELECT AgencyID,AgencyName FROM Agencies ORDER BY AgencyName")
    helicopters = query("SELECT HelicopterID,HelicopterBrand,HelicopterModel FROM HelicopterDetails ORDER BY HelicopterBrand")
    if request.method == 'POST':
        f = request.form
        execute("""UPDATE PilotDetails SET PilotFirstName=:1,PilotLastName=:2,ID_Number=:3,
                   Contact=:4,Email=:5,AgencyID=:6,AssignedHelicopter=:7 WHERE PilotID=:8""",
                [f['first_name'], f['last_name'], int(f['id_number']),
                 f.get('contact'), f.get('email'), f.get('agency_id') or None,
                 f.get('helicopter_id') or None, pid])
        audit_log('EDIT', 'PilotDetails', pid, 'Updated pilot')
        flash('Pilot updated.', 'success')
        return redirect(url_for('fleet.view_pilot', pid=pid))
    return render_template('pilot_form.html', agencies=agencies, helicopters=helicopters, pilot=pilot[0], mode='edit')

@fleet.route('/pilots/<pid>/delete', methods=['POST'])
@login_required
def delete_pilot(pid):
    execute("DELETE FROM PilotQualifications WHERE PilotID=:1", [pid])
    execute("DELETE FROM PilotDetails WHERE PilotID=:1", [pid])
    audit_log('DELETE', 'PilotDetails', pid, 'Deleted pilot')
    flash('Pilot deleted.', 'success')
    return redirect(url_for('fleet.pilots'))

@fleet.route('/pilots/<pid>/qualifications/add', methods=['POST'])
@login_required
def add_qualification(pid):
    f = request.form
    heli = query("SELECT HelicopterCategory FROM HelicopterDetails WHERE HelicopterID=:1", [f['helicopter_id']])
    heli_code = heli[0]['HelicopterCategory'] if heli else ''
    existing = query("SELECT 1 FROM PilotQualifications WHERE PilotID=:1 AND HelicopterID=:2", [pid, f['helicopter_id']])
    if existing:
        flash('Pilot already qualified for this helicopter.', 'danger')
    else:
        execute("INSERT INTO PilotQualifications(PilotID,Helicopter_Code,HelicopterID)VALUES(:1,:2,:3)",
                [pid, heli_code, f['helicopter_id']])
        audit_log('INSERT', 'PilotQualifications', pid, f'Added qualification for helicopter {f["helicopter_id"]}')
        flash('Qualification added.', 'success')
    return redirect(url_for('fleet.view_pilot', pid=pid))

@fleet.route('/pilots/<pid>/qualifications/<heli_id>/delete', methods=['POST'])
@login_required
def delete_qualification(pid, heli_id):
    execute("DELETE FROM PilotQualifications WHERE PilotID=:1 AND HelicopterID=:2", [pid, heli_id])
    audit_log('DELETE', 'PilotQualifications', pid, f'Removed qualification for helicopter {heli_id}')
    flash('Qualification removed.', 'success')
    return redirect(url_for('fleet.view_pilot', pid=pid))

# ════════════════════════════════════════════════
#  AGENCIES
# ════════════════════════════════════════════════

@fleet.route('/agencies')
@login_required
def agencies():
    agency_list = query("SELECT A.AgencyID,A.AgencyName,A.Emergencycontact,A.DispatcherName,L.LocationName,COUNT(DISTINCT PD.PilotID) AS TotalPilots,COUNT(DISTINCT D.DispatchID) AS TotalDispatches FROM Agencies A LEFT JOIN Locations L ON A.AgencyHQLocation=L.LocationID LEFT JOIN PilotDetails PD ON A.AgencyID=PD.AgencyID LEFT JOIN Dispatch D ON A.AgencyID=D.AgencyID GROUP BY A.AgencyID,A.AgencyName,A.Emergencycontact,A.DispatcherName,L.LocationName ORDER BY A.AgencyName")
    return render_template('agencies.html', agencies=agency_list)

@fleet.route('/agencies/add', methods=['GET', 'POST'])
@login_required
def add_agency():
    locations = query("SELECT LocationID,LocationName FROM Locations ORDER BY LocationName")
    if request.method == 'POST':
        f = request.form
        aid = f['agency_id'].strip()
        if query("SELECT 1 FROM Agencies WHERE AgencyID=:1", [aid]):
            flash('Agency ID already exists.', 'danger')
        else:
            execute("INSERT INTO Agencies(AgencyID,AgencyName,AgencyHQLocation,Emergencycontact,DispatcherName)VALUES(:1,:2,:3,:4,:5)",
                    [aid, f['agency_name'], f.get('location') or None, f['emergency_contact'], f.get('dispatcher_name')])
            audit_log('INSERT', 'Agencies', aid, f'Added agency {f["agency_name"]}')
            flash('Agency added.', 'success')
            return redirect(url_for('fleet.agencies'))
    return render_template('agency_form.html', locations=locations, form=request.form, mode='add')

@fleet.route('/agencies/<aid>/edit', methods=['GET', 'POST'])
@login_required
def edit_agency(aid):
    agency = query("SELECT * FROM Agencies WHERE AgencyID=:1", [aid])
    if not agency:
        flash('Agency not found.', 'danger')
        return redirect(url_for('fleet.agencies'))
    locations = query("SELECT LocationID,LocationName FROM Locations ORDER BY LocationName")
    if request.method == 'POST':
        f = request.form
        execute("UPDATE Agencies SET AgencyName=:1,AgencyHQLocation=:2,Emergencycontact=:3,DispatcherName=:4 WHERE AgencyID=:5",
                [f['agency_name'], f.get('location') or None, f['emergency_contact'], f.get('dispatcher_name'), aid])
        audit_log('EDIT', 'Agencies', aid, 'Updated agency')
        flash('Agency updated.', 'success')
        return redirect(url_for('fleet.agencies'))
    return render_template('agency_form.html', locations=locations, agency=agency[0], mode='edit')

@fleet.route('/agencies/<aid>/delete', methods=['POST'])
@login_required
def delete_agency(aid):
    execute("DELETE FROM Agencies WHERE AgencyID=:1", [aid])
    audit_log('DELETE', 'Agencies', aid, 'Deleted agency')
    flash('Agency deleted.', 'success')
    return redirect(url_for('fleet.agencies'))

# ════════════════════════════════════════════════
#  FACILITIES
# ════════════════════════════════════════════════

@fleet.route('/facilities')
@login_required
def facilities():
    facility_list = query("SELECT HF.FacilityID,HF.FacilityName,HF.EmergencyContact,HF.DispatcherName,L.LocationName,COUNT(D.DispatchID) AS TotalDispatches FROM HealthFacilityDetails HF LEFT JOIN Locations L ON HF.FacilityHQLocation=L.LocationID LEFT JOIN Dispatch D ON HF.FacilityID=D.FacilityID GROUP BY HF.FacilityID,HF.FacilityName,HF.EmergencyContact,HF.DispatcherName,L.LocationName ORDER BY HF.FacilityName")
    return render_template('facilities.html', facilities=facility_list)

@fleet.route('/facilities/add', methods=['GET', 'POST'])
@login_required
def add_facility():
    locations = query("SELECT LocationID,LocationName FROM Locations ORDER BY LocationName")
    if request.method == 'POST':
        f = request.form
        fid = f['facility_id'].strip()
        if query("SELECT 1 FROM HealthFacilityDetails WHERE FacilityID=:1", [fid]):
            flash('Facility ID already exists.', 'danger')
        else:
            execute("INSERT INTO HealthFacilityDetails(FacilityID,FacilityName,FacilityHQLocation,EmergencyContact,DispatcherName)VALUES(:1,:2,:3,:4,:5)",
                    [fid, f['facility_name'], f.get('location') or None, f['emergency_contact'], f.get('dispatcher_name')])
            audit_log('INSERT', 'HealthFacilityDetails', fid, f'Added facility {f["facility_name"]}')
            flash('Facility added.', 'success')
            return redirect(url_for('fleet.facilities'))
    return render_template('facility_form.html', locations=locations, form=request.form, mode='add')

@fleet.route('/facilities/<fid>/edit', methods=['GET', 'POST'])
@login_required
def edit_facility(fid):
    fac = query("SELECT * FROM HealthFacilityDetails WHERE FacilityID=:1", [fid])
    if not fac:
        flash('Facility not found.', 'danger')
        return redirect(url_for('fleet.facilities'))
    locations = query("SELECT LocationID,LocationName FROM Locations ORDER BY LocationName")
    if request.method == 'POST':
        f = request.form
        execute("UPDATE HealthFacilityDetails SET FacilityName=:1,FacilityHQLocation=:2,EmergencyContact=:3,DispatcherName=:4 WHERE FacilityID=:5",
                [f['facility_name'], f.get('location') or None, f['emergency_contact'], f.get('dispatcher_name'), fid])
        audit_log('EDIT', 'HealthFacilityDetails', fid, 'Updated facility')
        flash('Facility updated.', 'success')
        return redirect(url_for('fleet.facilities'))
    return render_template('facility_form.html', locations=locations, facility=fac[0], mode='edit')

@fleet.route('/facilities/<fid>/delete', methods=['POST'])
@login_required
def delete_facility(fid):
    execute("DELETE FROM HealthFacilityDetails WHERE FacilityID=:1", [fid])
    audit_log('DELETE', 'HealthFacilityDetails', fid, 'Deleted facility')
    flash('Facility deleted.', 'success')
    return redirect(url_for('fleet.facilities'))

# ════════════════════════════════════════════════
#  LANDING AREAS
# ════════════════════════════════════════════════

@fleet.route('/landing-areas')
@login_required
def landing_areas():
    areas = query("SELECT LA.*,L.LocationName FROM LandingAreaDetails LA LEFT JOIN Locations L ON LA.LandingAreaLocation=L.LocationID ORDER BY LA.LandingAreaType,LA.LandingAreaName")
    return render_template('landing_areas.html', areas=areas)

@fleet.route('/landing-areas/add', methods=['GET', 'POST'])
@login_required
def add_landing_area():
    locations = query("SELECT LocationID,LocationName FROM Locations ORDER BY LocationName")
    if request.method == 'POST':
        f = request.form
        laid = f['landing_area_id'].strip()
        if query("SELECT 1 FROM LandingAreaDetails WHERE LandingAreaID=:1", [laid]):
            flash('Landing Area ID already exists.', 'danger')
        else:
            execute("INSERT INTO LandingAreaDetails(LandingAreaID,LandingAreaName,LandingAreaType,LandingAreaLocation)VALUES(:1,:2,:3,:4)",
                    [laid, f['name'], f['type'], f.get('location') or None])
            audit_log('INSERT', 'LandingAreaDetails', laid, f'Added landing area {f["name"]}')
            flash('Landing area added.', 'success')
            return redirect(url_for('fleet.landing_areas'))
    return render_template('landing_area_form.html', locations=locations, form=request.form, mode='add')

@fleet.route('/landing-areas/<laid>/edit', methods=['GET', 'POST'])
@login_required
def edit_landing_area(laid):
    area = query("SELECT * FROM LandingAreaDetails WHERE LandingAreaID=:1", [laid])
    if not area:
        flash('Landing area not found.', 'danger')
        return redirect(url_for('fleet.landing_areas'))
    locations = query("SELECT LocationID,LocationName FROM Locations ORDER BY LocationName")
    if request.method == 'POST':
        f = request.form
        execute("UPDATE LandingAreaDetails SET LandingAreaName=:1,LandingAreaType=:2,LandingAreaLocation=:3 WHERE LandingAreaID=:4",
                [f['name'], f['type'], f.get('location') or None, laid])
        audit_log('EDIT', 'LandingAreaDetails', laid, 'Updated landing area')
        flash('Landing area updated.', 'success')
        return redirect(url_for('fleet.landing_areas'))
    return render_template('landing_area_form.html', locations=locations, area=area[0], mode='edit')

@fleet.route('/landing-areas/<laid>/delete', methods=['POST'])
@login_required
def delete_landing_area(laid):
    execute("DELETE FROM LandingAreaDetails WHERE LandingAreaID=:1", [laid])
    audit_log('DELETE', 'LandingAreaDetails', laid, 'Deleted landing area')
    flash('Landing area deleted.', 'success')
    return redirect(url_for('fleet.landing_areas'))

# ════════════════════════════════════════════════
#  API
# ════════════════════════════════════════════════

@fleet.route('/api/pilot-helicopters/<pilot_id>')
@login_required
def api_pilot_helicopters(pilot_id):
    helis = query("SELECT HD.HelicopterID,HD.HelicopterBrand || ' ' || HD.HelicopterModel AS Name,HT.Heli_hourlyrate FROM PilotQualifications PQ JOIN HelicopterDetails HD ON PQ.HelicopterID=HD.HelicopterID JOIN Helitypes HT ON HD.HelicopterCategory=HT.HeliCode WHERE PQ.PilotID=:1", [pilot_id])
    result = [{'HelicopterID': h['HelicopterID'], 'Name': h['Name'], 'Heli_hourlyrate': h['Heli_hourlyrate']} for h in helis]
    return jsonify(result)
