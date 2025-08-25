from flask import Flask, request, jsonify, render_template, session, redirect, url_for, flash, send_file, make_response
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime, date, timedelta
import pandas as pd
import os
import json
from functools import wraps
import csv
from io import StringIO, BytesIO

# Create Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///timesheet.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize extensions
db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Database Models
class User(UserMixin, db.Model):
    __tablename__ = 'user'

    id = db.Column(db.String(20), primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    manager_id = db.Column(db.String(20), db.ForeignKey('user.id'))
    department = db.Column(db.String(50))
    business_unit = db.Column(db.String(50))
    subdepartment = db.Column(db.String(50))
    vendor_company = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    manager = db.relationship('User', remote_side=[id], backref='team_members')

class DailyStatus(db.Model):
    __tablename__ = 'daily_status'

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.String(20), db.ForeignKey('user.id'), nullable=False)
    status_date = db.Column(db.Date, nullable=False)
    work_status = db.Column(db.String(20), nullable=False)
    duration = db.Column(db.String(10), nullable=False)
    location = db.Column(db.String(20))
    manager_approval = db.Column(db.String(20), default='pending')
    admin_approval = db.Column(db.String(20), default='pending')
    comments = db.Column(db.Text)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    approved_at = db.Column(db.DateTime)
    approved_by = db.Column(db.String(20), db.ForeignKey('user.id'))

    employee = db.relationship('User', foreign_keys=[employee_id], backref='daily_statuses')
    approver = db.relationship('User', foreign_keys=[approved_by])

class AttendanceSwipe(db.Model):
    __tablename__ = 'attendance_swipe'

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.String(20), db.ForeignKey('user.id'), nullable=False)
    attendance_date = db.Column(db.Date, nullable=False)
    weekday = db.Column(db.String(10))
    shift_code = db.Column(db.String(10))
    login_time = db.Column(db.Time)
    logout_time = db.Column(db.Time)
    extra_work_hours = db.Column(db.String(10))
    total_working_hours = db.Column(db.String(10))
    attendance_status = db.Column(db.String(10))
    floor = db.Column(db.String(10))
    imported_at = db.Column(db.DateTime, default=datetime.utcnow)

    employee = db.relationship('User', backref='swipe_records')

class LeaveRecord(db.Model):
    __tablename__ = 'leave_record'

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.String(20), db.ForeignKey('user.id'), nullable=False)
    personnel_number = db.Column(db.String(20))
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    leave_type = db.Column(db.String(100), nullable=False)  # e.g., "Sick Leave (SL)", "Maternity Leave (ML)"
    start_time = db.Column(db.Time)
    end_time = db.Column(db.Time)
    hours = db.Column(db.Float)
    is_full_day = db.Column(db.Boolean, default=True)
    days = db.Column(db.Float)
    calendar_days = db.Column(db.Float)
    payroll_hours = db.Column(db.Float)
    imported_at = db.Column(db.DateTime, default=datetime.utcnow)

    employee = db.relationship('User', backref='leave_records')

class Holiday(db.Model):
    __tablename__ = 'holiday'

    id = db.Column(db.Integer, primary_key=True)
    holiday_date = db.Column(db.Date, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(50))
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.String(20), db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class MismatchReview(db.Model):
    __tablename__ = 'mismatch_review'

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.String(20), db.ForeignKey('user.id'), nullable=False)
    attendance_date = db.Column(db.Date, nullable=False)
    daily_status = db.Column(db.String(50))
    swipe_status = db.Column(db.String(50))
    employee_reason = db.Column(db.Text)
    manager_decision = db.Column(db.String(20), default='pending')
    manager_comments = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime)
    reviewed_by = db.Column(db.String(20), db.ForeignKey('user.id'))

    employee = db.relationship('User', foreign_keys=[employee_id], backref='mismatch_reviews')
    reviewer = db.relationship('User', foreign_keys=[reviewed_by])

class AuditLog(db.Model):
    __tablename__ = 'audit_log'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(20), db.ForeignKey('user.id'), nullable=False)
    action = db.Column(db.String(100), nullable=False)
    target_type = db.Column(db.String(50))
    target_id = db.Column(db.String(50))
    details = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='audit_logs')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(user_id)

# Helper functions
def require_role(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role != role:
                flash('Access denied. Insufficient permissions.', 'error')
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def log_action(action, target_type=None, target_id=None, details=None):
    if current_user.is_authenticated:
        audit = AuditLog(
            user_id=current_user.id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            details=details
        )
        db.session.add(audit)
        db.session.commit()

# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'employee':
            return redirect(url_for('employee_dashboard'))
        elif current_user.role == 'manager':
            return redirect(url_for('manager_dashboard'))
        elif current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user_id = request.form['user_id']
        password = request.form['password']
        user = User.query.get(user_id)

        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            log_action('User Login')
            flash(f'Welcome {user.name}!', 'success')
            return redirect(url_for('index'))
        flash('Invalid credentials', 'error')

    return render_template('auth/login.html')

@app.route('/logout')
@login_required
def logout():
    log_action('User Logout')
    logout_user()
    flash('Logged out successfully', 'info')
    return redirect(url_for('login'))

@app.route('/employee/dashboard')
@login_required
@require_role('employee')
def employee_dashboard():
    today = date.today()
    current_month = today.replace(day=1)

    monthly_statuses = DailyStatus.query.filter(
        DailyStatus.employee_id == current_user.id,
        DailyStatus.status_date >= current_month
    ).order_by(DailyStatus.status_date.desc()).all()

    pending_mismatches = MismatchReview.query.filter(
        MismatchReview.employee_id == current_user.id,
        MismatchReview.manager_decision == 'pending'
    ).all()

    today_status = DailyStatus.query.filter(
        DailyStatus.employee_id == current_user.id,
        DailyStatus.status_date == today
    ).first()

    return render_template('employee/dashboard.html',
                         monthly_statuses=monthly_statuses,
                         pending_mismatches=pending_mismatches,
                         today_status=today_status,
                         today=today)

@app.route('/employee/update-status', methods=['POST'])
@login_required
@require_role('employee')
def update_status():
    try:
        status_date = datetime.strptime(request.form['date'], '%Y-%m-%d').date()
        work_status = request.form['work_status']
        duration = request.form['duration']
        location = request.form.get('location', '')

        existing_status = DailyStatus.query.filter(
            DailyStatus.employee_id == current_user.id,
            DailyStatus.status_date == status_date
        ).first()

        if existing_status:
            existing_status.work_status = work_status
            existing_status.duration = duration
            existing_status.location = location
            existing_status.manager_approval = 'pending'
            existing_status.submitted_at = datetime.utcnow()
            action = 'Status Updated'
        else:
            new_status = DailyStatus(
                employee_id=current_user.id,
                status_date=status_date,
                work_status=work_status,
                duration=duration,
                location=location
            )
            db.session.add(new_status)
            action = 'Status Submitted'

        db.session.commit()
        log_action(action, 'DailyStatus', str(status_date))

        flash('Status updated successfully!', 'success')
    except Exception as e:
        flash('Error updating status. Please try again.', 'error')

    return redirect(url_for('employee_dashboard'))

@app.route('/employee/explain-mismatch/<int:mismatch_id>', methods=['POST'])
@login_required
@require_role('employee')
def explain_mismatch(mismatch_id):
    mismatch = MismatchReview.query.get_or_404(mismatch_id)

    if mismatch.employee_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('employee_dashboard'))

    reason = request.form['reason']
    mismatch.employee_reason = reason

    db.session.commit()
    log_action('Mismatch Explanation', 'MismatchReview', str(mismatch_id))

    flash('Explanation submitted successfully!', 'success')
    return redirect(url_for('employee_dashboard'))

@app.route('/manager/dashboard')
@login_required
@require_role('manager')
def manager_dashboard():
    today = date.today()
    team_members = User.query.filter(User.manager_id == current_user.id).all()

    pending_approvals = db.session.query(DailyStatus, User).join(
        User, DailyStatus.employee_id == User.id
    ).filter(
        User.manager_id == current_user.id,
        DailyStatus.manager_approval == 'pending'
    ).order_by(DailyStatus.submitted_at.desc()).all()

    team_status_today = {}
    for member in team_members:
        status = DailyStatus.query.filter(
            DailyStatus.employee_id == member.id,
            DailyStatus.status_date == today
        ).first()
        team_status_today[member.id] = status

    pending_mismatches = db.session.query(MismatchReview, User).join(
        User, MismatchReview.employee_id == User.id
    ).filter(
        User.manager_id == current_user.id,
        MismatchReview.manager_decision == 'pending'
    ).all()

    return render_template('manager/dashboard.html',
                         team_members=team_members,
                         pending_approvals=pending_approvals,
                         team_status_today=team_status_today,
                         pending_mismatches=pending_mismatches,
                         today=today,
                         timedelta=timedelta)

@app.route('/manager/export-team-data')
@login_required
@require_role('manager')
def export_team_data():
    """Export team attendance data to CSV"""
    try:
        # Get team members
        team_members = User.query.filter(User.manager_id == current_user.id).all()

        if not team_members:
            flash('No team members found to export.', 'warning')
            return redirect(url_for('manager_dashboard'))

        # Get date range (last 30 days by default)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        if not start_date or not end_date:
            end_date = date.today()
            start_date = end_date - timedelta(days=30)
        else:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()

        # Collect team data
        export_data = []

        for member in team_members:
            # Get daily statuses
            statuses = DailyStatus.query.filter(
                DailyStatus.employee_id == member.id,
                DailyStatus.status_date >= start_date,
                DailyStatus.status_date <= end_date
            ).all()

            # Get attendance swipes
            swipes = AttendanceSwipe.query.filter(
                AttendanceSwipe.employee_id == member.id,
                AttendanceSwipe.attendance_date >= start_date,
                AttendanceSwipe.attendance_date <= end_date
            ).all()

            # Get leave records
            leaves = LeaveRecord.query.filter(
                LeaveRecord.employee_id == member.id,
                LeaveRecord.start_date <= end_date,
                LeaveRecord.end_date >= start_date
            ).all()

            # Create a comprehensive record for each day
            current_date = start_date
            while current_date <= end_date:
                # Find status for this date
                daily_status = next((s for s in statuses if s.status_date == current_date), None)

                # Find swipe for this date
                swipe_data = next((s for s in swipes if s.attendance_date == current_date), None)

                # Check if on leave
                on_leave = any(leave.start_date <= current_date <= leave.end_date for leave in leaves)
                leave_type = next((leave.leave_type for leave in leaves 
                                 if leave.start_date <= current_date <= leave.end_date), '')

                record = {
                    'Employee ID': member.id,
                    'Employee Name': member.name,
                    'Department': member.department or '',
                    'Date': current_date.strftime('%Y-%m-%d'),
                    'Day': current_date.strftime('%A'),

                    # Daily Status Information
                    'Daily Status': daily_status.work_status if daily_status else 'Not Submitted',
                    'Duration': daily_status.duration if daily_status else '',
                    'Location': daily_status.location if daily_status else '',
                    'Status Approval': daily_status.manager_approval if daily_status else '',
                    'Status Submitted': daily_status.submitted_at.strftime('%H:%M') if daily_status else '',

                    # Swipe Information
                    'Login Time': swipe_data.login_time.strftime('%H:%M:%S') if swipe_data and swipe_data.login_time else '',
                    'Logout Time': swipe_data.logout_time.strftime('%H:%M:%S') if swipe_data and swipe_data.logout_time else '',
                    'Working Hours': swipe_data.total_working_hours if swipe_data else '',
                    'Attendance Status': swipe_data.attendance_status if swipe_data else '',

                    # Leave Information
                    'On Leave': 'Yes' if on_leave else 'No',
                    'Leave Type': leave_type,

                    # Manager Info
                    'Manager': current_user.name,
                    'Export Date': datetime.now().strftime('%Y-%m-%d %H:%M')
                }

                export_data.append(record)
                current_date += timedelta(days=1)

        # Create CSV
        if not export_data:
            flash('No data found for the selected date range.', 'warning')
            return redirect(url_for('manager_dashboard'))

        # Convert to DataFrame and CSV
        df = pd.DataFrame(export_data)

        # Create CSV content
        output = StringIO()
        df.to_csv(output, index=False)
        csv_content = output.getvalue()
        output.close()

        # Create response
        filename = f"team_data_{current_user.id}_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.csv"
        response = make_response(csv_content)
        response.headers['Content-Type'] = 'text/csv'
        response.headers['Content-Disposition'] = f'attachment; filename={filename}'

        # Log the export
        log_action('Team Data Export', 'Export', filename, f"Exported {len(export_data)} records")

        return response

    except Exception as e:
        flash(f'Error exporting data: {str(e)}', 'error')
        return redirect(url_for('manager_dashboard'))

@app.route('/manager/approve-status/<int:status_id>', methods=['POST'])
@login_required
@require_role('manager')
def approve_status(status_id):
    status = DailyStatus.query.get_or_404(status_id)

    employee = User.query.get(status.employee_id)
    if employee.manager_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('manager_dashboard'))

    decision = request.form['decision']
    comments = request.form.get('comments', '')

    if decision not in ['approved', 'rejected']:
        flash('Invalid decision.', 'error')
        return redirect(url_for('manager_dashboard'))

    status.manager_approval = decision
    status.comments = comments
    status.approved_at = datetime.utcnow()
    status.approved_by = current_user.id

    db.session.commit()
    log_action('Status Approval', 'DailyStatus', str(status_id), f'Decision: {decision}')

    flash(f'Status {decision} successfully!', 'success')
    return redirect(url_for('manager_dashboard'))

@app.route('/manager/review-mismatch/<int:mismatch_id>', methods=['POST'])
@login_required
@require_role('manager')
def review_mismatch(mismatch_id):
    mismatch = MismatchReview.query.get_or_404(mismatch_id)

    employee = User.query.get(mismatch.employee_id)
    if employee.manager_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('manager_dashboard'))

    decision = request.form['decision']
    comments = request.form.get('comments', '')

    if decision not in ['approved', 'rejected']:
        flash('Invalid decision.', 'error')
        return redirect(url_for('manager_dashboard'))

    mismatch.manager_decision = decision
    mismatch.manager_comments = comments
    mismatch.reviewed_at = datetime.utcnow()
    mismatch.reviewed_by = current_user.id

    db.session.commit()
    log_action('Mismatch Review', 'MismatchReview', str(mismatch_id), f'Decision: {decision}')

    flash(f'Mismatch review {decision} successfully!', 'success')
    return redirect(url_for('manager_dashboard'))

@app.route('/admin/dashboard')
@login_required
@require_role('admin')
def admin_dashboard():
    today = date.today()
    total_employees = User.query.filter(User.role == 'employee').count()
    total_managers = User.query.filter(User.role == 'manager').count()
    total_admins = User.query.filter(User.role == 'admin').count()

    recent_logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(20).all()

    pending_mismatches = MismatchReview.query.filter(
        MismatchReview.manager_decision == 'pending'
    ).count()

    total_employees_today = User.query.filter(User.role == 'employee').count()
    filled_today = DailyStatus.query.filter(DailyStatus.status_date == today).count()

    return render_template('admin/dashboard.html',
                         total_employees=total_employees,
                         total_managers=total_managers,
                         total_admins=total_admins,
                         recent_logs=recent_logs,
                         pending_mismatches=pending_mismatches,
                         total_employees_today=total_employees_today,
                         filled_today=filled_today,
                         today=today)

@app.route('/admin/employees')
@login_required
@require_role('admin')
def manage_employees():
    employees = User.query.filter(User.role == 'employee').all()
    managers = User.query.filter(User.role == 'manager').all()
    return render_template('admin/employees.html', 
                         employees=employees, managers=managers)

@app.route('/admin/add-employee', methods=['POST'])
@login_required
@require_role('admin')
def add_employee():
    try:
        employee_id = request.form['employee_id']
        name = request.form['name']
        email = request.form['email']
        manager_id = request.form.get('manager_id') or None
        department = request.form['department']
        business_unit = request.form['business_unit']
        subdepartment = request.form['subdepartment']
        vendor_company = request.form['vendor_company']

        if User.query.get(employee_id):
            flash('Employee ID already exists.', 'error')
            return redirect(url_for('manage_employees'))

        new_employee = User(
            id=employee_id,
            name=name,
            email=email,
            password_hash=generate_password_hash('emp123'),
            role='employee',
            manager_id=manager_id,
            department=department,
            business_unit=business_unit,
            subdepartment=subdepartment,
            vendor_company=vendor_company
        )

        db.session.add(new_employee)
        db.session.commit()
        log_action('Employee Added', 'User', employee_id)

        flash('Employee added successfully!', 'success')

    except Exception as e:
        flash('Error adding employee. Please try again.', 'error')

    return redirect(url_for('manage_employees'))

@app.route('/admin/upload-attendance', methods=['GET', 'POST'])
@login_required
@require_role('admin')
def upload_attendance():
    if request.method == 'GET':
        return render_template('admin/upload_attendance.html')

    if 'file' not in request.files:
        flash('No file selected', 'error')
        return redirect(url_for('upload_attendance'))

    file = request.files['file']
    if file.filename == '':
        flash('No file selected', 'error')
        return redirect(url_for('upload_attendance'))

    if file and file.filename.endswith(('.xlsx', '.xls', '.csv')):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        try:
            if filename.endswith('.csv'):
                df = pd.read_csv(filepath)
            else:
                df = pd.read_excel(filepath)

            processed_count = 0
            error_count = 0

            for _, row in df.iterrows():
                try:
                    date_str = str(row['Attendance Date'])
                    if '/' in date_str:
                        attendance_date = datetime.strptime(date_str, '%d/%m/%y').date()
                    else:
                        attendance_date = datetime.strptime(date_str, '%Y-%m-%d').date()

                    employee_id = str(row['Employee Code'])
                    if not User.query.get(employee_id):
                        error_count += 1
                        continue

                    login_time = None
                    logout_time = None

                    if pd.notna(row.get('Login')):
                        try:
                            login_time = datetime.strptime(str(row['Login']), '%H:%M:%S').time()
                        except:
                            pass

                    if pd.notna(row.get('Logout')):
                        try:
                            logout_time = datetime.strptime(str(row['Logout']), '%H:%M:%S').time()
                        except:
                            pass

                    swipe_record = AttendanceSwipe(
                        employee_id=employee_id,
                        attendance_date=attendance_date,
                        weekday=str(row.get('Weekday', '')) if pd.notna(row.get('Weekday')) else None,
                        shift_code=str(row.get('Shift Code', '')) if pd.notna(row.get('Shift Code')) else None,
                        login_time=login_time,
                        logout_time=logout_time,
                        extra_work_hours=str(row.get('Extra Work Hours', '')) if pd.notna(row.get('Extra Work Hours')) else None,
                        total_working_hours=str(row.get('Total Working Hours', '')) if pd.notna(row.get('Total Working Hours')) else None,
                        attendance_status=str(row.get('Attendance Status', '')) if pd.notna(row.get('Attendance Status')) else None,
                        floor=str(row.get('Floor', '')) if pd.notna(row.get('Floor')) else None
                    )

                    db.session.add(swipe_record)
                    processed_count += 1

                except Exception as e:
                    error_count += 1
                    continue

            db.session.commit()
            log_action('Attendance Upload', 'File', filename, f"{processed_count} processed, {error_count} errors")

            if error_count > 0:
                flash(f'Attendance data uploaded with {processed_count} records processed and {error_count} errors.', 'warning')
            else:
                flash(f'Attendance data uploaded successfully. {processed_count} records processed.', 'success')

        except Exception as e:
            flash(f'Error processing file: {str(e)}', 'error')

        if os.path.exists(filepath):
            os.remove(filepath)
    else:
        flash('Invalid file format. Please upload .xlsx, .xls, or .csv file.', 'error')

    return redirect(url_for('upload_attendance'))

@app.route('/admin/upload-leave', methods=['GET', 'POST'])
@login_required
@require_role('admin')
def upload_leave():
    if request.method == 'GET':
        return render_template('admin/upload_leave.html')

    if 'file' not in request.files:
        flash('No file selected', 'error')
        return redirect(url_for('upload_leave'))

    file = request.files['file']
    if file.filename == '':
        flash('No file selected', 'error')
        return redirect(url_for('upload_leave'))

    if file and file.filename.endswith(('.xlsx', '.xls', '.csv')):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        try:
            if filename.endswith('.csv'):
                df = pd.read_csv(filepath)
            else:
                df = pd.read_excel(filepath)

            processed_count = 0
            error_count = 0

            for _, row in df.iterrows():
                try:
                    # Extract employee ID from OT ID column
                    employee_id = str(row['OT ID']) if pd.notna(row.get('OT ID')) else None
                    personnel_number = str(row['Personnel Number']) if pd.notna(row.get('Personnel Number')) else None

                    if not employee_id:
                        error_count += 1
                        continue

                    # Verify employee exists
                    if not User.query.get(employee_id):
                        error_count += 1
                        continue

                    # Parse dates
                    start_date_str = str(row['Start Date'])
                    end_date_str = str(row['End Date'])

                    # Try different date formats
                    try:
                        if '/' in start_date_str:
                            start_date = datetime.strptime(start_date_str, '%m/%d/%Y').date()
                            end_date = datetime.strptime(end_date_str, '%m/%d/%Y').date()
                        else:
                            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                    except:
                        error_count += 1
                        continue

                    # Parse times
                    start_time = None
                    end_time = None

                    if pd.notna(row.get('Start Time')):
                        try:
                            time_str = str(row['Start Time'])
                            if 'AM' in time_str.upper() or 'PM' in time_str.upper():
                                start_time = datetime.strptime(time_str, '%I:%M %p').time()
                            else:
                                start_time = datetime.strptime(time_str, '%H:%M:%S').time()
                        except:
                            pass

                    if pd.notna(row.get('End Time')):
                        try:
                            time_str = str(row['End Time'])
                            if 'AM' in time_str.upper() or 'PM' in time_str.upper():
                                end_time = datetime.strptime(time_str, '%I:%M %p').time()
                            else:
                                end_time = datetime.strptime(time_str, '%H:%M:%S').time()
                        except:
                            pass

                    # Parse other fields
                    leave_type = str(row['Attendance or Absence Type']) if pd.notna(row.get('Attendance or Absence Type')) else 'Leave'
                    hours = float(row['Hrs']) if pd.notna(row.get('Hrs')) and str(row['Hrs']).replace('.', '').isdigit() else 0.0
                    is_full_day = str(row.get('Record is for full day', 'Yes')).lower() in ['yes', 'true', '1']
                    days = float(row['Days']) if pd.notna(row.get('Days')) and str(row['Days']).replace('.', '').isdigit() else 1.0
                    calendar_days = float(row['Cal.days']) if pd.notna(row.get('Cal.days')) and str(row['Cal.days']).replace('.', '').isdigit() else days
                    payroll_hours = float(row['Payroll hrs']) if pd.notna(row.get('Payroll hrs')) and str(row['Payroll hrs']).replace('.', '').isdigit() else hours

                    # Create leave record
                    leave_record = LeaveRecord(
                        employee_id=employee_id,
                        personnel_number=personnel_number,
                        start_date=start_date,
                        end_date=end_date,
                        leave_type=leave_type,
                        start_time=start_time,
                        end_time=end_time,
                        hours=hours,
                        is_full_day=is_full_day,
                        days=days,
                        calendar_days=calendar_days,
                        payroll_hours=payroll_hours
                    )

                    db.session.add(leave_record)
                    processed_count += 1

                except Exception as e:
                    error_count += 1
                    continue

            db.session.commit()
            log_action('Leave Data Upload', 'File', filename, f"{processed_count} processed, {error_count} errors")

            if error_count > 0:
                flash(f'Leave data uploaded with {processed_count} records processed and {error_count} errors.', 'warning')
            else:
                flash(f'Leave data uploaded successfully. {processed_count} records processed.', 'success')

        except Exception as e:
            flash(f'Error processing file: {str(e)}', 'error')

        if os.path.exists(filepath):
            os.remove(filepath)
    else:
        flash('Invalid file format. Please upload .xlsx, .xls, or .csv file.', 'error')

    return redirect(url_for('upload_leave'))

# API Routes
@app.route('/api/team-status-summary')
@login_required
def team_status_summary():
    if current_user.role != 'manager':
        return jsonify({'error': 'Access denied'}), 403

    today = date.today()
    team_members = User.query.filter(User.manager_id == current_user.id).all()

    total_team = len(team_members)
    filled_count = 0
    pending_employees = []

    for member in team_members:
        status = DailyStatus.query.filter(
            DailyStatus.employee_id == member.id,
            DailyStatus.status_date == today
        ).first()

        if status:
            filled_count += 1
        else:
            pending_employees.append({
                'id': member.id,
                'name': member.name,
                'email': member.email
            })

    return jsonify({
        'success': True,
        'total_team': total_team,
        'filled_count': filled_count,
        'pending_count': total_team - filled_count,
        'pending_employees': pending_employees,
        'all_filled': filled_count == total_team,
        'completion_percentage': round((filled_count / total_team * 100) if total_team > 0 else 0, 1)
    })

# Route to delete an employee
@app.route('/admin/delete-employee/<employee_id>', methods=['POST'])
@login_required
@require_role('admin')
def delete_employee(employee_id):
    emp = User.query.get(employee_id)
    if emp:
        db.session.delete(emp)
        db.session.commit()
        flash('Employee deleted successfully!', 'success')
    else:
        flash('Employee not found.', 'error')
    return redirect(url_for('manage_employees'))

# Route to edit employee details
@app.route('/admin/edit-employee/<employee_id>', methods=['POST'])
@login_required
@require_role('admin')
def edit_employee(employee_id):
    emp = User.query.get(employee_id)
    if not emp:
        flash('Employee not found.', 'error')
        return redirect(url_for('manage_employees'))
    emp.name = request.form['name']
    emp.email = request.form['email']
    emp.manager_id = request.form.get('manager_id')
    emp.department = request.form['department']
    emp.business_unit = request.form['business_unit']
    emp.subdepartment = request.form['subdepartment']
    emp.vendor_company = request.form['vendor_company']
    db.session.commit()
    flash('Employee updated successfully!', 'success')
    return redirect(url_for('manage_employees'))


def init_db():
    """Initialize database with sample data"""
    with app.app_context():
        db.create_all()

        if not User.query.first():
            # Create admin user
            admin = User(
                id='ADM001',
                name='Admin User',
                email='admin@company.com',
                password_hash=generate_password_hash('admin123'),
                role='admin'
            )

            # Create managers
            manager1 = User(
                id='MGR001',
                name='Alice Johnson',
                email='alice.johnson@company.com',
                password_hash=generate_password_hash('manager123'),
                role='manager'
            )

            manager2 = User(
                id='MGR002',
                name='Bob Smith',
                email='bob.smith@company.com',
                password_hash=generate_password_hash('manager123'),
                role='manager'
            )

            # Create employees
            employees = [
                ('OT0001', 'Samuel Davis', 'samuel.davis@vendor.com', 'MGR001', 'BU1/D1', 'BU1', 'M1'),
                ('OT0002', 'Dennis Moore', 'dennis.moore@vendor.com', 'MGR001', 'BU1/D1', 'BU1', 'M4'),
                ('OT0003', 'Donald Rodriguez', 'donald.rodriguez@vendor.com', 'MGR001', 'BU1/D1', 'BU1', 'M2'),
                ('OT0004', 'Patrick Mitchell', 'patrick.mitchell@vendor.com', 'MGR002', 'BU1/D1', 'BU1', 'M9'),
                ('OT0005', 'James Nguyen', 'james.nguyen@vendor.com', 'MGR002', 'BU1/D1', 'BU1', 'M7'),
            ]

            db.session.add(admin)
            db.session.add(manager1)
            db.session.add(manager2)

            for emp_data in employees:
                emp = User(
                    id=emp_data[0],
                    name=emp_data[1],
                    email=emp_data[2],
                    password_hash=generate_password_hash('emp123'),
                    role='employee',
                    manager_id=emp_data[3],
                    department=emp_data[4],
                    business_unit=emp_data[5],
                    subdepartment=emp_data[6],
                    vendor_company='TechVendor Inc'
                )
                db.session.add(emp)

            # Add sample holidays
            holidays = [
                ('2025-01-26', 'Republic Day', 'national'),
                ('2025-08-15', 'Independence Day', 'national'),
                ('2025-12-25', 'Christmas Day', 'national'),
            ]

            for holiday_data in holidays:
                holiday = Holiday(
                    holiday_date=datetime.strptime(holiday_data[0], '%Y-%m-%d').date(),
                    name=holiday_data[1],
                    type=holiday_data[2],
                    created_by='ADM001'
                )
                db.session.add(holiday)

            db.session.commit()
            print("Database initialized with sample data")

if __name__ == '__main__':
    init_db()
    print("\n" + "="*50)
    print("VENDOR TIMESHEET SYSTEM - ENHANCED VERSION")
    print("="*50)
    print("New Features:")
    print("- Manager Team Data Export")
    print("- Admin Leave Data Upload")
    print("="*50)
    print("Access the application at: http://localhost:5000")
    print("\nDefault Credentials:")
    print("Admin: ADM001 / admin123")
    print("Manager: MGR001 / manager123")
    print("Employee: OT0001 / emp123")
    print("="*50)
    app.run(debug=True, host='0.0.0.0', port=5000)
