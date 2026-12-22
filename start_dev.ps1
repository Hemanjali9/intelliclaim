# Start Expense Claim Auditor (Backend + Frontend) on Windows PowerShell
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting Flask Backend on http://127.0.0.1:5000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; python app.py"

Write-Host "Starting Vite Frontend on http://localhost:5173 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm run dev"
