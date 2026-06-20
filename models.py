from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Employee(db.Model):
    __tablename__ = "employees"

    id = db.Column(db.Integer, primary_key=True)

    employee_id = db.Column(db.String(20), unique=True, nullable=False)

    name = db.Column(db.String(100), nullable=False)

    email = db.Column(db.String(120), unique=True, nullable=False)

    phone = db.Column(db.String(15), nullable=False)

    department = db.Column(db.String(50), nullable=False)

    designation = db.Column(db.String(100), nullable=False)

    joining_date = db.Column(db.Date, nullable=False)

    password = db.Column(db.String(255), nullable=False)

    status = db.Column(
        db.String(20),
        default="Pending"
    )

    sick_leave = db.Column(db.Integer, default=10)

    parental_leave = db.Column(db.Integer, default=15)

    earned_leave = db.Column(db.Integer, default=10)

    unpaid_leave = db.Column(db.Integer, default=10)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


class Admin(db.Model):
    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(
        db.String(50),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )


class LeaveRequest(db.Model):
    __tablename__ = "leave_requests"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    employee_id = db.Column(
        db.Integer,
        db.ForeignKey("employees.id"),
        nullable=False
    )

    leave_type = db.Column(
        db.String(50),
        nullable=False
    )

    start_date = db.Column(
        db.Date,
        nullable=False
    )

    end_date = db.Column(
        db.Date,
        nullable=False
    )

    total_days = db.Column(
        db.Integer,
        nullable=False
    )

    reason = db.Column(
        db.Text,
        nullable=False
    )

    pdf_file = db.Column(
        db.String(255)
    )

    status = db.Column(
        db.String(20),
        default="Pending"
    )

    admin_comment = db.Column(
        db.Text
    )

    applied_on = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    employee = db.relationship(
        "Employee",
        backref="leave_requests"
    )