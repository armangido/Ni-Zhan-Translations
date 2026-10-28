@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
 echo Python 3.10+ with cryptography is required.
 pause
 exit /b 1
)
echo.
echo ====================================================
echo NZQQ v128 - OPTIONAL NEXT ONE-LOGIN TRANSLATION RUN
echo ====================================================
echo Applies v122: Heroine (Std.) card item name
echo and v127: 100 provisional English rank names.
echo Does NOT solve rank-chart undefined tabs or title overlap.
echo Existing v108-v121 patches remain untouched.
echo.
echo [1] Scan only (game may be open)
echo [2] Apply both (EXIT TGame.exe first)
echo [3] Restore both (EXIT TGame.exe first)
echo [4] Status
echo [5] Exit
echo.
set /p C=Choose 1-5:
if "%C%"=="1" (
 python "%~dp0nzqq_apply_next_once_v128.py" --scan
) else if "%C%"=="2" (
 python "%~dp0nzqq_apply_next_once_v128.py" --apply
) else if "%C%"=="3" (
 python "%~dp0nzqq_apply_next_once_v128.py" --restore
) else if "%C%"=="4" (
 python "%~dp0nzqq_apply_next_once_v128.py" --status
) else (
 exit /b 0
)
echo.
echo Keep both v122 and v127 backup folders. Test once in game.
pause
