// Enhanced JavaScript for Vendor Timesheet System with Export & Leave Management

// Initialize application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function(popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Set current date for date inputs
    const dateInputs = document.querySelectorAll('input[type="date"]');
    const today = new Date().toISOString().split('T')[0];
    dateInputs.forEach(input => {
        if (!input.value && input.hasAttribute('max')) {
            input.value = today;
        }
    });

    // Enhanced export modal functionality
    initializeExportModal();

    // Enhanced file upload functionality
    initializeFileUploads();
}

function initializeExportModal() {
    const exportModal = document.getElementById('exportModal');
    if (exportModal) {
        const startDateInput = exportModal.querySelector('#start_date');
        const endDateInput = exportModal.querySelector('#end_date');

        if (startDateInput && endDateInput) {
            // Set default date range (last 30 days)
            const today = new Date();
            const thirtyDaysAgo = new Date(today);
            thirtyDaysAgo.setDate(today.getDate() - 30);

            if (!startDateInput.value) {
                startDateInput.value = thirtyDaysAgo.toISOString().split('T')[0];
            }
            if (!endDateInput.value) {
                endDateInput.value = today.toISOString().split('T')[0];
            }

            // Add date validation
            startDateInput.addEventListener('change', function() {
                endDateInput.min = this.value;
            });

            endDateInput.addEventListener('change', function() {
                startDateInput.max = this.value;
            });
        }
    }
}

function initializeFileUploads() {
    const fileInputs = document.querySelectorAll('input[type="file"]');
    fileInputs.forEach(input => {
        input.addEventListener('change', function() {
            const file = this.files[0];
            if (file) {
                const allowedTypes = ['.xlsx', '.xls', '.csv'];
                const fileExtension = '.' + file.name.split('.').pop().toLowerCase();

                if (!allowedTypes.includes(fileExtension)) {
                    showAlert('Invalid file type. Please select an Excel or CSV file.', 'error');
                    this.value = '';
                    return;
                }

                if (file.size > 16 * 1024 * 1024) { // 16MB
                    showAlert('File size too large. Maximum size is 16MB.', 'error');
                    this.value = '';
                    return;
                }

                // Show file info
                const fileInfo = document.createElement('div');
                fileInfo.className = 'mt-2 text-muted small';
                fileInfo.innerHTML = `
                    <i class="fas fa-file me-1"></i>
                    Selected: ${file.name} (${formatFileSize(file.size)})
                `;

                // Remove existing file info
                const existingInfo = this.parentNode.querySelector('.file-info');
                if (existingInfo) {
                    existingInfo.remove();
                }

                fileInfo.className += ' file-info';
                this.parentNode.appendChild(fileInfo);
            }
        });
    });
}

// Utility functions
function showAlert(message, type = 'info', duration = 5000) {
    const alertContainer = document.createElement('div');
    alertContainer.className = `alert alert-${type === 'error' ? 'danger' : type} alert-dismissible fade show`;
    alertContainer.setAttribute('role', 'alert');
    alertContainer.innerHTML = `
        <i class="fas fa-${type === 'error' ? 'exclamation-circle' : type === 'success' ? 'check-circle' : 'info-circle'} me-2"></i>
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;

    const container = document.querySelector('.container-fluid');
    if (container) {
        container.insertBefore(alertContainer, container.firstChild);

        // Auto-hide after duration
        setTimeout(() => {
            if (alertContainer.parentNode) {
                alertContainer.remove();
            }
        }, duration);
    }
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

function formatTime(timeString) {
    if (!timeString) return 'N/A';
    const time = new Date('1970-01-01T' + timeString);
    return time.toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit',
        hour12: true
    });
}

function formatDateTime(dateTimeString) {
    const dateTime = new Date(dateTimeString);
    return dateTime.toLocaleString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        hour12: true
    });
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// Enhanced export functionality
function exportTeamData(startDate, endDate) {
    const form = document.createElement('form');
    form.method = 'GET';
    form.action = '/manager/export-team-data';

    const startInput = document.createElement('input');
    startInput.type = 'hidden';
    startInput.name = 'start_date';
    startInput.value = startDate;
    form.appendChild(startInput);

    const endInput = document.createElement('input');
    endInput.type = 'hidden';
    endInput.name = 'end_date';
    endInput.value = endDate;
    form.appendChild(endInput);

    document.body.appendChild(form);
    form.submit();
    document.body.removeChild(form);
}

// Enhanced upload progress tracking
function trackUploadProgress(formId, progressId, btnId) {
    const form = document.getElementById(formId);
    const progress = document.getElementById(progressId);
    const btn = document.getElementById(btnId);

    if (form && progress && btn) {
        form.addEventListener('submit', function() {
            progress.style.display = 'block';
            btn.disabled = true;

            const originalText = btn.innerHTML;
            btn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Processing...';

            // Show estimated time
            setTimeout(() => {
                const timeInfo = document.createElement('div');
                timeInfo.className = 'small text-muted mt-2';
                timeInfo.innerHTML = '<i class="fas fa-clock me-1"></i>Processing... This may take a few moments.';
                progress.appendChild(timeInfo);
            }, 3000);
        });
    }
}

// Export functions for external use
window.TimesheetApp = {
    showAlert,
    formatDate,
    formatTime,
    formatDateTime,
    formatFileSize,
    exportTeamData,
    trackUploadProgress
};