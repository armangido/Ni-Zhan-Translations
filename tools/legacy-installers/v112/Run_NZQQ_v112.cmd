@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
 echo Python 3.10 or newer is required.
 pause
 exit /b 1
)
echo.
echo NZQQ v112 - SHORT SKILLS NAMES (SHARED ITEM CATALOG)
echo --------------------------------------------------
echo Changes 19 item-name fields across 17 names.
echo Important: inventory and item details may show shorter names too.
echo Does not translate six Skills tabs or adjust UI field sizes.
echo A verified backup will be kept in NZQQ_v112_Backups.
echo.
echo [1] Scan only - safe while TGame is open
echo [2] Apply - EXIT TGame completely before using
echo [3] Restore originals - EXIT TGame before using
echo [4] Exit
echo.
set /p ACTION=Choose 1,2,3,4:
if "%ACTION%"=="1" (
 python "%~dp0nzqq_skills_short_names_v112.py" --scan
) else if "%ACTION%"=="2" (
 python "%~dp0nzqq_skills_short_names_v112.py" --apply
) else if "%ACTION%"=="3" (
 python "%~dp0nzqq_skills_short_names_v112.py" --restore
) else (
 exit /b 0
)
echo.
pause
