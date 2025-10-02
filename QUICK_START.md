# Quick Start Guide - Windows VS Code PowerShell

## 🚀 Ready-to-Run Setup for Windows (5 minutes)

### 1. Setup Environment File
```powershell
# In VS Code PowerShell terminal
# Rename the ready-to-use environment file
Rename-Item env.example .env
```
**✅ Done! The .env file already has secure keys.**

**🔧 IMPORTANT: Edit `.env` file and replace `MONGO_URI` with your database connection string!**

### 2. Install Dependencies
```powershell
# Create virtual environment
python -m venv venv

# Activate virtual environment (Windows PowerShell)
venv\Scripts\Activate.ps1

# Install packages
pip install -r requirements.txt
```

### 3. Database Setup
- **Use your existing database connection**
- **Edit `.env` file**: Replace `MONGO_URI=mongodb://localhost:27017/` with your connection string
- **Example**: `MONGO_URI=mongodb+srv://username:password@cluster.mongodb.net/`

### 4. Run the Application
```powershell
# Terminal 1 - Start Backend (in VS Code PowerShell)
python server/app.py

# Terminal 2 - Start Desktop App (new PowerShell terminal)
python desktop/main.py
```

### 5. Test the App
1. Register a new user in the desktop app
2. Upload the sample files from `data\` folder
3. Run the workflow and see results!

---

## 🔧 **CRITICAL: Database Configuration**

**Before running, you MUST update your database connection:**

1. **Open `.env` file in VS Code**
2. **Find this line**: `MONGO_URI=mongodb://localhost:27017/`
3. **Replace with YOUR database connection string**

**Common formats:**
```
# Local MongoDB
MONGO_URI=mongodb://localhost:27017/

# MongoDB Atlas (Cloud)
MONGO_URI=mongodb+srv://username:password@cluster.mongodb.net/

# MongoDB with authentication
MONGO_URI=mongodb://username:password@host:port/

# Your custom connection string
MONGO_URI=your-database-connection-string-here
```

## 📝 What's Pre-configured:

- ✅ **Secure Keys**: Cryptographically generated SECRET_KEY and JWT_SECRET_KEY
- ✅ **Windows Compatibility**: PowerShell commands and Windows paths
- ✅ **File Paths**: Upload and report directories set up
- ✅ **Debug Mode**: Enabled for development
- ✅ **Security**: .gitignore protects sensitive files

## 🚨 **Windows-Specific Notes:**

- ✅ Use `python` (not `python3`) in PowerShell
- ✅ Use `venv\Scripts\Activate.ps1` for activation
- ✅ Use `Rename-Item` instead of `mv`
- ✅ File paths use Windows backslashes where needed

That's it! Your Payment Reconciliation Demo is ready for Windows! 🎉
