# Vendor Employee Timesheet Approval System - Enhanced Version

A comprehensive web-based system for tracking, visualizing, and approving vendor employee attendance with automated workflows, team data export, and leave management capabilities.

## 🆕 NEW FEATURES

### Manager Export Functionality
- **Team Data Export**: Managers can export comprehensive team attendance data
- **Date Range Selection**: Flexible date range picker (last 30 days default)
- **Multiple Data Sources**: Combines daily status, swipe data, and leave records
- **CSV Format**: Easy-to-use CSV export with all relevant columns
- **Audit Trail**: All exports are logged for compliance

### Admin Leave Data Upload
- **Leave Management**: Upload and manage employee leave/time-off data
- **Multiple Leave Types**: Support for Sick Leave (SL), Maternity Leave (ML), Personal Leave (PL), etc.
- **Automatic Reconciliation**: Leave data automatically reconciles with attendance
- **Flexible Format**: Support for various leave data formats and time calculations
- **Billing Integration**: Leave data affects billing calculations and reporting

## 🚀 All Features

- **Role-based Access Control**: Employee, Manager, and Admin dashboards
- **Daily Status Tracking**: Work status updates (In Office, WFH, On Leave)
- **Approval Workflows**: Manager and admin approval processes
- **Real-time Dashboards**: Live status monitoring and team analytics
- **File Upload**: Excel/CSV import for attendance and leave data
- **Data Export**: Manager team data export functionality
- **Leave Management**: Complete leave/time-off data management
- **Audit Trail**: Complete logging of all system activities
- **Responsive UI**: Modern Bootstrap 5 interface

## 🔧 Quick Setup

### Windows:
```bash
python -m venv timesheet_env
timesheet_env\Scripts\activate
pip install -r requirements.txt
python app.py
```

### Linux/macOS:
```bash
python3 -m venv timesheet_env
source timesheet_env/bin/activate
pip install -r requirements.txt
python app.py
```

## 🔐 Default Credentials

- **Admin**: ADM001 / admin123
- **Manager**: MGR001 / manager123
- **Employee**: OT0001 / emp123

## 💼 New User Workflows

### Manager Data Export Workflow
1. Login as manager
2. Access team dashboard
3. Click "Export Team Data" button
4. Select date range
5. Download comprehensive CSV report
6. Data includes: daily status, swipe records, leave information, approvals

### Admin Leave Management Workflow
1. Login as admin
2. Navigate to "Upload Leave Data"
3. Select leave data file (Excel/CSV)
4. System processes and reconciles with attendance
5. Leave records automatically affect billing calculations
6. Managers notified of relevant leave records

## 📊 Export Data Format

Manager export includes:
- Employee information (ID, name, department)
- Daily status submissions (work location, duration, approval status)
- Attendance swipe data (login/logout times, working hours)
- Leave records (leave type, dates, hours)
- Manager approval information
- Export metadata (date range, export timestamp)

## 📋 Leave Data Format

Leave upload supports:
- **OT ID**: Employee identifier
- **Start/End Dates**: Leave period
- **Leave Type**: SL, ML, PL, AL, etc.
- **Hours/Days**: Flexible time calculations
- **Full/Half Day**: Leave duration options

## 🎯 Enhanced System Flow

1. Employees submit daily status
2. Managers receive notifications and approve/reject
3. Admin uploads attendance swipe data
4. **NEW**: Admin uploads leave data for reconciliation
5. System reconciles all data sources and flags mismatches
6. Employees explain mismatches
7. Managers review explanations
8. **NEW**: Managers export comprehensive team reports
9. System generates billing reports with leave adjustments

## 🏗️ Tech Stack

- **Backend**: Flask + SQLAlchemy with enhanced leave management
- **Frontend**: HTML5 + Bootstrap 5 + Enhanced JavaScript
- **Database**: SQLite (development) / PostgreSQL (production)
- **File Processing**: Pandas with enhanced leave data support
- **Export**: CSV generation with comprehensive data

## 🔧 Production Deployment

For production, update:
- Database connection to PostgreSQL
- Set secure SECRET_KEY
- Configure environment variables
- Use Gunicorn/uWSGI with Nginx
- Set up automated backups for export and leave data

## 📞 Support

Access the enhanced application at `http://localhost:5000` after running `python app.py`.

### New Navigation Features:
- **Manager**: Tools dropdown with "Export Team Data" option
- **Admin**: Data Upload dropdown with "Attendance Data" and "Leave Data" options
- **Enhanced User Menu**: Quick access to export functionality

## 📄 License

Enhanced proprietary software for vendor employee timesheet and leave management.

---

## 🎉 Version Notes

**Enhanced v2.0 Features:**
- ✅ Manager team data export with date range selection
- ✅ Admin leave data upload and management
- ✅ Enhanced navigation with dropdown menus
- ✅ Comprehensive CSV export functionality
- ✅ Leave data reconciliation with attendance
- ✅ Enhanced UI with export/leave management styling
- ✅ Complete audit trail for all new features

This enhanced version maintains all original functionality while adding powerful new features for team management and leave tracking.
