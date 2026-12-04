@echo off
chcp 65001 >nul

set "MYSQLADMIN=C:\Users\makak\mysql\mysql-8.4.9\PFiles64\MySQL\MySQL Server 8.4\bin\mysqladmin.exe"
set "ADMINCNF=C:\Users\makak\mysql\admin.cnf"

"%MYSQLADMIN%" --defaults-file="%ADMINCNF%" shutdown
if errorlevel 1 (
    echo Не удалось остановить MySQL. Возможно, сервер уже остановлен.
) else (
    echo MySQL остановлен.
)
