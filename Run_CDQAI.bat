@echo off
REM CDQAI file version: 2.6.2
setlocal
cd /d "%~dp0"
set /p CDQAI_VERSION=<VERSION
powershell -NoProfile -Command "Write-Host ' ###  ####   ###   ###  #####' -ForegroundColor Blue; Write-Host '#     #   # #   # #   #   #  ' -ForegroundColor Blue; Write-Host '#     #   # #   # #####   #  ' -ForegroundColor Blue; Write-Host '#     #   # #  ## #   #   #  ' -ForegroundColor Blue; Write-Host ' ###  ####   ###\ #   # #####' -ForegroundColor Blue; Write-Host ''; Write-Host '============================================================' -ForegroundColor Green; Write-Host 'Crash Data Quality Artificial Intelligence (CDQAI)' -ForegroundColor Green; Write-Host ('Version ' + $env:CDQAI_VERSION) -ForegroundColor Green; Write-Host ('Copyright (c) Paul Ross, ' + (Get-Date -Format yyyy)) -ForegroundColor Green; Write-Host 'Date Last Updated: December 15, 2026' -ForegroundColor Green; Write-Host '============================================================' -ForegroundColor Green"
echo.
set "CDQAI_PYTHON="
set "CDQAI_PYTHON_ARGS="
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" --version >nul 2>&1
  if not errorlevel 1 set "CDQAI_PYTHON=.venv\Scripts\python.exe"
)
if not defined CDQAI_PYTHON (
  where py >nul 2>&1
  if not errorlevel 1 (
    py -3.14 --version >nul 2>&1
    if not errorlevel 1 (
      set "CDQAI_PYTHON=py"
      set "CDQAI_PYTHON_ARGS=-3.14"
    )
  )
)
if not defined CDQAI_PYTHON (
  powershell -NoProfile -Command "Write-Host 'No working Python runtime found. Repair .venv or install Python 3.14.' -ForegroundColor Red"
  pause
  exit /b 1
)
powershell -NoProfile -Command "Write-Host ('Python runtime: ' + $env:CDQAI_PYTHON + ' ' + $env:CDQAI_PYTHON_ARGS) -ForegroundColor Green"
%CDQAI_PYTHON% %CDQAI_PYTHON_ARGS% tools\ensure_dependencies.py --quiet
if errorlevel 1 (
  echo.
  powershell -NoProfile -Command "Write-Host 'A required package could not be installed. Review the error above.' -ForegroundColor Red"
  pause
  exit /b 1
)
powershell -NoProfile -Command "Write-Host 'All declared runtime dependencies are available.' -ForegroundColor Green"
%CDQAI_PYTHON% %CDQAI_PYTHON_ARGS% tools\release_version.py --check --quiet
if errorlevel 1 (
  powershell -NoProfile -Command "Write-Host 'Release files are inconsistent. See docs\RELEASE_PREFLIGHT.md.' -ForegroundColor Red"
  pause
  exit /b 1
)
powershell -NoProfile -Command "Write-Host 'Release file versions are synchronized.' -ForegroundColor Green"
for /f %%T in ('powershell -NoProfile -Command "[Diagnostics.Stopwatch]::GetTimestamp()"') do set "CDQAI_START_TICKS=%%T"
%CDQAI_PYTHON% %CDQAI_PYTHON_ARGS% tools\run_with_timer.py -- %CDQAI_PYTHON% %CDQAI_PYTHON_ARGS% run_cdqai.py --run-all --dated-output
set "CDQAI_RUN_STATUS=FAILED"
if errorlevel 1 (
  echo.
  powershell -NoProfile -Command "Write-Host ('CDQAI Version ' + $env:CDQAI_VERSION + ' failed. Review the log in the logs subfolder of its dated output folder.') -ForegroundColor Red"
) else (
  set "CDQAI_RUN_STATUS=SUCCESS"
)
echo.
for /f %%T in ('powershell -NoProfile -Command "[Diagnostics.Stopwatch]::GetTimestamp()"') do set "CDQAI_END_TICKS=%%T"
powershell -NoProfile -Command "$elapsed = [TimeSpan]::FromSeconds(([double]$env:CDQAI_END_TICKS - [double]$env:CDQAI_START_TICKS) / [Diagnostics.Stopwatch]::Frequency); $runtime = $elapsed.ToString('d\.hh\:mm\:ss'); if ($env:CDQAI_RUN_STATUS -eq 'SUCCESS') { Write-Host ('Run Successful - Runtime: ' + $runtime) -ForegroundColor Green } else { Write-Host ('Run Failed - Runtime: ' + $runtime) -ForegroundColor Red }; Add-Type -AssemblyName System.Windows.Forms; Add-Type -AssemblyName System.Drawing; $log = Get-ChildItem -Path (Join-Path (Get-Location).Path 'outputs') -Filter '*.log' -Recurse -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1; $dashboard = Get-ChildItem -Path (Join-Path (Get-Location).Path 'outputs') -Filter 'dashboard.html' -Recurse -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1; $successful = $env:CDQAI_RUN_STATUS -eq 'SUCCESS'; $resultText = if ($successful) { 'successful' } else { 'failed' }; $form = New-Object System.Windows.Forms.Form; $form.Text = 'CDQAI Run ' + $env:CDQAI_RUN_STATUS; $form.Size = New-Object System.Drawing.Size(420,190); $form.StartPosition = 'CenterScreen'; $form.FormBorderStyle = 'FixedDialog'; $form.MaximizeBox = $false; $form.MinimizeBox = $false; $label = New-Object System.Windows.Forms.Label; $label.Location = New-Object System.Drawing.Point(20,20); $label.Size = New-Object System.Drawing.Size(360,55); $label.Text = 'The CDQAI run was ' + $resultText + '.' + [Environment]::NewLine + 'Runtime: ' + $runtime; $form.Controls.Add($label); $primaryText = if ($successful -and $dashboard) { 'Open Dashboard' } elseif ($log) { 'Open Log' } else { 'Close' }; $primary = New-Object System.Windows.Forms.Button; $primary.Text = $primaryText; $primary.Size = New-Object System.Drawing.Size(160,35); $primary.Location = New-Object System.Drawing.Point(20,105); $primary.DialogResult = [System.Windows.Forms.DialogResult]::OK; $form.AcceptButton = $primary; $form.Controls.Add($primary); $close = New-Object System.Windows.Forms.Button; $close.Text = 'Close'; $close.Size = New-Object System.Drawing.Size(160,35); $close.Location = New-Object System.Drawing.Point(220,105); $close.DialogResult = [System.Windows.Forms.DialogResult]::Cancel; $form.CancelButton = $close; $form.Controls.Add($close); $answer = $form.ShowDialog(); if ($answer -eq [System.Windows.Forms.DialogResult]::OK) { if ($successful -and $dashboard) { Start-Process -FilePath $dashboard.FullName } elseif ($log) { Start-Process -FilePath $log.FullName } }"
if "%CDQAI_RUN_STATUS%"=="FAILED" (
  pause
  exit /b 1
)
echo Dashboard and reports are in the dated output folder shown above.
pause
