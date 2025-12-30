# agendar_tarefa.ps1
Write-Host "📅 AGENDANDO TAREFA AUTOMÁTICA NO WINDOWS" -ForegroundColor Cyan
Write-Host ""

$taskName = "SistemaEditaisSaude"
$scriptPath = "C:\Users\MIni PC\OneDrive\Documentos\licitacoes_saude\producao_automatica.py"
$workingDir = "C:\Users\MIni PC\OneDrive\Documentos\licitacoes_saude"
$pythonPath = "$workingDir\venv\Scripts\python.exe"

# Verificar se já existe
$existingTask = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($existingTask) {
    Write-Host "⚠️  Tarefa já existe. Atualizando..." -ForegroundColor Yellow
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
}

# Criar ação
$action = New-ScheduledTaskAction `
    -Execute $pythonPath `
    -Argument "$scriptPath --once" `
    -WorkingDirectory $workingDir

# Criar trigger (executar a cada 6 horas, das 8h às 20h)
$trigger = New-ScheduledTaskTrigger `
    -Daily `
    -At "8:00AM" `
    -RepetitionInterval (New-TimeSpan -Hours 6) `
    -RepetitionDuration (New-TimeSpan -Hours 12)

# Configurar para rodar mesmo sem usuário logado
$principal = New-ScheduledTaskPrincipal `
    -UserId "SYSTEM" `
    -LogonType ServiceAccount `
    -RunLevel Highest

# Configurações
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 5)

# Registrar tarefa
Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger $trigger `
    -Principal $principal `
    -Settings $settings `
    -Force

Write-Host "✅ Tarefa agendada com sucesso!" -ForegroundColor Green
Write-Host ""
Write-Host "📋 DETALHES DA TAREFA:" -ForegroundColor Yellow
Write-Host "   Nome: $taskName" -ForegroundColor White
Write-Host "   Execução: Diária das 8h às 20h" -ForegroundColor White
Write-Host "   Intervalo: A cada 6 horas" -ForegroundColor White
Write-Host "   Python: $pythonPath" -ForegroundColor White
Write-Host "   Script: $scriptPath" -ForegroundColor White
Write-Host ""
Write-Host "🔧 PARA VER/EDITAR:" -ForegroundColor Cyan
Write-Host "   • Abra 'Agendador de Tarefas' do Windows" -ForegroundColor White
Write-Host "   • Procure por 'SistemaEditaisSaude'" -ForegroundColor White
Write-Host ""
Write-Host "📊 PARA EXECUTAR AGORA:" -ForegroundColor Cyan
Write-Host "   python producao_automatica.py --once" -ForegroundColor White
Write-Host ""
pause
