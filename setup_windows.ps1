# Windows PowerShell Setup Script for Payment Reconciliation Demo
# Run this script in VS Code PowerShell terminal

Write-Host "🚀 Setting up Payment Reconciliation Demo for Windows..." -ForegroundColor Green

# Step 1: Rename env.example to .env
if (Test-Path "env.example") {
    Write-Host "✅ Renaming env.example to .env..." -ForegroundColor Yellow
    Rename-Item "env.example" ".env"
    Write-Host "✅ Environment file created!" -ForegroundColor Green
} else {
    Write-Host "❌ env.example file not found!" -ForegroundColor Red
    exit 1
}

# Step 2: Create virtual environment
Write-Host "✅ Creating virtual environment..." -ForegroundColor Yellow
python -m venv venv

# Step 3: Activate virtual environment
Write-Host "✅ Activating virtual environment..." -ForegroundColor Yellow
& "venv\Scripts\Activate.ps1"

# Step 4: Install dependencies
Write-Host "✅ Installing dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt

# Step 5: Display next steps
Write-Host ""
Write-Host "🎉 Setup completed successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "🔧 CRITICAL NEXT STEP:" -ForegroundColor Red
Write-Host "   1. Open .env file in VS Code"
Write-Host "   2. Replace MONGO_URI=mongodb://localhost:27017/ with YOUR database connection string"
Write-Host ""
Write-Host "🚀 To run the application:" -ForegroundColor Cyan
Write-Host "   Terminal 1: python server/app.py"
Write-Host "   Terminal 2: python desktop/main.py"
Write-Host ""
Write-Host "📁 Test files are in data\ folder" -ForegroundColor Yellow
