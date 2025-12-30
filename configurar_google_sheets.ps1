# configurar_google_sheets.ps1
Write-Host "=== CONFIGURAÇÃO GOOGLE SHEETS ===" -ForegroundColor Cyan
Write-Host ""

# Verificar arquivos necessários
$arquivos_necessarios = @(
    ".env",
    "credenciais.json",
    "src/dados/google_sheets_real.py"
)

foreach ($arquivo in $arquivos_necessarios) {
    if (Test-Path $arquivo) {
        Write-Host "✓ $arquivo" -ForegroundColor Green
    } else {
        Write-Host "✗ $arquivo - FALTANDO" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "1. Edite o arquivo .env e adicione:" -ForegroundColor Yellow
Write-Host "   GOOGLE_SHEETS_ID=SEU_ID_AQUI" -ForegroundColor Yellow
Write-Host ""
Write-Host "2. Teste a conexão:" -ForegroundColor Yellow
Write-Host "   python testar_google_sheets.py" -ForegroundColor White
Write-Host ""
Write-Host "3. Execute o sistema completo:" -ForegroundColor Yellow
Write-Host "   python src/main_completo.py --modo dev --once" -ForegroundColor White
Write-Host ""
pause
