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
echo NI ZHAN v119 - POST-v108 UI TEXT FIT FIXES
echo ---------------------------------------------------------
echo 19 exact source-guarded text replacements in 3 UI packages.
echo Fixes short tabs and field labels in Mutation, Character Info
echo and Imprint. Leaves v111 and v112 untouched.
echo.
echo This does NOT yet fix: Skills Chinese tabs, weapon's mixed
echo speed label, artwork, or geometry of vertical fields.
echo.
echo [1] Scan only (safe while game runs)
echo [2] Apply v119 (EXIT TGame.exe first)
echo [3] Restore v119 to post-v108 files (EXIT TGame.exe first)
echo [4] Exit
echo.
set /p ACTION=Choose 1,2,3,4:
if "%ACTION%"=="1" (
 python "%~dp0nzqq_ui_fit_patch_v119.py" --scan
) else if "%ACTION%"=="2" (
 python "%~dp0nzqq_ui_fit_patch_v119.py" --apply
) else if "%ACTION%"=="3" (
 python "%~dp0nzqq_ui_fit_patch_v119.py" --restore
) else (
 exit /b 0
)
echo.
echo IMPORTANT: Restore v119 BEFORE running v108 --restore.
echo Keep both v108 and v119 backup folders.
pause
