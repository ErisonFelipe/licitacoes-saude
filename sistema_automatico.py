# sistema_automatico.py
import os
import sys
import time
import schedule
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
import logging

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/sistema_auto.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

load_dotenv()

print("""
╔══════════════════════════════════════════════════╗
║    SISTEMA AUTOMÁTICO DE EDITAIS - SAÚDE        ║
║           (Produção com Google Sheets)          ║
╚══════════════════════════════════════════════════╝
""")

# Adicionar src ao path
sys.path.append(str(Path(__file__).parent))

# Verificar Google Sheets
planilha_id = os.getenv('GOOGLE_SHEETS_ID')
if not planilha_id or planilha_id == 'COLE_O_ID_DA_SUA_PLANILHA_AQUI':
    print("❌ Google Sheets não configurado")
    print("   Configure o .env com GOOGLE_SHEETS_ID")
    exit(1)

print(f"🔗 Google Sheets configurado: {planilha_id[:20]}...")
print(f"📊 Acesse: https://docs.google.com/spreadsheets/d/{planilha_id}")
print()

# Importar módulos
try:
    import gspread
    from google.oauth2.service_account import Credentials
    from src.captacao.fontes import ColetorEditais
    from src.processamento.filtro_ia import FiltroInteligente
    from src.utils.config import ConfigLoader
    
    print("✅ Módulos carregados")
    
except ImportError as e:
    logger.error(f"Erro ao importar módulos: {e}")
    print("❌ Instale as dependências: pip install gspread google-auth")
    exit(1)

class SistemaAutomatico:
    def __init__(self):
        self.coletor = ColetorEditais()
        self.filtro = FiltroInteligente()
        self.config = ConfigLoader().carregar_config()
        
        # Conectar ao Google Sheets
        self.client = None
        self.planilha = None
        self.aba = None
        self._conectar_gsheets()
        
        self.contador_execucoes = 0
        
    def _conectar_gsheets(self):
        """Conecta ao Google Sheets"""
        try:
            creds_file = os.getenv('GOOGLE_SHEETS_CREDENTIALS_FILE', 'credenciais.json')
            
            scopes = [
                'https://www.googleapis.com/auth/spreadsheets',
                'https://www.googleapis.com/auth/drive'
            ]
            
            creds = Credentials.from_service_account_file(creds_file, scopes=scopes)
            self.client = gspread.authorize(creds)
            self.planilha = self.client.open_by_key(planilha_id)
            
            # Acessar aba Editais
            try:
                self.aba = self.planilha.worksheet("Editais")
            except:
                self.aba = self.planilha.add_worksheet(title="Editais", rows="10000", cols="20")
                self._configurar_cabecalho()
            
            logger.info(f"Conectado ao Google Sheets: {self.planilha.title}")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao conectar Google Sheets: {e}")
            return False
    
    def _configurar_cabecalho(self):
        """Configura cabeçalho da planilha"""
        cabecalho = [
            "ID", "Título", "Órgão", "Data Publicação", "Data Encerramento",
            "Valor", "Categoria", "Fonte", "Link", "Score", "Status",
            "Urgência", "Data Processamento", "Observações"
        ]
        self.aba.append_row(cabecalho)
        logger.info("Cabeçalho configurado")
    
    def executar_coleta(self):
        """Executa uma coleta completa"""
        self.contador_execucoes += 1
        
        logger.info("=" * 60)
        logger.info(f"EXECUÇÃO #{self.contador_execucoes} - {datetime.now()}")
        logger.info("=" * 60)
        
        try:
            # Coletar
            editais = self.coletor.coletar_todos()
            logger.info(f"Coletados {len(editais)} editais")
            
            # Processar e salvar
            salvos = self._processar_e_salvar(editais)
            
            # Dashboard
            self._atualizar_dashboard(salvos)
            
            # Log de conclusão
            logger.info(f"✅ Execução #{self.contador_execucoes} concluída")
            logger.info(f"💾 {salvos} editais salvos no Google Sheets")
            
            # Mostrar no console também
            print(f"\n✅ Execução #{self.contador_execucoes} - {salvos} editais salvos")
            print(f"📊 Planilha atualizada: https://docs.google.com/spreadsheets/d/{planilha_id}")
            
        except Exception as e:
            logger.error(f"❌ Erro na execução: {e}")
            print(f"❌ Erro: {e}")
    
    def _processar_e_salvar(self, editais):
        """Processa e salva editais"""
        salvos = 0
        
        for edital in editais:
            try:
                # Filtrar
                relevante, score = self.filtro.filtrar_por_relevancia(
                    edital.get('resumo', ''),
                    edital.get('titulo', '')
                )
                
                if not relevante:
                    continue
                
                # Classificar
                categoria = self.filtro.classificar_categoria(edital.get('titulo', ''))
                
                # Determinar urgência
                urgente = self._verificar_urgencia(edital)
                
                # Preparar linha
                linha = [
                    edital.get('id', f'AUTO{self.contador_execucoes:03d}{salvos:03d}'),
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
                    "URGENTE" if urgente else "NORMAL",
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "Coleta automática"
                ]
                
                # Salvar
                self.aba.append_row(linha)
                salvos += 1
                
                logger.info(f"Salvo: {edital.get('titulo', '')[:40]}...")
                
            except Exception as e:
                logger.error(f"Erro ao processar edital: {e}")
        
        return salvos
    
    def _verificar_urgencia(self, edital):
        """Verifica se edital é urgente"""
        try:
            if 'data_encerramento' in edital:
                from datetime import datetime
                data_enc = datetime.strptime(edital['data_encerramento'], "%Y-%m-%d")
                dias = (data_enc - datetime.now()).days
                return dias <= 3
        except:
            pass
        
        # Verificar palavras-chave
        texto = f"{edital.get('titulo', '')} {edital.get('resumo', '')}".lower()
        palavras_urgentes = ['urgente', 'emergência', 'imediat', 'prioritário']
        return any(palavra in texto for palavra in palavras_urgentes)
    
    def _atualizar_dashboard(self, novos_editais):
        """Atualiza dashboard"""
        try:
            try:
                dashboard = self.planilha.worksheet("Dashboard")
            except:
                dashboard = self.planilha.add_worksheet(title="Dashboard", rows="30", cols="10")
            
            dados = [
                ["🏥 SISTEMA AUTOMÁTICO - EDITAIS SAÚDE"],
                [f"Última atualização: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"],
                [""],
                ["📊 ESTATÍSTICAS", "", "", "⚙️  SISTEMA"],
                ["Total Editais", "=COUNTA(Editais!A:A)-1", "", "Execuções", self.contador_execucoes],
                ["Editais Hoje", f"=COUNTIF(Editais!D:D, \"{datetime.now().strftime('%Y-%m-%d')}\")", "", "Novos Agora", novos_editais],
                ["Valor Total", "=SUM(Editais!F:F)", "", "Próxima", self._proxima_execucao()],
                [""],
                ["🔔 STATUS DO SISTEMA"],
                ["🟢 OPERACIONAL", datetime.now().strftime("%H:%M:%S"), "Modo", "AUTOMÁTICO"]
            ]
            
            dashboard.update('A1', dados)
            logger.info("Dashboard atualizado")
            
        except Exception as e:
            logger.error(f"Erro no dashboard: {e}")
    
    def _proxima_execucao(self):
        """Calcula próxima execução"""
        agora = datetime.now()
        proxima = agora.replace(hour=(agora.hour + 6) % 24)
        return proxima.strftime("%H:%M")
    
    def iniciar(self, intervalo_horas=6):
        """Inicia o sistema automático"""
        logger.info(f"Iniciando sistema automático (intervalo: {intervalo_horas}h)")
        print(f"\n🔄 Sistema iniciado. Coletando a cada {intervalo_horas} horas.")
        print("📌 Pressione Ctrl+C para parar")
        print(f"📊 Acompanhe: https://docs.google.com/spreadsheets/d/{planilha_id}")
        print()
        
        # Executar agora
        self.executar_coleta()
        
        # Agendar
        schedule.every(intervalo_horas).hours.do(self.executar_coleta)
        
        # Loop principal
        while True:
            try:
                schedule.run_pending()
                time.sleep(60)
                
                # Mostrar status a cada hora
                if datetime.now().minute == 0:
                    print(f"⏰ Sistema ativo. Próxima coleta em {schedule.idle_seconds()//3600}h{schedule.idle_seconds()%3600//60}min")
                    
            except KeyboardInterrupt:
                print("\n\n🛑 Sistema interrompido pelo usuário")
                logger.info("Sistema interrompido")
                break
            except Exception as e:
                logger.error(f"Erro no loop principal: {e}")
                time.sleep(300)

def main():
    """Função principal"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Sistema Automático de Editais')
    parser.add_argument('--intervalo', type=int, default=6, help='Intervalo em horas')
    parser.add_argument('--once', action='store_true', help='Executar apenas uma vez')
    
    args = parser.parse_args()
    
    sistema = SistemaAutomatico()
    
    if args.once:
        sistema.executar_coleta()
    else:
        sistema.iniciar(intervalo_horas=args.intervalo)

if __name__ == "__main__":
    main()
