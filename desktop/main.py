"""
PyQt5 Desktop Application for Payment Reconciliation Demo
Main entry point with all UI components
"""
import sys
import os
from pathlib import Path
from typing import Dict, Any, List
import logging
from datetime import datetime

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QListWidget, QStackedWidget, QLabel, QLineEdit, QPushButton,
    QFileDialog, QProgressBar, QTableView, QAbstractItemView,
    QHeaderView, QMessageBox, QGroupBox, QTextEdit, QSplitter,
    QFrame, QScrollArea, QGridLayout, QSpacerItem, QSizePolicy
)
from PyQt5.QtCore import (
    Qt, QAbstractTableModel, QVariant, QThread, pyqtSignal,
    QTimer, QModelIndex
)
from PyQt5.QtGui import QFont, QPalette, QColor

from api_client import APIClient

# Configure logging
logging.basicConfig(level=logging.INFO)

class TransactionTableModel(QAbstractTableModel):
    """Table model for displaying transactions"""
    
    def __init__(self, data: List[Dict] = None):
        super().__init__()
        self.transactions = data or []
        self.headers = ['Date', 'Amount', 'Reference', 'Type', 'ID']
    
    def rowCount(self, parent=QModelIndex()):
        return len(self.transactions)
    
    def columnCount(self, parent=QModelIndex()):
        return len(self.headers)
    
    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or index.row() >= len(self.transactions):
            return QVariant()
        
        transaction = self.transactions[index.row()]
        column = index.column()
        
        if role == Qt.DisplayRole:
            if column == 0:  # Date
                return transaction.get('date', '')
            elif column == 1:  # Amount
                amount = transaction.get('amount', 0)
                return f"${amount:,.2f}"
            elif column == 2:  # Reference
                return transaction.get('reference', '')
            elif column == 3:  # Type
                return transaction.get('type', '')
            elif column == 4:  # ID
                return transaction.get('_id', '')[:8] + '...'
        
        return QVariant()
    
    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self.headers[section]
        return QVariant()
    
    def update_data(self, data: List[Dict]):
        """Update table data"""
        self.beginResetModel()
        self.transactions = data
        self.endResetModel()

class LoginThread(QThread):
    """Thread for login operations"""
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, api_client: APIClient, username: str, password: str):
        super().__init__()
        self.api_client = api_client
        self.username = username
        self.password = password
    
    def run(self):
        """Run login in background"""
        try:
            result, status_code = self.api_client.login(self.username, self.password)
            if status_code == 200:
                self.finished.emit(result)
            else:
                self.error.emit(result.get('error', 'Login failed'))
        except Exception as e:
            self.error.emit(str(e))

class WorkflowWorker(QThread):
    """Background worker for file operations"""
    
    progress_updated = pyqtSignal(int)
    status_updated = pyqtSignal(str)
    finished = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, api_client: APIClient, internal_file: str, bank_file: str):
        super().__init__()
        self.api_client = api_client
        self.internal_file = internal_file
        self.bank_file = bank_file
    
    def run(self):
        """Run the workflow in background"""
        try:
            # Step 1: Upload files
            self.status_updated.emit("Uploading files...")
            self.progress_updated.emit(25)
            
            upload_result, status_code = self.api_client.upload_files(
                self.internal_file, self.bank_file
            )
            
            if status_code != 200:
                self.error_occurred.emit(upload_result.get('error', 'Upload failed'))
                return
            
            # Step 2: Run workflow
            self.status_updated.emit("Running matching workflow...")
            self.progress_updated.emit(50)
            
            workflow_result, status_code = self.api_client.run_workflow()
            
            if status_code != 200:
                self.error_occurred.emit(workflow_result.get('error', 'Workflow failed'))
                return
            
            # Step 3: Get summary
            self.status_updated.emit("Getting summary...")
            self.progress_updated.emit(75)
            
            summary_result, status_code = self.api_client.get_summary()
            
            if status_code != 200:
                self.error_occurred.emit('Failed to get summary')
                return
            
            self.progress_updated.emit(100)
            self.status_updated.emit("Completed successfully!")
            
            # Combine results
            result = {
                'upload': upload_result,
                'workflow': workflow_result,
                'summary': summary_result
            }
            
            self.finished.emit(result)
            
        except Exception as e:
            self.error_occurred.emit(str(e))

class PaymentReconciliationApp(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.api_client = APIClient()
        self.current_user = None
        self.workflow_worker = None
        
        self.init_ui()
        self.load_styles()
        self.check_server_connection()
    
    def init_ui(self):
        """Initialize user interface"""
        self.setWindowTitle("Payment Reconciliation Demo")
        self.setGeometry(100, 100, 1200, 800)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        
        # Sidebar
        self.sidebar = QListWidget()
        self.sidebar.setMaximumWidth(200)
        self.sidebar.addItems([
            "Login",
            "Upload & Reconcile", 
            "Dashboard",
            "Review & Resolve"
        ])
        self.sidebar.currentRowChanged.connect(self.change_page)
        
        # Pages stack
        self.pages = QStackedWidget()
        
        # Create pages
        self.create_login_page()
        self.create_upload_page()
        self.create_dashboard_page()
        self.create_review_page()
        
        # Add to main layout
        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.pages, 1)
        
        # Initially show login page
        self.sidebar.setCurrentRow(0)
        self.update_sidebar_state()
    
    def create_login_page(self):
        """Create login/register page"""
        page = QWidget()
        page.setObjectName("page")
        layout = QVBoxLayout(page)
        
        # Title
        title = QLabel("Payment Reconciliation Demo")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        # Subtitle
        subtitle = QLabel("Please login or register to continue")
        subtitle.setObjectName("subtitle")
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)
        
        # Form
        form_widget = QWidget()
        form_layout = QVBoxLayout(form_widget)
        form_widget.setMaximumWidth(400)
        
        # Email field
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("Email address")
        form_layout.addWidget(QLabel("Email:"))
        form_layout.addWidget(self.email_input)
        
        # Password field
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.Password)
        form_layout.addWidget(QLabel("Password:"))
        form_layout.addWidget(self.password_input)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.login_button = QPushButton("Login")
        self.login_button.setObjectName("primary")
        self.login_button.clicked.connect(self.login)
        
        self.register_button = QPushButton("Register")
        self.register_button.clicked.connect(self.register)
        
        button_layout.addWidget(self.login_button)
        button_layout.addWidget(self.register_button)
        form_layout.addLayout(button_layout)
        
        # Error label
        self.login_error_label = QLabel("")
        self.login_error_label.setObjectName("error")
        self.login_error_label.setAlignment(Qt.AlignCenter)
        form_layout.addWidget(self.login_error_label)
        
        # Center the form
        layout.addStretch()
        form_container = QHBoxLayout()
        form_container.addStretch()
        form_container.addWidget(form_widget)
        form_container.addStretch()
        layout.addLayout(form_container)
        layout.addStretch()
        
        # Connect Enter key
        self.password_input.returnPressed.connect(self.login)
        
        self.pages.addWidget(page)
    
    def create_upload_page(self):
        """Create upload and reconcile page"""
        page = QWidget()
        page.setObjectName("page")
        layout = QVBoxLayout(page)
        
        # Title
        title = QLabel("Upload & Reconcile")
        title.setObjectName("title")
        layout.addWidget(title)
        
        # File selection group
        file_group = QGroupBox("Select Transaction Files")
        file_layout = QVBoxLayout(file_group)
        
        # Internal file
        internal_layout = QHBoxLayout()
        internal_layout.addWidget(QLabel("Internal Transactions:"))
        self.internal_file_button = QPushButton("Choose File...")
        self.internal_file_button.setObjectName("file_button")
        self.internal_file_button.clicked.connect(lambda: self.choose_file('internal'))
        internal_layout.addWidget(self.internal_file_button, 1)
        file_layout.addLayout(internal_layout)
        
        self.internal_file_label = QLabel("No file selected")
        file_layout.addWidget(self.internal_file_label)
        
        # Bank file
        bank_layout = QHBoxLayout()
        bank_layout.addWidget(QLabel("Bank Transactions:"))
        self.bank_file_button = QPushButton("Choose File...")
        self.bank_file_button.setObjectName("file_button")
        self.bank_file_button.clicked.connect(lambda: self.choose_file('bank'))
        bank_layout.addWidget(self.bank_file_button, 1)
        file_layout.addLayout(bank_layout)
        
        self.bank_file_label = QLabel("No file selected")
        file_layout.addWidget(self.bank_file_label)
        
        layout.addWidget(file_group)
        
        # Action buttons
        button_layout = QHBoxLayout()
        
        self.upload_button = QPushButton("Upload Files")
        self.upload_button.clicked.connect(self.upload_files)
        self.upload_button.setEnabled(False)
        
        self.run_workflow_button = QPushButton("Run Workflow")
        self.run_workflow_button.setObjectName("primary")
        self.run_workflow_button.clicked.connect(self.run_workflow)
        self.run_workflow_button.setEnabled(False)
        
        button_layout.addWidget(self.upload_button)
        button_layout.addWidget(self.run_workflow_button)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        # Progress section
        progress_group = QGroupBox("Progress")
        progress_layout = QVBoxLayout(progress_group)
        
        self.progress_bar = QProgressBar()
        progress_layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("Ready to upload files")
        progress_layout.addWidget(self.status_label)
        
        layout.addWidget(progress_group)
        
        # Results section
        results_group = QGroupBox("Results")
        results_layout = QGridLayout(results_group)
        
        self.results_labels = {}
        labels = [
            ("Parsed Internal:", "parsed_internal"),
            ("Parsed Bank:", "parsed_bank"),
            ("Auto Matched:", "auto_matched"),
            ("Unmatched Internal:", "unmatched_internal"),
            ("Unmatched Bank:", "unmatched_bank")
        ]
        
        for i, (label_text, key) in enumerate(labels):
            results_layout.addWidget(QLabel(label_text), i, 0)
            value_label = QLabel("0")
            value_label.setObjectName("badge")
            results_layout.addWidget(value_label, i, 1)
            self.results_labels[key] = value_label
        
        layout.addWidget(results_group)
        layout.addStretch()
        
        # Store file paths
        self.internal_file_path = None
        self.bank_file_path = None
        
        self.pages.addWidget(page)
    
    def create_dashboard_page(self):
        """Create dashboard page"""
        page = QWidget()
        page.setObjectName("page")
        layout = QVBoxLayout(page)
        
        # Title
        title = QLabel("Dashboard")
        title.setObjectName("title")
        layout.addWidget(title)
        
        # Summary cards
        cards_layout = QGridLayout()
        
        self.summary_cards = {}
        cards = [
            ("Total Internal", "total_internal", "badge"),
            ("Total Bank", "total_bank", "badge"),
            ("Matched", "matched_count", "badge_success"),
            ("Match Rate", "match_rate", "badge_success"),
            ("Unmatched Internal", "unmatched_internal", "badge_warning"),
            ("Unmatched Bank", "unmatched_bank", "badge_warning")
        ]
        
        for i, (title_text, key, style) in enumerate(cards):
            card = QGroupBox(title_text)
            card_layout = QVBoxLayout(card)
            
            value_label = QLabel("0")
            value_label.setObjectName(style)
            value_label.setAlignment(Qt.AlignCenter)
            value_label.setStyleSheet("font-size: 24px; font-weight: bold;")
            
            card_layout.addWidget(value_label)
            cards_layout.addWidget(card, i // 3, i % 3)
            
            self.summary_cards[key] = value_label
        
        layout.addLayout(cards_layout)
        
        # Refresh button
        refresh_layout = QHBoxLayout()
        self.refresh_button = QPushButton("Refresh Dashboard")
        self.refresh_button.clicked.connect(self.refresh_dashboard)
        refresh_layout.addWidget(self.refresh_button)
        
        # Generate reports buttons
        self.pdf_report_button = QPushButton("Generate PDF Report")
        self.pdf_report_button.clicked.connect(lambda: self.generate_report('pdf'))
        refresh_layout.addWidget(self.pdf_report_button)
        
        self.xlsx_report_button = QPushButton("Generate XLSX Report")
        self.xlsx_report_button.clicked.connect(lambda: self.generate_report('xlsx'))
        refresh_layout.addWidget(self.xlsx_report_button)
        
        refresh_layout.addStretch()
        layout.addLayout(refresh_layout)
        
        # Top reasons section
        reasons_group = QGroupBox("Top Exception Reasons")
        reasons_layout = QVBoxLayout(reasons_group)
        
        self.reasons_text = QTextEdit()
        self.reasons_text.setReadOnly(True)
        self.reasons_text.setMaximumHeight(150)
        reasons_layout.addWidget(self.reasons_text)
        
        layout.addWidget(reasons_group)
        layout.addStretch()
        
        self.pages.addWidget(page)
    
    def create_review_page(self):
        """Create review and resolve page"""
        page = QWidget()
        page.setObjectName("page")
        layout = QVBoxLayout(page)
        
        # Title
        title = QLabel("Review & Resolve")
        title.setObjectName("title")
        layout.addWidget(title)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        # View selector
        controls_layout.addWidget(QLabel("View:"))
        self.view_selector = QPushButton("Unmatched Internal")
        self.view_selector.clicked.connect(self.toggle_review_view)
        controls_layout.addWidget(self.view_selector)
        
        # Refresh button
        self.refresh_review_button = QPushButton("Refresh")
        self.refresh_review_button.clicked.connect(self.refresh_review)
        controls_layout.addWidget(self.refresh_review_button)
        
        controls_layout.addStretch()
        layout.addLayout(controls_layout)
        
        # Splitter for two-panel view
        splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - transactions list
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        left_layout.addWidget(QLabel("Transactions:"))
        self.transactions_table = QTableView()
        self.transactions_model = TransactionTableModel()
        self.transactions_table.setModel(self.transactions_model)
        self.transactions_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.transactions_table.selectionModel().selectionChanged.connect(self.on_transaction_selected)
        left_layout.addWidget(self.transactions_table)
        
        splitter.addWidget(left_panel)
        
        # Right panel - details and actions
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # Transaction details
        details_group = QGroupBox("Transaction Details")
        details_layout = QVBoxLayout(details_group)
        
        self.details_text = QTextEdit()
        self.details_text.setReadOnly(True)
        self.details_text.setMaximumHeight(150)
        details_layout.addWidget(self.details_text)
        
        right_layout.addWidget(details_group)
        
        # Match suggestions
        suggestions_group = QGroupBox("Match Suggestions")
        suggestions_layout = QVBoxLayout(suggestions_group)
        
        self.suggestions_table = QTableView()
        self.suggestions_model = TransactionTableModel()
        self.suggestions_table.setModel(self.suggestions_model)
        self.suggestions_table.setMaximumHeight(200)
        suggestions_layout.addWidget(self.suggestions_table)
        
        right_layout.addWidget(suggestions_group)
        
        # Action buttons
        actions_group = QGroupBox("Actions")
        actions_layout = QHBoxLayout(actions_group)
        
        self.confirm_button = QPushButton("Confirm Match")
        self.confirm_button.setObjectName("primary")
        self.confirm_button.clicked.connect(self.confirm_match)
        self.confirm_button.setEnabled(False)
        
        self.reject_button = QPushButton("Reject Match")
        self.reject_button.setObjectName("danger")
        self.reject_button.clicked.connect(self.reject_match)
        self.reject_button.setEnabled(False)
        
        actions_layout.addWidget(self.confirm_button)
        actions_layout.addWidget(self.reject_button)
        actions_layout.addStretch()
        
        right_layout.addWidget(actions_group)
        right_layout.addStretch()
        
        splitter.addWidget(right_panel)
        splitter.setSizes([600, 600])
        
        layout.addWidget(splitter)
        
        # State variables
        self.current_view = "unmatched_internal"
        self.selected_transaction = None
        self.selected_suggestion = None
        
        self.pages.addWidget(page)
    
    def load_styles(self):
        """Load QSS stylesheet"""
        try:
            style_path = Path(__file__).parent / "styles.qss"
            with open(style_path, 'r') as f:
                self.setStyleSheet(f.read())
        except Exception as e:
            logging.warning(f"Could not load stylesheet: {e}")
    
    def check_server_connection(self):
        """Check if server is running"""
        if not self.api_client.health_check():
            QMessageBox.warning(
                self, 
                "Server Connection", 
                "Cannot connect to server at 127.0.0.1:5000.\n"
                "Please ensure the Flask server is running."
            )
    
    def change_page(self, index):
        """Change to selected page"""
        self.pages.setCurrentIndex(index)
    
    def update_sidebar_state(self):
        """Update sidebar based on login state"""
        if self.current_user:
            # Enable all pages except login
            for i in range(1, self.sidebar.count()):
                item = self.sidebar.item(i)
                item.setFlags(item.flags() | Qt.ItemIsEnabled)
        else:
            # Disable all pages except login
            for i in range(1, self.sidebar.count()):
                item = self.sidebar.item(i)
                item.setFlags(item.flags() & ~Qt.ItemIsEnabled)
    
    def login(self):
        """Handle login using threaded approach"""
        email = self.email_input.text().strip()
        password = self.password_input.text()
        
        if not email or not password:
            self.login_error_label.setText("Please enter email and password")
            return
        
        # Disable login button during login
        self.login_button.setEnabled(False)
        self.login_button.setText("Logging in...")
        self.login_error_label.setText("Connecting...")
        
        # Start login thread
        self.login_thread = LoginThread(self.api_client, email, password)
        self.login_thread.finished.connect(self.on_login_success)
        self.login_thread.error.connect(self.on_login_error)
        self.login_thread.start()
    
    def on_login_success(self, result):
        """Handle successful login"""
        self.current_user = result.get('user_id')
        self.login_error_label.setText("")
        self.login_error_label.setStyleSheet("color: green;")
        self.login_error_label.setText("✅ Login successful!")
        
        self.update_sidebar_state()
        
        # Switch to upload page
        self.sidebar.setCurrentRow(1)
        
        # Re-enable login button
        self.login_button.setEnabled(True)
        self.login_button.setText("Login")
        
        QMessageBox.information(self, "Success", "Logged in successfully!")
    
    def on_login_error(self, error_msg):
        """Handle login error"""
        self.login_error_label.setStyleSheet("color: red;")
        self.login_error_label.setText(f"❌ {error_msg}")
        
        # Re-enable login button
        self.login_button.setEnabled(True)
        self.login_button.setText("Login")
    
    def register(self):
        """Handle registration"""
        email = self.email_input.text().strip()
        password = self.password_input.text()
        
        if not email or not password:
            self.login_error_label.setText("Please enter email and password")
            return
        
        if len(password) < 6:
            self.login_error_label.setText("Password must be at least 6 characters")
            return
        
        try:
            result, status_code = self.api_client.register(email, password)
            
            if status_code == 201:
                self.login_error_label.setText("")
                QMessageBox.information(
                    self, 
                    "Success", 
                    "Registration successful! You can now login."
                )
            else:
                error_msg = result.get('error', 'Registration failed')
                self.login_error_label.setText(error_msg)
                
        except Exception as e:
            self.login_error_label.setText(f"Connection error: {str(e)}")
    
    def choose_file(self, file_type):
        """Choose file dialog"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            f"Select {file_type.title()} Transaction File",
            "",
            "CSV Files (*.csv);;Excel Files (*.xlsx *.xls);;All Files (*)"
        )
        
        if file_path:
            if file_type == 'internal':
                self.internal_file_path = file_path
                self.internal_file_label.setText(os.path.basename(file_path))
            else:
                self.bank_file_path = file_path
                self.bank_file_label.setText(os.path.basename(file_path))
            
            # Enable upload button if both files selected
            if self.internal_file_path and self.bank_file_path:
                self.upload_button.setEnabled(True)
    
    def upload_files(self):
        """Upload files (deprecated - now part of workflow)"""
        self.run_workflow()
    
    def run_workflow(self):
        """Run complete workflow"""
        if not self.internal_file_path or not self.bank_file_path:
            QMessageBox.warning(self, "Error", "Please select both files first")
            return
        
        # Disable buttons
        self.upload_button.setEnabled(False)
        self.run_workflow_button.setEnabled(False)
        
        # Reset progress
        self.progress_bar.setValue(0)
        self.status_label.setText("Starting workflow...")
        
        # Start worker thread
        self.workflow_worker = WorkflowWorker(
            self.api_client,
            self.internal_file_path,
            self.bank_file_path
        )
        
        self.workflow_worker.progress_updated.connect(self.progress_bar.setValue)
        self.workflow_worker.status_updated.connect(self.status_label.setText)
        self.workflow_worker.finished.connect(self.workflow_finished)
        self.workflow_worker.error_occurred.connect(self.workflow_error)
        
        self.workflow_worker.start()
    
    def workflow_finished(self, result):
        """Handle workflow completion"""
        # Update results
        workflow_data = result.get('workflow', {})
        summary_data = result.get('summary', {})
        
        self.results_labels['parsed_internal'].setText(str(workflow_data.get('parsed_internal', 0)))
        self.results_labels['parsed_bank'].setText(str(workflow_data.get('parsed_bank', 0)))
        self.results_labels['auto_matched'].setText(str(workflow_data.get('auto_matched', 0)))
        self.results_labels['unmatched_internal'].setText(str(workflow_data.get('unmatched_internal', 0)))
        self.results_labels['unmatched_bank'].setText(str(workflow_data.get('unmatched_bank', 0)))
        
        # Re-enable buttons
        self.upload_button.setEnabled(True)
        self.run_workflow_button.setEnabled(True)
        
        QMessageBox.information(self, "Success", "Workflow completed successfully!")
        
        # Auto-refresh dashboard
        self.refresh_dashboard()
    
    def workflow_error(self, error_msg):
        """Handle workflow error"""
        self.status_label.setText(f"Error: {error_msg}")
        self.upload_button.setEnabled(True)
        self.run_workflow_button.setEnabled(True)
        
        QMessageBox.critical(self, "Error", f"Workflow failed: {error_msg}")
    
    def refresh_dashboard(self):
        """Refresh dashboard data"""
        try:
            # Get summary
            summary_result, status_code = self.api_client.get_summary()
            
            if status_code == 200:
                self.summary_cards['total_internal'].setText(str(summary_result.get('total_internal', 0)))
                self.summary_cards['total_bank'].setText(str(summary_result.get('total_bank', 0)))
                self.summary_cards['matched_count'].setText(str(summary_result.get('matched_count', 0)))
                self.summary_cards['unmatched_internal'].setText(str(summary_result.get('unmatched_internal', 0)))
                self.summary_cards['unmatched_bank'].setText(str(summary_result.get('unmatched_bank', 0)))
                self.summary_cards['match_rate'].setText(f"{summary_result.get('match_rate', 0):.1f}%")
            
            # Get reasons
            reasons_result, status_code = self.api_client.get_reasons()
            
            if status_code == 200:
                reasons_text = []
                for reason_data in reasons_result.get('reasons', [])[:5]:
                    reason = reason_data.get('reason', 'Unknown')
                    count = reason_data.get('count', 0)
                    reasons_text.append(f"• {reason}: {count}")
                
                if reasons_text:
                    self.reasons_text.setPlainText('\n'.join(reasons_text))
                else:
                    self.reasons_text.setPlainText("No exception reasons found")
            
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to refresh dashboard: {str(e)}")
    
    def generate_report(self, format_type):
        """Generate report"""
        try:
            result, status_code = self.api_client.generate_report(format_type)
            
            if status_code == 200:
                file_path = result.get('file_path', '')
                run_id = result.get('run_id', '')
                
                QMessageBox.information(
                    self, 
                    "Report Generated", 
                    f"{format_type.upper()} report generated successfully!\n"
                    f"File: {file_path}\n"
                    f"Run ID: {run_id}"
                )
            else:
                error_msg = result.get('error', 'Report generation failed')
                QMessageBox.critical(self, "Error", error_msg)
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate report: {str(e)}")
    
    def toggle_review_view(self):
        """Toggle between review views"""
        if self.current_view == "unmatched_internal":
            self.current_view = "unmatched_bank"
            self.view_selector.setText("Unmatched Bank")
        else:
            self.current_view = "unmatched_internal"
            self.view_selector.setText("Unmatched Internal")
        
        self.refresh_review()
    
    def refresh_review(self):
        """Refresh review data"""
        try:
            if self.current_view == "unmatched_internal":
                result, status_code = self.api_client.get_matches(
                    status="unmatched", 
                    transaction_type="internal"
                )
            else:
                result, status_code = self.api_client.get_matches(
                    status="unmatched", 
                    transaction_type="bank"
                )
            
            if status_code == 200:
                transactions = result.get('matches', [])
                self.transactions_model.update_data(transactions)
                
                # Auto-resize columns
                self.transactions_table.resizeColumnsToContents()
            else:
                QMessageBox.warning(self, "Error", "Failed to load transactions")
                
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to refresh review: {str(e)}")
    
    def on_transaction_selected(self, selected, deselected):
        """Handle transaction selection"""
        indexes = selected.indexes()
        if not indexes:
            self.selected_transaction = None
            self.details_text.clear()
            self.suggestions_model.update_data([])
            return
        
        row = indexes[0].row()
        transaction = self.transactions_model.transactions[row]
        self.selected_transaction = transaction
        
        # Update details
        details = f"""
Date: {transaction.get('date', '')}
Amount: ${transaction.get('amount', 0):,.2f}
Reference: {transaction.get('reference', '')}
Type: {transaction.get('type', '')}
ID: {transaction.get('_id', '')}
        """.strip()
        
        self.details_text.setPlainText(details)
        
        # Get suggestions if internal transaction
        if transaction.get('type') == 'internal':
            self.load_suggestions(transaction.get('_id'))
        else:
            self.suggestions_model.update_data([])
    
    def load_suggestions(self, internal_id):
        """Load match suggestions"""
        try:
            result, status_code = self.api_client.get_match_suggestions(internal_id)
            
            if status_code == 200:
                suggestions = result.get('suggestions', [])
                self.suggestions_model.update_data(suggestions)
                self.suggestions_table.resizeColumnsToContents()
                
                # Enable confirm button if we have suggestions
                self.confirm_button.setEnabled(len(suggestions) > 0)
            else:
                self.suggestions_model.update_data([])
                self.confirm_button.setEnabled(False)
                
        except Exception as e:
            logging.error(f"Failed to load suggestions: {e}")
            self.suggestions_model.update_data([])
            self.confirm_button.setEnabled(False)
    
    def confirm_match(self):
        """Confirm selected match"""
        if not self.selected_transaction:
            return
        
        # Get selected suggestion
        selected_indexes = self.suggestions_table.selectionModel().selectedRows()
        if not selected_indexes:
            QMessageBox.warning(self, "Error", "Please select a suggestion to match")
            return
        
        suggestion_row = selected_indexes[0].row()
        suggestion = self.suggestions_model.transactions[suggestion_row]
        
        try:
            result, status_code = self.api_client.confirm_match(
                self.selected_transaction.get('_id'),
                suggestion.get('_id')
            )
            
            if status_code == 200:
                QMessageBox.information(self, "Success", "Match confirmed successfully!")
                self.refresh_review()
            else:
                error_msg = result.get('error', 'Failed to confirm match')
                QMessageBox.critical(self, "Error", error_msg)
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to confirm match: {str(e)}")
    
    def reject_match(self):
        """Reject selected match"""
        QMessageBox.information(self, "Info", "Reject functionality not implemented in this demo")
    
    def closeEvent(self, event):
        """Handle application close"""
        if self.workflow_worker and self.workflow_worker.isRunning():
            self.workflow_worker.terminate()
            self.workflow_worker.wait()
        
        event.accept()

def main():
    """Main entry point"""
    app = QApplication(sys.argv)
    
    # Set application properties
    app.setApplicationName("Payment Reconciliation Demo")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("Demo Corp")
    
    # Set Fusion style for consistent look across platforms
    app.setStyle('Fusion')
    
    # Create and show main window
    window = PaymentReconciliationApp()
    window.show()
    
    # Run application
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
