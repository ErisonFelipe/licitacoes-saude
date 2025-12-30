# sistema_completo_demo.py
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

print("""
╔══════════════════════════════════════════════════╗
║        SISTEMA COMPLETO - DEMONSTRAÇÃO           ║
║         Captação + Google Sheets em Ação         ║
╚══════════════════════════════════════════════════╝
""")

# Verificar configuração
planilha_id = os.getenv('GOOGLE_SHEETS_ID')
if not planilha_id or planilha_id == 'COLE_O_ID_DA_SUA_PLANILHA_AQUI':
    print("❌ Google Sheets não configurado no .env")
    print("   Adicione: GOOGLE_SHEETS_ID=seu_id_aqui")
    exit(1)

print(f"🔗 Google Sheets configurado")
print(f"📊 Acesse agora: https://docs.google.com/spreadsheets/d/{planilha_id}")
print("\n⏳ Iniciando sistema em 5 segundos...")
print("   Deixe a planilha aberta para ver os dados aparecerem!")
time.sleep(5)

# Importar módulos
sys.path.append(str(Path(__file__).parent))

try:
    import gspread
    from google.oauth2.service_account import Credentials
    from src.captacao.fontes import ColetorEditais
    from src.processamento.filtro_ia import FiltroInteligente
    print("✅ Módulos carregados")
except ImportError as e:
    print(f"❌ Erro: {e}")
    print("📦 Instale: pip install gspread google-auth")
    exit(1)

# Conectar ao Google Sheets
print("\n🔗 Conectando ao Google Sheets...")
try:
    creds_file = os.getenv('GOOGLE_SHEETS_CREDENTIALS_FILE', 'credenciais.json')
    scopes = ['https://www.googleapis.com/auth/spreadsheets']
    creds = Credentials.from_service_account_file(creds_file, scopes=scopes)
    client = gspread.authorize(creds)
    planilha = client.open_by_key(planilha_id)
    
    # Acessar ou criar aba
    try:
        aba = planilha.worksheet("Editais")
        print(f"✅ Conectado: {planilha.title}")
        print(f"📄 Aba 'Editais' encontrada")
    except:
        aba = planilha.add_worksheet(title="Editais", rows="1000", cols="15")
        print(f"✅ Nova aba 'Editais' criada")
    
    # Verificar se tem cabeçalho
    dados = aba.get_all_values()
    if not dados:
        # Configurar cabeçalho
        cabecalho = [
            "ID", "Título", "Órgão", "Data Publicação", 
            "Data Encerramento", "Valor (R$)", "Categoria",
            "Fonte", "Link", "Score", "Status", "Urgência",
            "Data Processamento", "Observações"
        ]
        aba.append_row(cabecalho)
        print("📝 Cabeçalho configurado")
    
except Exception as e:
    print(f"❌ Erro ao conectar: {e}")
    exit(1)

# Inicializar sistema
print("\n⚙️  Inicializando sistema de captação...")
coletor = ColetorEditais()
filtro = FiltroInteligente()

print("\n" + "=" * 70)
print("🚀 FASE 1: COLETA DE EDITAIS")
print("=" * 70)

# Coletar editais
print("\n🔍 Buscando editais de saúde...")
editais = coletor.coletar_todos()
print(f"✅ {len(editais)} editais encontrados")

print("\n" + "=" * 70)
print("🤖 FASE 2: FILTRAGEM INTELIGENTE")
print("=" * 70)

# Processar cada edital
print("\n⚙️  Analisando relevância com IA...")
editais_relevantes = []
for i, edital in enumerate(editais, 1):
    print(f"\n📝 [{i}/{len(editais)}] {edital.get('titulo', '')[:50]}...")
    
    # Filtrar
    relevante, score = filtro.filtrar_por_relevancia(
        edital.get('resumo', ''),
        edital.get('titulo', '')
    )
    
    if relevante:
        print(f"   ✅ RELEVANTE (Score: {score:.2f})")
        
        # Classificar
        categoria = filtro.classificar_categoria(edital.get('titulo', ''))
        print(f"   🏷️  Categoria: {categoria}")
        
        # Marcar urgência
        texto = edital.get('titulo', '').lower()
        urgente = any(p in texto for p in ['urgente', 'emergência', 'prioritário'])
        
        # Adicionar informações
        edital['score'] = score
        edital['categoria'] = categoria
        edital['status'] = 'RELEVANTE'
        edital['urgencia'] = 'URGENTE' if urgente else 'NORMAL'
        edital['data_processamento'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        editais_relevantes.append(edital)
    else:
        print(f"   ⏭️  IRRELEVANTE (Score: {score:.2f})")

print(f"\n📊 Resultado: {len(editais_relevantes)}/{len(editais)} editais relevantes")

print("\n" + "=" * 70)
print("💾 FASE 3: SALVANDO NO GOOGLE SHEETS")
print("=" * 70)

print("\n📤 Enviando dados para a planilha...")
print("   📊 Abra sua planilha para ver em tempo real!")
print(f"   🔗 https://docs.google.com/spreadsheets/d/{planilha_id}")

# Salvar cada edital relevante
for i, edital in enumerate(editais_relevantes, 1):
    print(f"\n💾 [{i}/{len(editais_relevantes)}] Salvando...")
    print(f"   📌 {edital.get('titulo', '')[:40]}...")
    
    # Preparar linha
    linha = [
        edital.get('id', f'DEMO{i:03d}'),
        edital.get('titulo', ''),
        edital.get('orgao', ''),
        edital.get('data_publicacao', ''),
        edital.get('data_encerramento', ''),
        edital.get('valor', 'Não informado'),
        edital.get('categoria', ''),
        edital.get('fonte', ''),
        edital.get('link', ''),
        f"{edital.get('score', 0):.3f}",
        edital.get('status', ''),
        edital.get('urgencia', ''),
        edital.get('data_processamento', ''),
        "Demonstração do sistema"
    ]
    
    # Salvar
    try:
        aba.append_row(linha)
        print(f"   ✅ SALVO!")
        
        # Pequena pausa para visualização
        time.sleep(1)
        
    except Exception as e:
        print(f"   ❌ Erro: {e}")

print("\n" + "=" * 70)
print("📊 FASE 4: CRIANDO DASHBOARD")
print("=" * 70)

# Criar dashboard
print("\n📈 Configurando dashboard automático...")
try:
    # Criar ou acessar aba Dashboard
    try:
        dashboard = planilha.worksheet("Dashboard")
        print("✅ Dashboard encontrado - atualizando...")
    except:
        dashboard = planilha.add_worksheet(title="Dashboard", rows="30", cols="12")
        print("✅ Novo dashboard criado")
    
    # Dados do dashboard
    dados_dashboard = [
        ["🏥 SISTEMA DE EDITAIS - SAÚDE", "", "", "", "", "", "", "", "", "", "", ""],
        ["Demonstração Completa", datetime.now().strftime("%d/%m/%Y %H:%M:%S"), "", "", "", "", "", "", "", "", "", ""],
        ["", "", "", "", "", "", "", "", "", "", "", ""],
        ["📊 ESTATÍSTICAS DA DEMONSTRAÇÃO", "", "", "🎯 DESEMPENHO", "", "", "⚙️  SISTEMA", "", "", "", "", ""],
        ["Editais Coletados", len(editais), "", "Taxa Relevância", f"{(len(editais_relevantes)/len(editais)*100 if editais else 0):.1f}%", "", "Status", "🟢 ATIVO", "", "", "", ""],
        ["Editais Relevantes", len(editais_relevantes), "", "Categoria Mais", max(set([e.get('categoria', '') for e in editais_relevantes]), key=[e.get('categoria', '') for e in editais_relevantes].count) if editais_relevantes else "N/A", "", "Modo", "DEMONSTRAÇÃO", "", "", "", ""],
        ["Novos Salvos", len(editais_relevantes), "", "Score Médio", f"{sum(e.get('score', 0) for e in editais_relevantes)/len(editais_relevantes):.3f}" if editais_relevantes else "0.000", "", "Versão", "1.0", "", "", "", ""],
        ["", "", "", "", "", "", "", "", "", "", "", ""],
        ["🔔 EDITAIS URGENTES", "", "", "", "", "", "", "", "", "", "", ""],
    ]
    
    # Adicionar editais urgentes
    urgentes = [e for e in editais_relevantes if e.get('urgencia') == 'URGENTE']
    for i, edital in enumerate(urgentes[:3], 1):
        dados_dashboard.append([
            f"{i}. {edital.get('titulo', '')[:30]}...",
            edital.get('orgao', '')[:15],
            edital.get('data_encerramento', ''),
            f"Score: {edital.get('score', 0):.3f}",
            "", "", "", "", "", "", "", ""
        ])
    
    # Rodapé
    dados_dashboard.extend([
        ["", "", "", "", "", "", "", "", "", "", "", ""],
        ["📌 PRÓXIMOS PASSOS", "", "", "", "", "", "", "", "", "", "", ""],
        ["1. Configure execução automática", "", "", "", "", "", "", "", "", "", "", ""],
        ["2. Adicione mais fontes de dados", "", "", "", "", "", "", "", "", "", "", ""],
        ["3. Personalize palavras-chave", "", "", "", "", "", "", "", "", "", "", ""],
        ["4. Configure notificações", "", "", "", "", "", "", "", "", "", "", ""],
    ])
    
    # Atualizar dashboard
    dashboard.update('A1', dados_dashboard)
    print("✅ Dashboard configurado com sucesso!")
    
except Exception as e:
    print(f"⚠️  Erro no dashboard: {e}")

print("\n" + "=" * 70)
print("🎉 DEMONSTRAÇÃO CONCLUÍDA COM SUCESSO!")
print("=" * 70)

print(f"\n📋 RESUMO DA EXECUÇÃO:")
print(f"   📊 Editais coletados: {len(editais)}")
print(f"   ✅ Editais relevantes: {len(editais_relevantes)}")
print(f"   💾 Dados salvos no Google Sheets: {len(editais_relevantes)}")
print(f"   📈 Dashboard criado/atualizado")

print(f"\n🔗 LINKS:")
print(f"   📄 Planilha principal: https://docs.google.com/spreadsheets/d/{planilha_id}")
print(f"   📊 Dashboard: https://docs.google.com/spreadsheets/d/{planilha_id}/edit#gid={dashboard.id if 'dashboard' in locals() else '0'}")

print(f"\n🎯 PRÓXIMOS PASSOS:")
print("   1. Sistema agora está pronto para produção")
print("   2. Pode rodar automaticamente a cada 6 horas")
print("   3. Todos os dados são salvos automaticamente")
print("   4. Dashboard se atualiza automaticamente")

print(f"\n🏁 Para executar em produção:")
print("   python sistema_automatico.py --intervalo 6")

print("\n" + "=" * 70)
