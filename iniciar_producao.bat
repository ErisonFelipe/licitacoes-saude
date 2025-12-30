# iniciar_producao.bat - Para Windows
@echo off
chcp 65001 > nul
echo.
echo ========================================
echo   SISTEMA DE EDITAIS - PRODUCAO
echo ========================================
echo.

REM Verificar se o ambiente virtual existe
if not exist "venv\Scripts\activate.bat" (
    echo [ERRO] Ambiente virtual nao encontrado!
    echo Execute: python -m venv venv
    pause
    exit /b 1
)

REM Ativar ambiente virtual
call venv\Scripts\activate.bat

REM Verificar dependencias
python -c "import gspread, requests" 2>nul
if errorlevel 1 (
    echo [ERRO] Dependencias faltando!
    echo Instale com: pip install -r requirements.txt
    pause
    exit /b 1
)

REM Verificar arquivo .env
if not exist ".env" (
    echo [AVISO] Arquivo .env nao encontrado
    copy .env.example .env
    echo Copiado .env.example para .env
    echo Edite o arquivo .env com suas configuracoes
    pause
)

REM Iniciar sistema
echo.
echo ========================================
echo   INICIANDO SISTEMA DE PRODUCAO
echo ========================================
echo.
echo Sistema configurado para executar a cada 6 horas
echo Pressione Ctrl+C para parar
echo.
echo Logs sendo salvos em: logs/producao.log
echo.

REM Executar sistema
python producao_automatica.py --intervalo 6

REM Se chegar aqui, o sistema foi encerrado
echo.
echo ========================================
echo   SISTEMA ENCERRADO
echo ========================================
echo.
pause
