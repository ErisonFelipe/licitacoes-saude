# iniciar_producao.ps1 - Script para iniciar em produção
Write-Host "=== INICIAR SISTEMA EM PRODUÇÃO ===" -ForegroundColor Cyan
Write-Host ""

# Verificar ambiente
if (!(Test-Path "venv\Scripts\activate")) {
    Write-Host "❌ Ambiente virtual não encontrado" -ForegroundColor Red
    exit 1
}

# Ativar ambiente virtual
Write-Host "🔧 Ativando ambiente virtual..." -ForegroundColor Yellow
.\venv\Scripts\activate

# Verificar dependências
Write-Host "📦 Verificando dependências..." -ForegroundColor Yellow
python -c "
try:
    import pandas, requests, schedule
    print('✅ Dependências OK')
except ImportError as e:
    print(f'❌ Falta: {e}')
    print('Instale com: pip install -r requirements.txt')
"

# Iniciar sistema
Write-Host ""
Write-Host "🚀 Iniciando sistema de editais..." -ForegroundColor Green
Write-Host "📊 Modo: Produção" -ForegroundColor White
Write-Host "⏰ Intervalo: 6 horas" -ForegroundColor White
Write-Host ""
Write-Host "📌 Pressione Ctrl+C para parar" -ForegroundColor Yellow
Write-Host "📁 Logs: logs/sistema.log" -ForegroundColor White
Write-Host "💾 Dados: data/output/" -ForegroundColor White
Write-Host ""

# Executar sistema
python sistema_api.py --modo prod --intervalo 6
