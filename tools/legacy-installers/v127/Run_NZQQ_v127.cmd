@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
 echo Python 3.10+ and cryptography are required.
 pause
 exit /b 1
)
echo.
echo NZQQ v127 - OPTIONAL RANK NAME TRANSLATION
echo =================================================
echo 100 names, levels 1-100, using candidate English names.
echo Source is shared; rank titles elsewhere may change too.
echo Does NOT fix undefined tabs or Rank Chart layout.
echo.
echo [1] Read-only scan (game may be open)
echo [2] Apply (CLOSE TGame.exe first)
echo [3] Restore original ranks (CLOSE TGame.exe first)
echo [4] Exit
echo.
set /p CHOICE=Choose 1-4:
if "%CHOICE%"=="1" (
 python "%~dp0nzqq_rank_names_optional_v127.py" --scan
) else if "%CHOICE%"=="2" (
 python "%~dp0nzqq_rank_names_optional_v127.py" --apply
) else if "%CHOICE%"=="3" (
 python "%~dp0nzqq_rank_names_optional_v127.py" --restore
) else (
 exit /b 0
)
echo.
echo Keep NZQQ_v127_Backups and do not modify the installed file manually.
pause
