from flask import Blueprint, render_template, request, flash, redirect, url_for
from core.db import query, execute
from core.utils import login_required, audit_log

billing = Blueprint('billing', __name__)

@billing.route('/billing')
@login_required
def billing_list():
    bills = query("SELECT B.BillID,B.DispatchID,B.EmergencyID,B.Amount,B.TaxAmount,B.TotalAmount,B.PayerType,B.PayerName,B.PaymentStatus,B.BillDate,B.InsurancePolicyNumber,B.PayerContact,B.EmployerID,D.Dispatchtime,D.Duration,EC.Caller_name FROM Bill B LEFT JOIN Dispatch D ON B.DispatchID=D.DispatchID LEFT JOIN Emergency_Call EC ON B.EmergencyID=EC.Emergency_ID ORDER BY B.BillDate DESC")
    return render_template('billing.html', bills=bills)

@billing.route('/billing/update/<bill_id>', methods=['POST'])
@login_required
def update_bill(bill_id):
    execute("UPDATE Bill SET PaymentStatus=:1 WHERE BillID=:2", [request.form.get('status'), bill_id])
    audit_log('EDIT', 'Bill', bill_id, f'Status → {request.form.get("status")}')
    flash('Bill updated.', 'success')
    return redirect(url_for('billing.billing_list'))

@billing.route('/billing/<bill_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_bill(bill_id):
    bill = query("SELECT * FROM Bill WHERE BillID=:1", [bill_id])
    if not bill:
        flash('Bill not found.', 'danger')
        return redirect(url_for('billing.billing_list'))
    bill = bill[0]
    if request.method == 'POST':
        f = request.form
        amount = float(f.get('amount') or 0)
        tax = round(amount * 0.16, 2)
        total = round(amount + tax, 2)
        execute("""UPDATE Bill SET Amount=:1,TaxAmount=:2,TotalAmount=:3,PayerType=:4,
                   PayerName=:5,PayerContact=:6,InsurancePolicyNumber=:7,EmployerID=:8,
                   PaymentStatus=:9 WHERE BillID=:10""",
                [amount, tax, total, f.get('payer_type'), f['payer_name'],
                 f.get('payer_contact'), f.get('policy_number'), f.get('employer_id'),
                 f.get('payment_status', 'Pending'), bill_id])
        audit_log('EDIT', 'Bill', bill_id, f'Updated bill details')
        flash('Bill updated.', 'success')
        return redirect(url_for('billing.billing_list'))
    return render_template('billing_form.html', bill=bill)

@billing.route('/billing/<bill_id>/delete', methods=['POST'])
@login_required
def delete_bill(bill_id):
    execute("DELETE FROM Bill WHERE BillID=:1", [bill_id])
    audit_log('DELETE', 'Bill', bill_id, 'Deleted bill')
    flash('Bill deleted.', 'success')
    return redirect(url_for('billing.billing_list'))
