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
echo NZQQ v122 - SKILLS STANDARD HEROINE ITEM NAME (post-v112)
echo --------------------------------------------------------
echo Target: Item ID 101870, Icon 3001511, name Heroine (Std.)
echo Changes ONE encrypted item catalog field, NOT the v120 buff tip.
echo The same item name may appear in other game screens.
echo.
echo [1] Read-only scan - works while game is running
echo [2] Apply - EXIT TGame.exe first
echo [3] Restore to post-v112 catalog - EXIT TGame.exe first
echo [4] Exit
echo.
set /p N=Choose 1/2/3/4:
if "%N%"=="1" (
 python "%~dp0nzqq_skills_standard_hero_item_v122.py" --scan
) else if "%N%"=="2" (
 python "%~dp0nzqq_skills_standard_hero_item_v122.py" --apply
) else if "%N%"=="3" (
 python "%~dp0nzqq_skills_standard_hero_item_v122.py" --restore
) else (
 exit /b 0
)
echo.
echo Keep NZQQ_v122_Backups. Restore v122 BEFORE restoring v112.
pause
