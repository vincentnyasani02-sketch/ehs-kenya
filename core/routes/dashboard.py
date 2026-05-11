from flask import Blueprint, render_template, session, flash, redirect, url_for
from core.db import query
from core.utils import login_required

dashboard = Blueprint('dashboard', __name__)

@dashboard.route('/dashboard')
@login_required
def dashboard_view():
    def cnt(tbl, where=''):
        r = query(f"SELECT COUNT(*) AS n FROM {tbl}" + (f" WHERE {where}" if where else ''))
        return r[0]['n'] if r else 0
    stats = {
        'total_calls':       cnt('Emergency_Call'),
        'active_dispatches': cnt('Dispatch','Returntime IS NULL'),
        'total_bills':       cnt('Bill'),
        'pending_bills':     cnt('Bill',"PaymentStatus='Pending'"),
        'total_helicopters': cnt('HelicopterDetails'),
        'total_pilots':      cnt('PilotDetails'),
        'total_agencies':    cnt('Agencies'),
        'total_facilities':  cnt('HealthFacilityDetails'),
    }
    recent_calls = query("SELECT EC.Emergency_ID,EC.Caller_name,EC.Brief_description,EC.Calltime,L.LocationName FROM Emergency_Call EC LEFT JOIN Locations L ON EC.County=L.LocationID ORDER BY EC.Calltime DESC FETCH FIRST 5 ROWS ONLY")
    bill_summary = query("SELECT PaymentStatus,COUNT(*) AS cnt,NVL(SUM(TotalAmount),0) AS total FROM Bill GROUP BY PaymentStatus")
    recent_dispatches = query("SELECT D.DispatchID,D.Dispatchtime,D.Returntime,A.AgencyName FROM Dispatch D LEFT JOIN Agencies A ON D.AgencyID=A.AgencyID ORDER BY D.Dispatchtime DESC FETCH FIRST 5 ROWS ONLY")
    return render_template('dashboard.html', stats=stats, recent_calls=recent_calls, bill_summary=bill_summary, recent_dispatches=recent_dispatches)

@dashboard.route('/reports')
@login_required
def reports():
    monthly = query("SELECT TO_CHAR(Dispatchtime,'YYYY-MM') AS Month,COUNT(*) AS Dispatches,NVL(SUM(B.TotalAmount),0) AS Revenue FROM Dispatch D LEFT JOIN Bill B ON D.DispatchID=B.DispatchID GROUP BY TO_CHAR(Dispatchtime,'YYYY-MM') ORDER BY Month DESC")
    by_county = query("SELECT L.LocationName AS County,COUNT(*) AS Emergencies FROM Emergency_Call EC LEFT JOIN Locations L ON EC.County=L.LocationID GROUP BY L.LocationName ORDER BY Emergencies DESC")
    by_heli = query("SELECT HT.HeliCategory,COUNT(DA.DispatchID) AS Dispatches,NVL(SUM(B.TotalAmount),0) AS Revenue FROM DispatchAssignments DA JOIN HelicopterDetails HD ON DA.HelicopterID=HD.HelicopterID JOIN Helitypes HT ON HD.HelicopterCategory=HT.HeliCode LEFT JOIN Bill B ON DA.DispatchID=B.DispatchID GROUP BY HT.HeliCategory ORDER BY Dispatches DESC")
    return render_template('reports.html', monthly=monthly, by_county=by_county, by_heli=by_heli)

@dashboard.route('/audit-log')
@login_required
def audit_log():
    if session.get('role_id') != 'ROL-001':
        flash('Admin only.', 'danger')
        return redirect(url_for('dashboard.dashboard_view'))
    logs = query("SELECT LogID,LogTime,Username,Action,ObjectName,RecordID,Notes FROM AuditLog ORDER BY LogTime DESC FETCH FIRST 200 ROWS ONLY")
    return render_template('audit_log.html', logs=logs)
