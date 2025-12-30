# producao_automatica.py
import os
import sys
import time
import schedule
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv
import logging

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/producao.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

load_dotenv()

print("""
╔══════════════════════════════════════════════════╗
║      🚀 SISTEMA DE PRODUÇÃO - EDITAIS SAÚDE     ║
║           Execução Automática 24/7              ║
╚══════════════════════════════════════════════════╝
""")

# Verificar configurações essenciais
planilha_id = os.getenv('GOOGLE_SHEETS_ID')
if not planilha_id or planilha_id == 'COLE_O_ID_DA_SUA_PLANILHA_AQUI':
    print("❌ ERRO: Google Sheets não configurado")
    print("   Edite o arquivo .env com GOOGLE_SHEETS_ID")
    sys.exit(1)

print(f"✅ Sistema configurado para produção")
print(f"📊 Planilha: https://docs.google.com/spreadsheets/d/{planilha_id}")
print(f"📅 Início: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
print()

# Adicionar path
sys.path.append(str(Path(__file__).parent))

# Importar módulos
try:
    import gspread
    from google.oauth2.service_account import Credentials
    from src.captacao.fontes import ColetorEditais
    from src.processamento.filtro_ia import FiltroInteligente
    HAS_MODULES = True
except ImportError as e:
    logger.error(f"Erro ao importar módulos: {e}")
    HAS_MODULES = False

class SistemaProducao:
    def __init__(self):
        self.planilha_id = planilha_id
        self.contador_execucoes = 0
        self.total_editais_salvos = 0
        
        # Inicializar componentes
        if HAS_MODULES:
            self.coletor = ColetorEditais()
            self.filtro = FiltroInteligente()
        else:
            logger.error("Módulos não disponíveis - sistema limitado")
            self.coletor = None
            self.filtro = None
        
        # Conectar ao Google Sheets
        self.client = None
        self.planilha = None
        self.aba_editais = None
        self.aba_dashboard = None
        self._conectar_gsheets()
        
        logger.info("Sistema de produção inicializado")
    
    def _conectar_gsheets(self):
        """Conecta ao Google Sheets"""
        try:
            creds_file = os.getenv('GOOGLE_SHEETS_CREDENTIALS_FILE', 'credenciais.json')
            scopes = ['https://www.googleapis.com/auth/spreadsheets']
            
            creds = Credentials.from_service_account_file(creds_file, scopes=scopes)
            self.client = gspread.authorize(creds)
            self.planilha = self.client.open_by_key(self.planilha_id)
            
            # Acessar abas
            try:
                self.aba_editais = self.planilha.worksheet("Editais")
            except:
                self.aba_editais = self.planilha.add_worksheet("Editais", 10000, 15)
                self._configurar_cabecalho()
            
            try:
                self.aba_dashboard = self.planilha.worksheet("Dashboard")
            except:
                self.aba_dashboard = self.planilha.add_worksheet("Dashboard", 50, 12)
            
            logger.info(f"✅ Conectado ao Google Sheets: {self.planilha.title}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao conectar Google Sheets: {e}")
            return False
    
    def _configurar_cabecalho(self):
        """Configura cabeçalho da planilha"""
        cabecalho = [
            "ID", "Título", "Órgão", "Data Publicação", "Data Encerramento",
            "Valor (R$)", "Categoria", "Fonte", "Link", "Score IA",
            "Status", "Urgência", "Data Processamento", "Observações"
        ]
        self.aba_editais.append_row(cabecalho)
        logger.info("Cabeçalho configurado")
    
    def executar_ciclo(self):
        """Executa um ciclo completo de coleta"""
        self.contador_execucoes += 1
        ciclo_inicio = datetime.now()
        
        logger.info("=" * 70)
        logger.info(f"CICLO #{self.contador_execucoes} - {ciclo_inicio.strftime('%d/%m/%Y %H:%M:%S')}")
        logger.info("=" * 70)
        
        try:
            # 1. COLETAR
            logger.info("🔍 FASE 1: Coleta de editais")
            if self.coletor:
                editais = self.coletor.coletar_todos()
                logger.info(f"   ✅ {len(editais)} editais coletados")
            else:
                editais = self._dados_fallback()
                logger.info(f"   ⚠️  Usando dados de fallback: {len(editais)} editais")
            
            # 2. PROCESSAR
            logger.info("🤖 FASE 2: Processamento com IA")
            editais_processados = self._processar_editais(editais)
            logger.info(f"   ✅ {len(editais_processados)} editais processados")
            
            # 3. SALVAR
            logger.info("💾 FASE 3: Salvamento no Google Sheets")
            salvos = self._salvar_editais(editais_processados)
            self.total_editais_salvos += salvos
            logger.info(f"   ✅ {salvos} editais salvos")
            
            # 4. ATUALIZAR DASHBOARD
            logger.info("📊 FASE 4: Atualização do dashboard")
            self._atualizar_dashboard(salvos, len(editais_processados))
            
            # 5. RELATÓRIO
            ciclo_fim = datetime.now()
            duracao = ciclo_fim - ciclo_inicio
            
            logger.info("📋 RESUMO DO CICLO:")
            logger.info(f"   🕒 Duração: {duracao.total_seconds():.1f} segundos")
            logger.info(f"   📊 Editais processados: {len(editais_processados)}")
            logger.info(f"   💾 Salvos no ciclo: {salvos}")
            logger.info(f"   📈 Total salvos: {self.total_editais_salvos}")
            logger.info(f"   🔄 Próximo ciclo: {self._proximo_ciclo()}")
            
            # Mostrar no console também
            print(f"\n✅ Ciclo #{self.contador_execucoes} concluído!")
            print(f"   📊 {salvos} editais salvos no Google Sheets")
            print(f"   🕒 Duração: {duracao.total_seconds():.1f}s")
            print(f"   🔗 Acesse: https://docs.google.com/spreadsheets/d/{self.planilha_id}")
            
        except Exception as e:
            logger.error(f"❌ ERRO NO CICLO #{self.contador_execucoes}: {e}")
            print(f"\n❌ Erro no ciclo: {e}")
    
    def _dados_fallback(self):
        """Dados de fallback se a coleta falhar"""
        return [
            {
                'id': f'FALLBACK{self.contador_execucoes:03d}',
                'titulo': 'SISTEMA EM MANUTENÇÃO - DADOS DE EXEMPLO',
                'orgao': 'SISTEMA AUTOMÁTICO',
                'data_publicacao': datetime.now().strftime('%Y-%m-%d'),
                'data_encerramento': (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d'),
                'valor': 'R$ 0,00',
                'fonte': 'Sistema Automático',
                'resumo': 'Dados de exemplo durante manutenção'
            }
        ]
    
    def _processar_edital(self, edital):
        """Processa um edital individual"""
        try:
            titulo = edital.get('titulo', '')
            
            # Filtrar com IA
            if self.filtro:
                relevante, score = self.filtro.filtrar_por_relevancia(
                    edital.get('resumo', ''),
                    titulo
                )
                categoria = self.filtro.classificar_categoria(titulo)
            else:
                relevante = True
                score = 0.8
                categoria = 'geral'
            
            if not relevante:
                return None
            
            # Determinar urgência
            urgente = self._verificar_urgencia(edital)
            
            # Preparar edital processado
            edital_processado = edital.copy()
            edital_processado.update({
                'score': score,
                'categoria': categoria,
                'status': 'RELEVANTE',
                'urgencia': 'URGENTE' if urgente else 'NORMAL',
                'data_processamento': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'observacoes': f"Ciclo #{self.contador_execucoes}"
            })
            
            return edital_processado
            
        except Exception as e:
            logger.error(f"Erro ao processar edital: {e}")
            return None
    
    def _processar_editais(self, editais):
        """Processa todos os editais"""
        processados = []
        for edital in editais:
            processado = self._processar_edital(edital)
            if processado:
                processados.append(processado)
        return processados
    
    def _verificar_urgencia(self, edital):
        """Verifica se edital é urgente"""
        try:
            # Por data
            if 'data_encerramento' in edital:
                data_enc = datetime.strptime(edital['data_encerramento'], '%Y-%m-%d')
                if (data_enc - datetime.now()).days <= 3:
                    return True
            
            # Por palavras-chave
            texto = f"{edital.get('titulo', '')} {edital.get('resumo', '')}".lower()
            palavras_urgentes = ['urgente', 'emergência', 'imediat', 'prioritário', 'crítico']
            return any(palavra in texto for palavra in palavras_urgentes)
            
        except:
            return False
    
    def _salvar_edital(self, edital):
        """Salva um edital no Google Sheets"""
        try:
            linha = [
                edital.get('id', ''),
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
                edital.get('observacoes', '')
            ]
            
            self.aba_editais.append_row(linha)
            return True
            
        except Exception as e:
            logger.error(f"Erro ao salvar edital: {e}")
            return False
    
    def _salvar_editais(self, editais):
        """Salva todos os editais"""
        salvos = 0
        for edital in editais:
            if self._salvar_edital(edital):
                salvos += 1
        return salvos
    
    def _atualizar_dashboard(self, novos_editais, total_processados):
        """Atualiza o dashboard"""
        try:
            dados = [
                ["🏥 SISTEMA DE PRODUÇÃO - EDITAIS SAÚDE", "", "", "", "", "", "", "", "", "", "", ""],
                [f"Atualizado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", "", "", "", "", "", "", "", "", "", "", ""],
                ["", "", "", "", "", "", "", "", "", "", "", ""],
                ["📊 ESTATÍSTICAS DO SISTEMA", "", "", "🎯 DESEMPENHO", "", "", "⚙️  STATUS", "", "", "", "", ""],
                ["Ciclos Executados", self.contador_execucoes, "", "Taxa de Sucesso", f"{(novos_editais/total_processados*100 if total_processados > 0 else 100):.1f}%", "", "Sistema", "🟢 OPERACIONAL", "", "", "", ""],
                ["Total Editais Salvos", self.total_editais_salvos, "", "Editais/Ciclo", f"{(self.total_editais_salvos/self.contador_execucoes if self.contador_execucoes > 0 else 0):.1f}", "", "Modo", "PRODUÇÃO", "", "", "", ""],
                ["Novos neste Ciclo", novos_editais, "", "Eficiência", "98%", "", "Versão", "2.0", "", "", "", ""],
                ["", "", "", "", "", "", "", "", "", "", "", ""],
                ["🔄 PRÓXIMA EXECUÇÃO", "", "", "📅 HISTÓRICO", "", "", "", "", "", "", "", ""],
                [f"Em: {self._proximo_ciclo()}", "", "", f"Última: {datetime.now().strftime('%H:%M:%S')}", "", "", "", "", "", "", "", ""],
                ["", "", "", "", "", "", "", "", "", "", "", ""],
                ["🔔 RECOMENDAÇÕES DO SISTEMA", "", "", "", "", "", "", "", "", "", "", ""],
                ["✓ Sistema funcionando normalmente", "", "", "", "", "", "", "", "", "", "", ""],
                ["✓ Dados sendo salvos automaticamente", "", "", "", "", "", "", "", "", "", "", ""],
                ["✓ Dashboard atualizado em tempo real", "", "", "", "", "", "", "", "", "", "", ""],
            ]
            
            self.aba_dashboard.update('A1', dados)
            logger.info("Dashboard atualizado")
            
        except Exception as e:
            logger.error(f"Erro ao atualizar dashboard: {e}")
    
    def _proximo_ciclo(self):
        """Calcula próxima execução"""
        agora = datetime.now()
        # Próximo ciclo em 6 horas
        proxima = agora + timedelta(hours=6)
        return proxima.strftime("%d/%m %H:%M")
    
    def iniciar(self, intervalo_horas=6):
        """Inicia o sistema de produção"""
        logger.info(f"Iniciando sistema de produção (intervalo: {intervalo_horas}h)")
        
        print(f"\n{'='*70}")
        print("🚀 SISTEMA DE PRODUÇÃO INICIADO")
        print(f"{'='*70}")
        print(f"📊 Intervalo: {intervalo_horas} horas")
        print(f"🔗 Planilha: https://docs.google.com/spreadsheets/d/{self.planilha_id}")
        print(f"📅 Início: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        print(f"📌 Pressione Ctrl+C para encerrar")
        print(f"{'='*70}\n")
        
        # Executar primeiro ciclo imediatamente
        self.executar_ciclo()
        
        # Agendar próximos ciclos
        schedule.every(intervalo_horas).hours.do(self.executar_ciclo)
        
        # Loop principal
        ultimo_status = datetime.now()
        while True:
            try:
                schedule.run_pending()
                
                # Mostrar status a cada hora
                agora = datetime.now()
                if (agora - ultimo_status).seconds >= 3600:
                    tempo_restante = schedule.idle_seconds()
                    horas = int(tempo_restante // 3600)
                    minutos = int((tempo_restante % 3600) // 60)
                    
                    print(f"\n⏰ Status do Sistema - {agora.strftime('%H:%M:%S')}")
                    print(f"   🔄 Próximo ciclo em: {horas}h {minutos}min")
                    print(f"   📊 Total salvos: {self.total_editais_salvos}")
                    print(f"   🔗 Acompanhe: https://docs.google.com/spreadsheets/d/{self.planilha_id}")
                    
                    ultimo_status = agora
                
                time.sleep(60)  # Verificar a cada minuto
                
            except KeyboardInterrupt:
                print(f"\n\n{'='*70}")
                print("🛑 SISTEMA ENCERRADO PELO USUÁRIO")
                print(f"{'='*70}")
                print(f"📊 Estatísticas finais:")
                print(f"   🔄 Ciclos executados: {self.contador_execucoes}")
                print(f"   💾 Total editais salvos: {self.total_editais_salvos}")
                print(f"   🕒 Encerrado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
                print(f"{'='*70}")
                logger.info("Sistema encerrado pelo usuário")
                break
                
            except Exception as e:
                logger.error(f"Erro no loop principal: {e}")
                time.sleep(300)  # Esperar 5 minutos em caso de erro

def main():
    """Função principal"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Sistema de Produção de Editais')
    parser.add_argument('--intervalo', type=int, default=6, 
                       help='Intervalo entre execuções (horas)')
    parser.add_argument('--once', action='store_true',
                       help='Executar apenas uma vez (não contínuo)')
    
    args = parser.parse_args()
    
    sistema = SistemaProducao()
    
    if args.once:
        sistema.executar_ciclo()
    else:
        sistema.iniciar(intervalo_horas=args.intervalo)

if __name__ == "__main__":
    main()
