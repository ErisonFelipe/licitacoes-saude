#!/usr/bin/env python3
"""
Teste de conexão com Google Sheets
"""

import sys
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

sys.path.append(str(Path(__file__).parent))

from src.dados.google_sheets_real import GoogleSheetsManagerReal

def testar_conexao():
    print("=" * 60)
    print("TESTE DE CONEXÃO GOOGLE SHEETS")
    print("=" * 60)
    
    # Verificar variáveis de ambiente
    print("\n🔍 Verificando configurações...")
    
    planilha_id = os.getenv('GOOGLE_SHEETS_ID')
    creds_file = os.getenv('GOOGLE_SHEETS_CREDENTIALS_FILE', 'credenciais.json')
    
    print(f"ID da planilha: {planilha_id}")
    print(f"Arquivo de credenciais: {creds_file}")
    
    if not planilha_id or planilha_id == 'COLE_AQUI_O_ID_DA_SUA_PLANILHA':
        print("❌ ID da planilha não configurado!")
        print("   Edite o arquivo .env e adicione GOOGLE_SHEETS_ID")
        return False
    
    if not Path(creds_file).exists():
        print(f"❌ Arquivo de credenciais não encontrado: {creds_file}")
        print("   Baixe o JSON do Google Cloud Console")
        return False
    
    print("✅ Configurações OK")
    
    # Testar conexão
    print("\n🔗 Testando conexão...")
    gs_manager = GoogleSheetsManagerReal()
    
    if gs_manager.conectar():
        print("✅ Conexão estabelecida com sucesso!")
        print(f"📋 Planilha: {gs_manager.planilha.title}")
        
        # Testar adição de exemplo
        print("\n🧪 Testando adição de exemplo...")
        exemplo = {
            'id': 'TESTE_001',
            'titulo': 'EDITAL DE TESTE - CONEXÃO GOOGLE SHEETS',
            'orgao': 'MINISTÉRIO DA SAÚDE',
            'data_publicacao': '2024-01-15',
            'data_encerramento': '2024-01-30',
            'valor_estimado': 'R$ 100.000,00',
            'categoria': 'teste',
            'fonte': 'Sistema Teste',
            'link': 'https://exemplo.com/teste',
            'relevancia_score': 0.95,
            'status': 'RELEVANTE',
            'urgencia': 'ALTA',
            'valor_potencial': 85,
            'observacoes': 'Edital de teste de conexão'
        }
        
        if gs_manager.adicionar_edital(exemplo):
            print("✅ Edital de teste adicionado com sucesso!")
        else:
            print("❌ Falha ao adicionar edital de teste")
        
        # Criar dashboard
        print("\n📊 Criando dashboard...")
        gs_manager.criar_dashboard()
        
        # Exportar backup
        print("\n💾 Exportando backup...")
        backup = gs_manager.exportar_para_excel()
        if backup:
            print(f"✅ Backup salvo: {backup}")
        
        print("\n" + "=" * 60)
        print("✅ TESTE CONCLUÍDO COM SUCESSO!")
        print("=" * 60)
        print("\n📌 Verifique sua planilha no Google Sheets:")
        print(f"   https://docs.google.com/spreadsheets/d/{planilha_id}")
        
        return True
    else:
        print("❌ Falha na conexão com Google Sheets")
        print("\n📌 Solução de problemas:")
        print("1. Verifique se o arquivo credenciais.json está correto")
        print("2. Verifique se a planilha foi compartilhada com o email da service account")
        print("3. Verifique se as APIs estão ativadas no Google Cloud")
        return False

if __name__ == "__main__":
    try:
        success = testar_conexao()
        if not success:
            sys.exit(1)
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
