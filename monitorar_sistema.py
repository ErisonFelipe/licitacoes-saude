# monitorar_sistema.py
import os
import sys
from datetime import datetime
from pathlib import Path
import gspread
from google.oauth2.service_account import Credentials
from dotenv import load_dotenv

load_dotenv()

print("""
╔══════════════════════════════════════════════════╗
║         📊 MONITOR DO SISTEMA - SAÚDE           ║
║        Verificação Completa de Status           ║
╚══════════════════════════════════════════════════╝
""")

# Verificar Google Sheets
planilha_id = os.getenv('GOOGLE_SHEETS_ID')
if not planilha_id:
    print("❌ Google Sheets não configurado")
    sys.exit(1)

print(f"📅 {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
print(f"🔗 Planilha: https://docs.google.com/spreadsheets/d/{planilha_id}")
print()

# 1. Verificar conexão com Google Sheets
print("1. 🔗 VERIFICANDO CONEXÃO GOOGLE SHEETS...")
try:
    creds = Credentials.from_service_account_file('credenciais.json', 
        scopes=['https://www.googleapis.com/auth/spreadsheets'])
    client = gspread.authorize(creds)
    planilha = client.open_by_key(planilha_id)
    
    print(f"   ✅ Conectado: {planilha.title}")
    
    # Verificar abas
    abas = planilha.worksheets()
    print(f"   📄 Abas encontradas: {len(abas)}")
    for aba in abas:
        print(f"     • {aba.title}: {aba.row_count} linhas")
    
except Exception as e:
    print(f"   ❌ Erro: {e}")

print()

# 2. Verificar arquivos do sistema
print("2. 📁 VERIFICANDO ARQUIVOS DO SISTEMA...")
arquivos_importantes = [
    ('.env', 'Configurações'),
    ('credenciais.json', 'Credenciais Google'),
    ('requirements.txt', 'Dependências'),
    ('logs/producao.log', 'Logs de produção')
]

for arquivo, desc in arquivos_importantes:
    if Path(arquivo).exists():
        tamanho = Path(arquivo).stat().st_size
        print(f"   ✅ {desc}: {arquivo} ({tamanho:,} bytes)")
    else:
        print(f"   ⚠️  {desc}: {arquivo} - NÃO ENCONTRADO")

print()

# 3. Verificar dependências
print("3. 📦 VERIFICANDO DEPENDÊNCIAS...")
try:
    import pandas, requests, gspread, schedule, sklearn
    print("   ✅ Todas as dependências OK")
except ImportError as e:
    print(f"   ❌ Falta: {e}")

print()

# 4. Verificar dados na planilha
print("4. 📊 VERIFICANDO DADOS NA PLANILHA...")
try:
    aba = planilha.worksheet("Editais")
    dados = aba.get_all_values()
    
    if len(dados) > 1:
        total = len(dados) - 1
        print(f"   ✅ {total} editais registrados")
        
        # Últimos registros
        print(f"   📋 Últimos 3 registros:")
        for linha in dados[-3:]:
            if dados.index(linha) == 0:
                continue  # Pular cabeçalho
            print(f"     • {linha[1][:40]}...")
        
        # Por categoria
        categorias = {}
        for linha in dados[1:]:
            if len(linha) > 6:
                cat = linha[6]
                if cat:
                    categorias[cat] = categorias.get(cat, 0) + 1
        
        if categorias:
            print(f"   🏷️  Distribuição por categoria:")
            for cat, qtd in categorias.items():
                print(f"     • {cat}: {qtd}")
    
    else:
        print("   📭 Planilha vazia - aguardando primeira execução")
        
except Exception as e:
    print(f"   ❌ Erro: {e}")

print()

# 5. Recomendações
print("5. 🎯 RECOMENDAÇÕES DO SISTEMA:")

# Verificar última execução
log_file = Path("logs/producao.log")
if log_file.exists():
    ultima_modificacao = datetime.fromtimestamp(log_file.stat().st_mtime)
    idade = (datetime.now() - ultima_modificacao).total_seconds() / 3600
    
    if idade < 1:
        print("   ✅ Sistema executado recentemente")
    elif idade < 6:
        print(f"   ⚠️  Última execução há {int(idade)} horas")
    else:
        print(f"   ❌ Sistema inativo há {int(idade)} horas")
        print("     Execute: python producao_automatica.py --once")
else:
    print("   📭 Logs não encontrados")

print(f"""
🔧 COMANDOS DISPONÍVEIS:
   • Produção contínua: python producao_automatica.py --intervalo 6
   • Execução única: python producao_automatica.py --once
   • Demonstração: python sistema_completo_demo.py
   • Ver dados: python verificar_planilha.py

📊 DASHBOARD:
   • Acesse: https://docs.google.com/spreadsheets/d/{planilha_id}
""")

print("=" * 60)
