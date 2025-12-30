# verificar_planilha.py - CORRIGIDO
import os
import gspread
from google.oauth2.service_account import Credentials
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

print("📋 VERIFICAÇÃO DA PLANILHA GOOGLE SHEETS")
print("=" * 60)

planilha_id = os.getenv('GOOGLE_SHEETS_ID')
creds_file = os.getenv('GOOGLE_SHEETS_CREDENTIALS_FILE', 'credenciais.json')

if not planilha_id:
    print("❌ ID da planilha não configurado")
    exit(1)

try:
    # Conectar
    scopes = ['https://www.googleapis.com/auth/spreadsheets']
    creds = Credentials.from_service_account_file(creds_file, scopes=scopes)
    client = gspread.authorize(creds)
    planilha = client.open_by_key(planilha_id)
    
    print(f"✅ Conectado: {planilha.title}")
    
    # Listar abas
    print("\n📄 ABAS DISPONÍVEIS:")
    abas = planilha.worksheets()
    for aba in abas:
        print(f"   • {aba.title} ({aba.row_count} linhas, {aba.col_count} colunas)")
    
    # Verificar aba Editais
    try:
        aba_editais = planilha.worksheet("Editais")
        dados = aba_editais.get_all_values()
        
        print(f"\n📊 DADOS NA ABA 'Editais':")
        print(f"   Total de linhas: {len(dados)}")
        print(f"   Total de registros: {len(dados) - 1 if len(dados) > 1 else 0}")
        
        if len(dados) > 1:
            print(f"\n📈 ÚLTIMOS 5 REGISTROS:")
            for i, linha in enumerate(dados[-5:], start=len(dados)-4):
                if i == 1:
                    print(f"\n{'Nº':3} | {' | '.join(linha[:5])}...")
                    print("-" * 60)
                else:
                    print(f"{i:3} | {' | '.join(str(x)[:20] for x in linha[:5])}...")
        
        # Estatísticas
        print(f"\n📈 ESTATÍSTICAS:")
        
        # Por categoria (coluna G = índice 6)
        if len(dados) > 1:
            categorias = {}
            for linha in dados[1:]:  # Pular cabeçalho
                if len(linha) > 6:
                    categoria = linha[6]
                    if categoria:  # Só contar se não estiver vazio
                        categorias[categoria] = categorias.get(categoria, 0) + 1
            
            if categorias:
                print("   Distribuição por categoria:")
                for cat, qtd in categorias.items():
                    print(f"     {cat}: {qtd}")
            else:
                print("   Sem categorias registradas")
        
        # Por status (coluna K = índice 10)
        if len(dados) > 1:
            status_count = {}
            for linha in dados[1:]:
                if len(linha) > 10:
                    status = linha[10]
                    if status:
                        status_count[status] = status_count.get(status, 0) + 1
            
            if status_count:
                print("\n   Distribuição por status:")
                for status, qtd in status_count.items():
                    print(f"     {status}: {qtd}")
            else:
                print("\n   Sem status registrados")
        
        # Valor total estimado (coluna F = índice 5)
        if len(dados) > 1:
            valores = []
            for linha in dados[1:]:
                if len(linha) > 5:
                    valor_str = linha[5]
                    if 'R$' in valor_str:
                        try:
                            # Tentar extrair valor numérico
                            valor_limpo = valor_str.replace('R$', '').replace('.', '').replace(',', '.').strip()
                            if valor_limpo.replace('.', '').isdigit():
                                valores.append(float(valor_limpo))
                        except:
                            pass
            
            if valores:
                print(f"\n   💰 Valor total estimado: R$ {sum(valores):,.2f}")
                print(f"   📊 Média por edital: R$ {sum(valores)/len(valores):,.2f}")
            else:
                print("\n   💰 Sem valores monetários registrados")
        
    except Exception as e:
        print(f"\n❌ Erro na aba Editais: {e}")
    
    # Verificar Dashboard
    try:
        dashboard = planilha.worksheet("Dashboard")
        print(f"\n📊 DASHBOARD:")
        dados_dash = dashboard.get_all_values()
        for linha in dados_dash[:10]:  # Primeiras 10 linhas
            print("   " + " | ".join(linha))
            
    except:
        print("\n📊 Dashboard não encontrado - será criado automaticamente")
    
    print(f"\n🔗 ACESSE SUA PLANILHA:")
    print(f"   https://docs.google.com/spreadsheets/d/{planilha_id}")
    
except Exception as e:
    print(f"❌ Erro geral: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
