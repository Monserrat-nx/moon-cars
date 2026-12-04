@echo off
REM =========================================================
REM  MOON-CARS - INICIAR TODO CON DOBLE CLIC
REM  1. Enciende MySQL de XAMPP (si no estaba encendido)
REM  2. Crea la base de datos "carros" si no existe
REM  3. Abre el navegador en http://localhost:8080
REM  4. Arranca la pagina (servidor Flask)
REM =========================================================

title Moon-cars

REM Carpeta donde esta instalado XAMPP (cambiala si es otra)
set XAMPP=C:\xamppp

REM Carpeta de este proyecto (donde esta este archivo)
set PROYECTO=%~dp0
cd /D "%PROYECTO%"

set MYSQL=%XAMPP%\mysql\bin\mysql.exe
set MYSQLADMIN=%XAMPP%\mysql\bin\mysqladmin.exe
set PYTHON=%PROYECTO%.carros\Scripts\python.exe

if not exist "%MYSQL%" (
    echo [ERROR] No se encontro XAMPP en %XAMPP%
    echo Abre este archivo con el Bloc de notas y corrige la linea "set XAMPP=".
    pause
    exit /b 1
)

if not exist "%PYTHON%" (
    echo [ERROR] No se encontro el entorno virtual .carros
    echo Crealo con:  python -m venv .carros
    echo y despues:   .carros\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)


REM ---------- 1. MySQL ----------
"%MYSQLADMIN%" -u root ping >nul 2>&1
if %errorlevel%==0 (
    echo [OK] MySQL ya estaba encendido.
    goto mysql_ok
) else (
    echo Encendiendo MySQL de XAMPP...
    start "MySQL - no cerrar" /min "%XAMPP%\mysql_start.bat"

    for /l %%i in (1,1,30) do (
        timeout /t 1 /nobreak >nul
        "%MYSQLADMIN%" -u root ping >nul 2>&1 && goto mysql_listo
    )

    echo [ERROR] MySQL no encendio. Abre el panel de XAMPP y dale Start a MySQL.
    pause
    exit /b 1
)
:mysql_listo
echo [OK] MySQL encendido.
:mysql_ok


REM ---------- 2. Base de datos ----------
"%MYSQL%" -u root -e "USE carros" >nul 2>&1
if %errorlevel%==0 (
    echo [OK] La base de datos carros ya existe.
) else (
    echo Creando la base de datos carros con database\carros.sql ...
    "%MYSQL%" -u root --default-character-set=utf8mb4 < "database\carros.sql"
    if errorlevel 1 (
        echo [ERROR] No se pudo importar database\carros.sql
        pause
        exit /b 1
    )
    echo [OK] Base de datos creada con los datos de prueba.
)


REM ---------- 3 y 4. Navegador y pagina ----------
echo.
echo =========================================================
echo   Moon-cars esta en:  http://localhost:8080
echo.
echo   Administrador:  admin@mooncars.com     /  Admin123!
echo   Empleado:       empleado@mooncars.com  /  Empleado123!
echo   Cliente:        cliente@mooncars.com   /  Cliente123!
echo.
echo   Para APAGAR la pagina cierra esta ventana (o Ctrl + C).
echo =========================================================
echo.

REM Abrir el navegador unos segundos despues, cuando Flask ya este listo
start "" /min cmd /c "timeout /t 3 /nobreak >nul & start http://localhost:8080"

"%PYTHON%" python.py

echo.
echo La pagina se detuvo.
pause
