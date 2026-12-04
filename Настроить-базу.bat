@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "MYSQL=C:\Users\makak\mysql\mysql-8.4.9\PFiles64\MySQL\MySQL Server 8.4\bin\mysql.exe"
set "ADMINCNF=C:\Users\makak\mysql\admin.cnf"

call start-mysql.bat
if errorlevel 1 goto :error

"%MYSQL%" --defaults-file="%ADMINCNF%" < "sql\create_database.sql"
if errorlevel 1 goto :error

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" setup_db.py
) else (
    py setup_db.py
)
if errorlevel 1 goto :error

echo.
echo База данных и тестовые записи готовы.
pause
exit /b 0

:error
echo.
echo Не удалось настроить базу данных. Проверьте сообщения выше.
pause
exit /b 1
