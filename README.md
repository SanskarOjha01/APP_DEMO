# Payment Reconciliation Demo

A simple but fully functional, offline-first Payment Reconciliation system built with PyQt5, Flask, MongoDB, and Playwright. This demo runs entirely on localhost and is designed for easy setup on Windows 11 with VS Code.

## Features

- **Desktop UI**: PyQt5 application with modern styling
- **Local API**: Flask server running on 127.0.0.1:5000
- **Database**: MongoDB with optimized collections and indexes
- **File Processing**: CSV/XLSX parsing with flexible column mapping
- **Matching Algorithm**: Deterministic transaction matching
- **Reporting**: PDF (ReportLab) and XLSX (pandas) report generation
- **Demo Automation**: Playwright script for end-to-end testing

## Project Structure

```
payment-reconciliation-demo/
├── server/                 # Flask backend
│   ├── app.py             # Main Flask application
│   ├── config.py          # Configuration management
│   ├── db.py              # MongoDB connection and utilities
│   ├── routes.py          # All API routes
│   ├── parsing.py         # CSV/XLSX parsing functions
│   ├── matching.py        # Matching algorithm
│   ├── reporting.py       # PDF and XLSX generation
│   ├── uploads/           # Uploaded files (git-ignored)
│   └── reports/output/    # Generated reports (git-ignored)
├── desktop/               # PyQt5 desktop application
│   ├── main.py           # Main desktop application
│   ├── api_client.py     # API client wrapper
│   └── styles.qss        # Stylesheet
├── scripts/              # Automation scripts
│   └── playwright_demo.py # Playwright automation demo
├── data/                 # Sample data files
│   ├── internal_sample.csv
│   └── bank_sample.csv
├── artifacts/            # Demo artifacts (screenshots, etc.)
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

## Prerequisites

### Required Software

1. **Python 3.8+** - Download from [python.org](https://python.org)
2. **MongoDB Community Edition** - Download from [mongodb.com](https://mongodb.com)
3. **Visual Studio Code** (recommended) - Download from [code.visualstudio.com](https://code.visualstudio.com)
4. **Git** (optional) - Download from [git-scm.com](https://git-scm.com)

### System Requirements

- **Operating System**: Windows 11 (also works on macOS/Linux)
- **RAM**: 4GB minimum, 8GB recommended
- **Storage**: 2GB free space
- **Network**: Localhost only (no internet required for core functionality)

## Installation & Setup

### Step 1: Set Environment Variables

Create environment variables for MongoDB connection and Flask secret key:

**Option A: Using Command Prompt**
```cmd
set MONGO_URI=mongodb://localhost:27017/
set DB_NAME=payment_reconciliation
set SECRET_KEY=your-secret-key-here-change-in-production
set JWT_SECRET_KEY=jwt-secret-key-change-in-production
```

**Option B: Using PowerShell**
```powershell
$env:MONGO_URI="mongodb://localhost:27017/"
$env:DB_NAME="payment_reconciliation"
$env:SECRET_KEY="your-secret-key-here-change-in-production"
$env:JWT_SECRET_KEY="jwt-secret-key-change-in-production"
```

**Option C: Create .env file** (recommended)
```bash
# MongoDB connection string for MongoDB Compass
MONGO_URI=mongodb://localhost:27017/

# Database name
DB_NAME=payment_reconciliation

# Flask secret key for sessions
SECRET_KEY=your-secret-key-here-change-in-production

# JWT secret key
JWT_SECRET_KEY=jwt-secret-key-change-in-production

# Debug mode
DEBUG=true
```

### Step 2: Create Virtual Environment

```bash
# Navigate to project directory
cd payment-reconciliation-demo

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
# Install Python packages
pip install -r requirements.txt

# Install Playwright browser (if using demo automation)
playwright install chromium
```

### Step 4: Start MongoDB

**Option A: Windows Service**
```cmd
# Start MongoDB service
net start MongoDB
```

**Option B: Manual Start**
```cmd
# Navigate to MongoDB bin directory and run
mongod --dbpath C:\data\db
```

**Option C: MongoDB Compass**
- Open MongoDB Compass
- Connect to `mongodb://localhost:27017`

### Step 5: Start Backend Server

```bash
# Navigate to project directory (if not already there)
cd payment-reconciliation-demo

# Start Flask server
python server/app.py
```

The server should start on `http://127.0.0.1:5000`. You should see:
```
Starting Payment Reconciliation Demo on 127.0.0.1:5000
```

### Step 6: Start Desktop Application

Open a new terminal/command prompt:

```bash
# Navigate to project directory
cd payment-reconciliation-demo

# Activate virtual environment (if not already active)
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# Start desktop application
python desktop/main.py
```

## Usage Guide

### Initial Setup

1. **Register/Login**: 
   - Launch the desktop application
   - Register a new account or login with existing credentials
   - Test user: `demo@example.com` / `password123` (created by Playwright demo)

2. **Upload Files**:
   - Go to "Upload & Reconcile" tab
   - Select internal transactions file (`data/internal_sample.csv`)
   - Select bank transactions file (`data/bank_sample.csv`)
   - Click "Run Workflow"

3. **View Results**:
   - Check the "Dashboard" tab for summary statistics
   - Use "Review & Resolve" tab to manually review matches

### Sample Data

The project includes sample CSV files in the `data/` directory:

- **internal_sample.csv**: 20 internal transactions
- **bank_sample.csv**: 23 bank transactions (20 matching + 3 unmatched)

### API Endpoints

The Flask server exposes the following endpoints:

**Authentication**
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login user
- `POST /api/auth/logout` - Logout user

**File Operations**
- `POST /api/upload` - Upload transaction files
- `POST /api/workflow/run` - Run matching workflow

**Data Access**
- `GET /api/transactions` - Get transactions (with pagination)
- `GET /api/matches` - Get matches (filtered by status)
- `POST /api/matches/confirm` - Confirm a match
- `POST /api/matches/reject` - Reject a match
- `GET /api/matches/suggestions/{id}` - Get match suggestions

**Insights & Reporting**
- `GET /api/insights/summary` - Get reconciliation summary
- `GET /api/insights/reasons` - Get exception reasons
- `GET /api/insights/aging` - Get aging analysis
- `GET /api/report` - Generate PDF/XLSX report

**UI**
- `GET /ui/report-details` - Report details page
- `GET /health` - Health check

## Database Schema

### Collections

**users_s** (Users collection with _s suffix)
```javascript
{
  _id: ObjectId,
  email: String,
  password: Binary, // bcrypt hashed password
  created_at: Date
}
```

**transactions_s** (Transactions collection with _s suffix)
```javascript
{
  _id: ObjectId,
  type: "internal" | "bank",
  date: "YYYY-MM-DD",
  amount: Number,
  reference: String,
  reference_norm: String,
  transaction_id?: String,
  comments: Array
}
```

**matches_s** (Matches collection with _s suffix)
```javascript
{
  _id: ObjectId,
  internal_id: ObjectId,
  bank_id: ObjectId,
  date: String,
  amount: Number,
  reference_norm: String,
  status: "auto" | "confirmed" | "rejected",
  score: Number,
  reason_codes: Array,
  created_at: Date,
  updated_at: Date
}
```

**audit_logs_s** (Audit logs collection with _s suffix)
```javascript
{
  _id: ObjectId,
  timestamp: Date,
  action: String,
  details: Object,
  user_id?: String
}
```

## Demo Automation with Playwright

Run the automated demo script:

```bash
# Ensure server is running on 127.0.0.1:5000
python scripts/playwright_demo.py
```

The script will:
1. Register/login a test user
2. Upload sample CSV files
3. Run the matching workflow
4. Generate a PDF report
5. Open the PDF and test the embedded link
6. Take a screenshot
7. Save artifacts to `artifacts/` directory

## Troubleshooting

### Common Issues

**1. MongoDB Connection Error**
```
pymongo.errors.ServerSelectionTimeoutError
```
- Ensure MongoDB is running
- Check MONGO_URI environment variable
- Verify MongoDB is listening on localhost:27017

**2. Port 5000 Already in Use**
```
OSError: [Errno 48] Address already in use
```
- Kill existing process: `netstat -ano | findstr :5000` then `taskkill /PID <PID> /F`
- Or change port in `server/config.py`

**3. PyQt5 Import Error**
```
ImportError: No module named 'PyQt5'
```
- Ensure virtual environment is activated
- Reinstall PyQt5: `pip install --force-reinstall PyQt5`

**4. File Upload Fails**
```
413 Request Entity Too Large
```
- Check file size (max 16MB)
- Verify file format (CSV/XLSX only)

**5. Playwright Browser Not Found**
```
playwright._impl._api_types.Error: Executable doesn't exist
```
- Run: `playwright install chromium`

### Debug Mode

Enable debug mode by setting environment variable:
```bash
set DEBUG=true
```

### Logs

- Server logs: Console output from `python server/app.py`
- Desktop logs: Console output from `python desktop/main.py`
- Database logs: MongoDB logs (check MongoDB installation directory)

## Development Notes

### Code Style
- Follow PEP 8 for Python code
- Use type hints where appropriate
- Add docstrings to functions and classes
- Keep functions focused and small

### Testing
- Manual testing via desktop application
- API testing via Playwright demo
- Database testing via MongoDB Compass

### Performance
- Database indexes are automatically created
- File uploads limited to 16MB
- Pagination implemented for large datasets
- Background processing for file operations

## Security Considerations

⚠️ **This is a demo application. Do not use in production without proper security measures:**

- Change default SECRET_KEY
- Implement proper password policies
- Add input validation and sanitization
- Use HTTPS in production
- Implement rate limiting
- Add proper error handling
- Use environment-specific configurations

## License

This is a demonstration project. Feel free to use and modify as needed.

## Support

For questions or issues:
1. Check this README for common solutions
2. Review console logs for error messages
3. Verify all prerequisites are installed
4. Ensure MongoDB and Flask server are running

---

**Happy Reconciling! 🎉**
