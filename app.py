import pandas as pd

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    send_from_directory
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from werkzeug.utils import secure_filename

from datetime import datetime

import os
import pandas as pd

from config import Config
from models import db, Employee, Admin, LeaveRequest

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

# -----------------------------
# Utility Functions
# -----------------------------

def allowed_file(filename):
    return (
        "." in filename and
        filename.rsplit(".", 1)[1].lower() in
        app.config["ALLOWED_EXTENSIONS"]
    )


def create_default_admin():
    admin = Admin.query.filter_by(
        username="admin"
    ).first()

    if not admin:
        admin = Admin(
            username="admin",
            password=generate_password_hash(
                "Admin@123"
            )
        )

        db.session.add(admin)
        db.session.commit()


# -----------------------------
# Database Initialization
# -----------------------------

with app.app_context():
    db.create_all()
    create_default_admin()

# -----------------------------
# Home
# -----------------------------

@app.route("/")
def home():
    return redirect(url_for("login"))

# -----------------------------
# Employee Registration
# -----------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        employee_id = request.form["employee_id"]
        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        department = request.form["department"]
        designation = request.form["designation"]

        joining_date = datetime.strptime(
            request.form["joining_date"],
            "%Y-%m-%d"
        )

        password = request.form["password"]

        existing_emp = Employee.query.filter_by(
            employee_id=employee_id
        ).first()

        existing_email = Employee.query.filter_by(
            email=email
        ).first()

        if existing_emp:
            flash(
                "Employee ID already exists.",
                "danger"
            )
            return redirect(url_for("register"))

        if existing_email:
            flash(
                "Email already exists.",
                "danger"
            )
            return redirect(url_for("register"))

        new_employee = Employee(
            employee_id=employee_id,
            name=name,
            email=email,
            phone=phone,
            department=department,
            designation=designation,
            joining_date=joining_date,
            password=generate_password_hash(password),
            status="Pending"
        )

        db.session.add(new_employee)
        db.session.commit()

        flash(
            "Registration submitted. Wait for admin approval.",
            "success"
        )

        return redirect(url_for("login"))

    return render_template("register.html")

# -----------------------------
# Employee Login
# -----------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        employee_id = request.form["employee_id"]
        password = request.form["password"]

        employee = Employee.query.filter_by(
            employee_id=employee_id
        ).first()

        if not employee:
            flash(
                "Employee not found.",
                "danger"
            )
            return redirect(url_for("login"))

        if employee.status == "Pending":
            flash(
                "Your account is awaiting approval.",
                "warning"
            )
            return redirect(url_for("login"))

        if employee.status == "Suspended":
            flash(
                "Account suspended.",
                "danger"
            )
            return redirect(url_for("login"))

        if check_password_hash(
            employee.password,
            password
        ):
            session["employee_id"] = employee.id

            return redirect(
                url_for("employee_dashboard")
            )

        flash(
            "Invalid password.",
            "danger"
        )

    return render_template("login.html")

# -----------------------------
# Admin Login
# -----------------------------

@app.route(
    "/admin-login",
    methods=["GET", "POST"]
)
def admin_login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        admin = Admin.query.filter_by(
            username=username
        ).first()

        if admin and check_password_hash(
            admin.password,
            password
        ):

            session["admin"] = admin.username

            return redirect(
                url_for("admin_dashboard")
            )

        flash(
            "Invalid credentials.",
            "danger"
        )

    return render_template(
        "admin_login.html"
    )

# -----------------------------
# Logout
# -----------------------------

@app.route("/logout")
def logout():

    session.clear()

    flash(
        "Logged out successfully.",
        "success"
    )

    return redirect(
        url_for("login")
    )
# -----------------------------
# Employee Dashboard
# -----------------------------

@app.route("/employee/dashboard")
def employee_dashboard():

    if "employee_id" not in session:
        return redirect(url_for("login"))

    employee = Employee.query.get(
        session["employee_id"]
    )

    pending_count = LeaveRequest.query.filter_by(
        employee_id=employee.id,
        status="Pending"
    ).count()

    approved_count = LeaveRequest.query.filter_by(
        employee_id=employee.id,
        status="Approved"
    ).count()

    rejected_count = LeaveRequest.query.filter_by(
        employee_id=employee.id,
        status="Rejected"
    ).count()

    return render_template(
        "employee_dashboard.html",
        employee=employee,
        pending_count=pending_count,
        approved_count=approved_count,
        rejected_count=rejected_count
    )


# -----------------------------
# Apply Leave
# -----------------------------

@app.route(
    "/apply-leave",
    methods=["GET", "POST"]
)
def apply_leave():

    if "employee_id" not in session:
        return redirect(url_for("login"))

    employee = Employee.query.get(
        session["employee_id"]
    )

    if request.method == "POST":

        leave_type = request.form["leave_type"]

        start_date = datetime.strptime(
            request.form["start_date"],
            "%Y-%m-%d"
        )

        end_date = datetime.strptime(
            request.form["end_date"],
            "%Y-%m-%d"
        )

        reason = request.form["reason"]

        total_days = (
            end_date - start_date
        ).days + 1

        if total_days <= 0:
            flash(
                "Invalid date range.",
                "danger"
            )
            return redirect(
                url_for("apply_leave")
            )

        # Balance Validation

        balance = 0

        if leave_type == "Sick Leave":
            balance = employee.sick_leave

        elif leave_type == "Parental Leave":
            balance = employee.parental_leave

        elif leave_type == "Earned Leave":
            balance = employee.earned_leave

        elif leave_type == "Unpaid Leave":
            balance = employee.unpaid_leave

        if total_days > balance:

            flash(
                "Insufficient leave balance. Please contact admin in case of emergency.",
                "danger"
            )

            return redirect(
                url_for("apply_leave")
            )

        uploaded_file = request.files["pdf_file"]

        filename = None

        if uploaded_file:

            if not allowed_file(
                uploaded_file.filename
            ):
                flash(
                    "Only PDF files are allowed.",
                    "danger"
                )

                return redirect(
                    url_for("apply_leave")
                )

            filename = secure_filename(
                uploaded_file.filename
            )

            uploaded_file.save(
                os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    filename
                )
            )

        leave = LeaveRequest(
            employee_id=employee.id,
            leave_type=leave_type,
            start_date=start_date,
            end_date=end_date,
            total_days=total_days,
            reason=reason,
            pdf_file=filename
        )

        db.session.add(leave)
        db.session.commit()

        flash(
            "Leave request submitted successfully.",
            "success"
        )

        return redirect(
            url_for("employee_dashboard")
        )

    return render_template(
        "apply_leave.html"
    )


# -----------------------------
# Leave History
# -----------------------------

@app.route("/leave-history")
def leave_history():

    if "employee_id" not in session:
        return redirect(url_for("login"))

    employee = Employee.query.get(
        session["employee_id"]
    )

    leaves = LeaveRequest.query.filter_by(
        employee_id=employee.id
    ).order_by(
        LeaveRequest.applied_on.desc()
    ).all()

    return render_template(
        "leave_history.html",
        leaves=leaves
    )


# -----------------------------
# Admin Dashboard
# -----------------------------

@app.route("/admin/dashboard")
def admin_dashboard():

    if "admin" not in session:
        return redirect(
            url_for("admin_login")
        )

    total_employees = Employee.query.count()

    pending_employees = Employee.query.filter_by(
        status="Pending"
    ).count()

    pending_leaves = LeaveRequest.query.filter_by(
        status="Pending"
    ).count()

    approved_leaves = LeaveRequest.query.filter_by(
        status="Approved"
    ).count()

    rejected_leaves = LeaveRequest.query.filter_by(
        status="Rejected"
    ).count()

    return render_template(
        "admin_dashboard.html",
        total_employees=total_employees,
        pending_employees=pending_employees,
        pending_leaves=pending_leaves,
        approved_leaves=approved_leaves,
        rejected_leaves=rejected_leaves
    )


# -----------------------------
# Pending Registrations
# -----------------------------

@app.route("/admin/pending-employees")
def pending_employees():

    if "admin" not in session:
        return redirect(
            url_for("admin_login")
        )

    employees = Employee.query.filter_by(
        status="Pending"
    ).all()

    return render_template(
        "pending_registrations.html",
        employees=employees
    )


# -----------------------------
# Approve Employee
# -----------------------------

@app.route(
    "/admin/approve-employee/<int:id>"
)
def approve_employee(id):

    if "admin" not in session:
        return redirect(
            url_for("admin_login")
        )

    employee = Employee.query.get_or_404(
        id
    )

    employee.status = "Active"

    db.session.commit()

    flash(
        "Employee approved successfully.",
        "success"
    )

    return redirect(
        url_for("pending_employees")
    )

# -----------------------------
# View Leave Requests
# -----------------------------

@app.route("/admin/leave-requests")
def admin_leave_requests():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    requests = LeaveRequest.query.order_by(
        LeaveRequest.applied_on.desc()
    ).all()

    return render_template(
        "manage_employees.html",
        requests=requests
    )


# -----------------------------
# Approve Leave
# -----------------------------

@app.route("/admin/approve-leave/<int:id>")
def approve_leave(id):

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    leave = LeaveRequest.query.get_or_404(id)

    if leave.status != "Pending":

        flash(
            "Request already processed.",
            "warning"
        )

        return redirect(
            url_for("admin_leave_requests")
        )

    employee = Employee.query.get(
        leave.employee_id
    )

    if leave.leave_type == "Sick Leave":
        employee.sick_leave -= leave.total_days

    elif leave.leave_type == "Parental Leave":
        employee.parental_leave -= leave.total_days

    elif leave.leave_type == "Earned Leave":
        employee.earned_leave -= leave.total_days

    elif leave.leave_type == "Unpaid Leave":
        employee.unpaid_leave -= leave.total_days

    leave.status = "Approved"

    leave.admin_comment = "Approved by Admin"

    db.session.commit()

    flash(
        "Leave Approved Successfully",
        "success"
    )

    return redirect(
        url_for("admin_leave_requests")
    )


# -----------------------------
# Reject Leave
# -----------------------------

@app.route("/admin/reject-leave/<int:id>")
def reject_leave(id):

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    leave = LeaveRequest.query.get_or_404(id)

    leave.status = "Rejected"

    leave.admin_comment = "Rejected by Admin"

    db.session.commit()

    flash(
        "Leave Rejected",
        "danger"
    )

    return redirect(
        url_for("admin_leave_requests")
    )
@app.route("/uploads/<filename>")
def uploaded_file(filename):

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename
    )
# -----------------------------
# Export Leave Records
# -----------------------------

@app.route("/export-csv")
def export_csv():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    leaves = LeaveRequest.query.all()

    data = []

    for leave in leaves:

        data.append({

            "Employee ID": leave.employee.employee_id,
            "Employee Name": leave.employee.name,
            "Leave Type": leave.leave_type,
            "Days": leave.total_days,
            "Status": leave.status,
            "Applied On": leave.applied_on

        })

    df = pd.DataFrame(data)

    file_name = "leave_records.csv"

    df.to_csv(file_name, index=False)

    return send_from_directory(
        ".",
        file_name,
        as_attachment=True
    )
# -----------------------------
# Manage Employees
# -----------------------------
@app.route("/admin/employees")
def manage_employees_page():

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    search = request.args.get("search")

    if search:

        employees = Employee.query.filter(
            Employee.employee_id.contains(search)
        ).all()

    else:

        employees = Employee.query.order_by(
            Employee.employee_id
        ).all()

    return render_template(
        "manage_employees.html",
        employees=employees
    )
# -----------------------------
# Edit Employee
# -----------------------------

@app.route(
    "/admin/edit-employee/<int:id>",
    methods=["GET", "POST"]
)
def edit_employee(id):

    if "admin" not in session:
        return redirect(url_for("admin_login"))

    employee = Employee.query.get_or_404(id)

    if request.method == "POST":

        employee.name = request.form["name"]
        employee.email = request.form["email"]
        employee.phone = request.form["phone"]
        employee.department = request.form["department"]
        employee.designation = request.form["designation"]
        employee.status = request.form["status"]

        db.session.commit()

        flash(
            "Employee updated successfully.",
            "success"
        )

        return redirect(
            url_for("manage_employees_page")
        )

    return render_template(
        "edit_employee.html",
        employee=employee
    )
if __name__ == "__main__":
   app.run(debug=True)