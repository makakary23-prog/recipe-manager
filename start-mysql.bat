@echo off
chcp 65001 >nul
setlocal

set "MYSQLD=C:\Users\makak\mysql\mysql-8.4.9\PFiles64\MySQL\MySQL Server 8.4\bin\mysqld.exe"
set "MYINI=C:\Users\makak\mysql\my.ini"

netstat -ano | findstr /r /c:":3306 .*LISTENING" >nul 2>&1
if not errorlevel 1 (
    echo MySQL уже запущен на порту 3306.
    exit /b 0
)

powershell -NoProfile -WindowStyle Hidden -Command "Start-Process -FilePath '%MYSQLD%' -ArgumentList '--defaults-file=%MYINI%' -WindowStyle Hidden"
timeout /t 5 /nobreak >nul

netstat -ano | findstr /r /c:":3306 .*LISTENING" >nul 2>&1
if errorlevel 1 (
    echo Не удалось запустить MySQL.
    echo Проверьте журнал: C:\Users\makak\mysql\mysql-error.log
    exit /b 1
)

echo MySQL запущен на порту 3306.
