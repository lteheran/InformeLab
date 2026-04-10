@echo off
REM ============================================================
REM InformeLab — Script de empaquetado con PyInstaller
REM Genera: dist/InformeLab.exe (ejecutable monolítico)
REM ============================================================

echo.
echo ========================================
echo  InformeLab - Empaquetado como .exe
echo ========================================
echo.

REM Verificar que Python está instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no encontrado. Instale Python 3.11+ y agregue al PATH.
    pause
    exit /b 1
)

REM Instalar dependencias
echo [1/3] Instalando dependencias...
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Fallo al instalar dependencias.
    pause
    exit /b 1
)

REM Instalar PyInstaller
echo [2/3] Verificando PyInstaller...
pip install pyinstaller
if errorlevel 1 (
    echo [ERROR] Fallo al instalar PyInstaller.
    pause
    exit /b 1
)

REM Empaquetar
echo [3/3] Empaquetando aplicacion...
pyinstaller ^
    --onefile ^
    --windowed ^
    --name InformeLab ^
    --add-data "assets;assets" ^
    --add-data "modules;modules" ^
    --hidden-import=reportlab.pdfgen ^
    --hidden-import=reportlab.platypus ^
    --hidden-import=reportlab.lib.pagesizes ^
    --hidden-import=scipy.stats ^
    --hidden-import=scipy.stats._tukey_hsd ^
    --hidden-import=scipy.stats._stats_py ^
    --hidden-import=openpyxl ^
    --hidden-import=numpy ^
    --hidden-import=matplotlib ^
    --hidden-import=matplotlib.backends.backend_agg ^
    --collect-submodules=reportlab ^
    --collect-submodules=scipy ^
    main.py

if errorlevel 1 (
    echo.
    echo [ERROR] Fallo al empaquetar. Revise los errores anteriores.
    pause
    exit /b 1
)

echo.
echo ========================================
echo  Empaquetado exitoso!
echo  Ejecutable: dist\InformeLab.exe
echo ========================================
echo.
pause
