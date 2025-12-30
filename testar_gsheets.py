# testar_gsheets.py
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

print("=== TESTE DE GOOGLE SHEETS ===")
print()

# Verificar configurações
print("🔍 Verificando configurações...")
planilha_id = os.getenv('GOOGLE_SHEETS_ID')
creds_file = os.getenv('GOOGLE_SHEETS_CREDENTIALS_FILE', 'credenciais.json')

print(f"   ID da planilha: {planilha_id}")
print(f"   Arquivo credenciais: {creds_file}")

if not planilha_id or planilha_id == 'COLE_O_ID_DA_SUA_PLANILHA_AQUI':
    print("❌ ID da planilha não configurado!")
    print("   Edite o arquivo .env e adicione GOOGLE_SHEETS_ID")
    sys.exit(1)

if not Path(creds_file).exists():
    print(f"❌ Arquivo de credenciais não encontrado: {creds_file}")
    print("   Baixe o JSON do Google Cloud Console")
    sys.exit(1)

print("✅ Configurações OK")

# Testar importações
print("\n🔧 Testando importações...")
try:
    import gspread
    from google.oauth2.service_account import Credentials
    print("✅ gspread e google-auth OK")
except ImportError as e:
    print(f"❌ Falta instalar: {e}")
    print("   Execute: pip install gspread google-auth")
    sys.exit(1)

# Testar conexão
print("\n🔗 Testando conexão...")
try:
    scopes = [
        'https://www.googleapis.com/auth/spreadsheets',
        'https://www.googleapis.com/auth/drive'
    ]
    
    creds = Credentials.from_service_account_file(creds_file, scopes=scopes)
    client = gspread.authorize(creds)
    
    # Abrir planilha
    planilha = client.open_by_key(planilha_id)
    print(f"✅ Conectado com sucesso!")
    print(f"📋 Planilha: {planilha.title}")
    
    # Criar ou acessar aba
    try:
        aba = planilha.worksheet("Editais")
        print(f"📄 Aba 'Editais' encontrada")
    except gspread.exceptions.WorksheetNotFound:
        aba = planilha.add_worksheet(title="Editais", rows="1000", cols="20")
        print(f"📄 Aba 'Editais' criada")
    
    # Testar escrita
    from datetime import datetime
    teste_data = [
        ["TESTE", "Sistema Google Sheets", datetime.now().strftime("%Y-%m-%d %H:%M"), "OK"]
    ]
    
    aba.append_rows(teste_data)
    print("✏️  Teste de escrita realizado com sucesso!")
    
    print("\n🎉 Google Sheets configurado com sucesso!")
    print(f"\n📌 Acesse sua planilha:")
    print(f"   https://docs.google.com/spreadsheets/d/{planilha_id}")
    
except Exception as e:
    print(f"❌ Erro na conexão: {e}")
    print("\n📌 Solução de problemas:")
    print("1. Verifique se o arquivo credenciais.json está correto")
    print("2. Verifique se compartilhou a planilha com o email da service account")
    print("3. Verifique se as APIs estão ativadas")
    print(f"   Email da service account: ... (verifique no arquivo JSON)")
    sys.exit(1)
