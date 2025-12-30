# demo_sistema.py
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

print("🎬 DEMONSTRAÇÃO DO SISTEMA DE EDITAIS")
print("=" * 70)

# Verificar configurações
print("\n🔍 VERIFICANDO CONFIGURAÇÕES...")
planilha_id = os.getenv('GOOGLE_SHEETS_ID')
if planilha_id and planilha_id != 'COLE_O_ID_DA_SUA_PLANILHA_AQUI':
    print(f"✅ Google Sheets configurado")
    print(f"   ID: {planilha_id[:20]}...")
    print(f"   Link: https://docs.google.com/spreadsheets/d/{planilha_id}")
else:
    print("⚠️  Google Sheets não configurado")

# Importar módulos
print("\n📦 CARREGANDO MÓDULOS...")
sys.path.append(str(Path(__file__).parent))

try:
    from src.captacao.fontes import ColetorEditais
    from src.processamento.filtro_ia import FiltroInteligente
    from src.utils.config import ConfigLoader
    from src.utils.logger import setup_logger
    
    import gspread
    from google.oauth2.service_account import Credentials
    
    print("✅ Todos os módulos carregados")
    
except ImportError as e:
    print(f"❌ Erro ao carregar módulos: {e}")
    sys.exit(1)

# Inicializar componentes
print("\n⚙️  INICIALIZANDO COMPONENTES...")
logger = setup_logger("demo")
coletor = ColetorEditais()
filtro = FiltroInteligente()
config = ConfigLoader().carregar_config()

# Conectar ao Google Sheets
print("\n🔗 CONECTANDO AO GOOGLE SHEETS...")
try:
    scopes = [
        'https://www.googleapis.com/auth/spreadsheets',
        'https://www.googleapis.com/auth/drive'
    ]
    
    creds_file = os.getenv('GOOGLE_SHEETS_CREDENTIALS_FILE', 'credenciais.json')
    creds = Credentials.from_service_account_file(creds_file, scopes=scopes)
    client = gspread.authorize(creds)
    planilha = client.open_by_key(planilha_id)
    
    # Acessar ou criar aba
    try:
        aba = planilha.worksheet("Editais")
        print(f"✅ Conectado à planilha: {planilha.title}")
        print(f"📄 Aba: Editais ({aba.row_count} linhas)")
    except:
        aba = planilha.add_worksheet(title="Editais", rows="1000", cols="20")
        print(f"✅ Nova aba 'Editais' criada")
    
except Exception as e:
    print(f"❌ Erro ao conectar: {e}")
    sys.exit(1)

print("\n" + "=" * 70)
print("🚀 INICIANDO DEMONSTRAÇÃO...")
print("=" * 70)
print("\n📌 Abra sua planilha para ver os dados aparecerem em tempo real!")
print("   https://docs.google.com/spreadsheets/d/" + planilha_id)
print("\n⏳ Coletando e processando editais...")
print()

# Função para mostrar dados da planilha
def mostrar_planilha(aba, titulo="DADOS ATUAIS"):
    print(f"\n📊 {titulo}")
    print("-" * 50)
    
    try:
        # Pegar últimas 5 linhas
        dados = aba.get_all_values()
        if len(dados) > 1:
            for i, linha in enumerate(dados[-5:], start=len(dados)-4):
                if i == 1:  # Cabeçalho
                    print(f"{i:3} | {' | '.join(linha[:5])}...")
                    print("-" * 50)
                else:
                    print(f"{i:3} | {' | '.join(str(x)[:20] for x in linha[:5])}...")
        else:
            print("📭 Planilha vazia - aguardando dados...")
            
    except Exception as e:
        print(f"Erro ao ler planilha: {e}")

# Mostrar estado inicial
mostrar_planilha(aba, "ESTADO INICIAL DA PLANILHA")

# Coletar editais
print("\n🔍 COLETANDO EDITAIS...")
editais = coletor.coletar_todos()
print(f"✅ {len(editais)} editais coletados")

# Processar e salvar cada edital
print("\n⚙️  PROCESSANDO EDITAIS...")
for i, edital in enumerate(editais, 1):
    print(f"\n📝 Processando edital {i}/{len(editais)}:")
    print(f"   📌 {edital.get('titulo', '')[:50]}...")
    
    # Filtrar com IA
    relevante, score = filtro.filtrar_por_relevancia(
        edital.get('resumo', ''),
        edital.get('titulo', '')
    )
    
    if relevante:
        print(f"   ✅ RELEVANTE (Score: {score:.2f})")
        
        # Classificar
        categoria = filtro.classificar_categoria(edital.get('titulo', ''))
        print(f"   🏷️  Categoria: {categoria}")
        
        # Preparar dados
        linha = [
            edital.get('id', f'ED{i:03d}'),
            edital.get('titulo', ''),
            edital.get('orgao', ''),
            edital.get('data_publicacao', ''),
            edital.get('data_encerramento', ''),
            edital.get('valor', ''),
            categoria,
            edital.get('fonte', ''),
            edital.get('link', ''),
            f"{score:.3f}",
            "RELEVANTE",
            "NORMAL",
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            "Coletado automaticamente"
        ]
        
        # Salvar no Google Sheets
        try:
            aba.append_row(linha)
            print(f"   💾 SALVO NO GOOGLE SHEETS")
            
            # Pequena pausa para visualização
            time.sleep(1)
            
        except Exception as e:
            print(f"   ❌ Erro ao salvar: {e}")
    else:
        print(f"   ⏭️  IRRELEVANTE (Score: {score:.2f})")
    
    # Mostrar atualização a cada 2 editais
    if i % 2 == 0 or i == len(editais):
        mostrar_planilha(aba, f"ATUALIZAÇÃO APÓS {i} EDITAIS")

print("\n" + "=" * 70)
print("📈 GERANDO DASHBOARD...")
print("=" * 70)

# Criar dashboard
try:
    # Criar ou acessar aba Dashboard
    try:
        dashboard = planilha.worksheet("Dashboard")
    except:
        dashboard = planilha.add_worksheet(title="Dashboard", rows="30", cols="10")
    
    # Dados do dashboard
    dados_dashboard = [
        ["🏥 SISTEMA DE EDITAIS - SAÚDE", "", "", "", ""],
        ["=" * 50, "", "", "", ""],
        ["", "", "", "", ""],
        ["📊 ESTATÍSTICAS", "", "", "", ""],
        ["Total de Editais", f"=COUNTA(Editais!A:A)-1", "", "📅 Data", datetime.now().strftime("%d/%m/%Y")],
        ["Editais Hoje", f"=COUNTIF(Editais!D:D, \"{datetime.now().strftime('%Y-%m-%d')}\")", "", "⏰ Hora", datetime.now().strftime("%H:%M")],
        ["Valor Total", "=SUM(Editais!F:F)", "", "", ""],
        ["", "", "", "", ""],
        ["🏆 TOP CATEGORIAS", "", "", "", ""],
        ["Medicamentos", "=COUNTIF(Editais!G:G, \"medicamentos\")", "", "Equipamentos", "=COUNTIF(Editais!G:G, \"equipamentos\")"],
        ["Serviços", "=COUNTIF(Editais!G:G, \"servicos\")", "", "Materiais", "=COUNTIF(Editais!G:G, \"materiais\")"],
        ["", "", "", "", ""],
        ["🔔 STATUS", "", "", "", ""],
        ["Última Atualização", datetime.now().strftime("%d/%m/%Y %H:%M:%S"), "", "Próxima", "Em 6 horas"],
        ["Sistema", "🟢 OPERACIONAL", "", "Modo", "DEMONSTRAÇÃO"]
    ]
    
    dashboard.update('A1', dados_dashboard)
    print("✅ Dashboard criado/atualizado")
    
except Exception as e:
    print(f"❌ Erro no dashboard: {e}")

print("\n" + "=" * 70)
print("🎉 DEMONSTRAÇÃO CONCLUÍDA!")
print("=" * 70)

print("\n📋 RESUMO DA EXECUÇÃO:")
print(f"   📊 Editais coletados: {len(editais)}")
print(f"   💾 Dados salvos no Google Sheets")
print(f"   📈 Dashboard atualizado")

print("\n🔗 LINKS:")
print(f"   📄 Planilha principal: https://docs.google.com/spreadsheets/d/{planilha_id}")
print(f"   📊 Dashboard: https://docs.google.com/spreadsheets/d/{planilha_id}/edit#gid={dashboard.id}")

print("\n🎯 PRÓXIMOS PASSOS:")
print("   1. Configure execução automática (a cada 6 horas)")
print("   2. Adicione mais fontes de dados")
print("   3. Personalize as palavras-chave de saúde")
print("   4. Configure notificações por email")

print("\n" + "=" * 70)
