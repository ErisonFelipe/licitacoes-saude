# sistema_com_gsheets.py - Sistema com Google Sheets integrado
import sys
import os
import schedule
import time
from datetime import datetime
import logging
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Adicionar src ao path
sys.path.append(str(Path(__file__).parent))

try:
    from src.captacao.fontes import ColetorEditais
    from src.processamento.filtro_ia import FiltroInteligente
    from src.utils.logger import setup_logger
    from src.utils.config import ConfigLoader
    HAS_MODULES = True
except ImportError:
    HAS_MODULES = False

# Importar Google Sheets
try:
    import gspread
    from google.oauth2.service_account import Credentials
    HAS_GSHEETS = True
except ImportError:
    HAS_GSHEETS = False

class SistemaComGoogleSheets:
    def __init__(self, modo: str = "dev"):
        self.modo = modo
        self.logger = setup_logger(__name__)
        self.config = ConfigLoader().carregar_config()
        
        # Inicializar componentes
        if HAS_MODULES:
            self.coletor = ColetorEditais()
            self.filtro_ia = FiltroInteligente()
        else:
            self.coletor = None
            self.filtro_ia = None
        
        # Conectar ao Google Sheets
        self.gs_client = None
        self.planilha = None
        self.aba = None
        self.conectado_gs = self._conectar_google_sheets()
        
        self.editais_processados = 0
        self.editais_relevantes = 0
        
        self.logger.info(f"Sistema iniciado em modo: {modo}")
        if self.conectado_gs:
            self.logger.info("✅ Conectado ao Google Sheets")
        else:
            self.logger.warning("⚠️  Google Sheets não disponível")
    
    def _conectar_google_sheets(self):
        """Conecta ao Google Sheets"""
        if not HAS_GSHEETS:
            self.logger.warning("Bibliotecas do Google Sheets não instaladas")
            return False
        
        try:
            planilha_id = os.getenv('GOOGLE_SHEETS_ID')
            creds_file = os.getenv('GOOGLE_SHEETS_CREDENTIALS_FILE', 'credenciais.json')
            
            if not planilha_id or planilha_id == 'COLE_O_ID_DA_SUA_PLANILHA_AQUI':
                self.logger.warning("ID da planilha não configurado")
                return False
            
            if not Path(creds_file).exists():
                self.logger.error(f"Arquivo de credenciais não encontrado: {creds_file}")
                return False
            
            # Configurar escopos
            scopes = [
                'https://www.googleapis.com/auth/spreadsheets',
                'https://www.googleapis.com/auth/drive'
            ]
            
            # Autenticar
            creds = Credentials.from_service_account_file(creds_file, scopes=scopes)
            self.gs_client = gspread.authorize(creds)
            
            # Abrir planilha
            self.planilha = self.gs_client.open_by_key(planilha_id)
            
            # Criar ou acessar aba
            try:
                self.aba = self.planilha.worksheet("Editais")
            except gspread.exceptions.WorksheetNotFound:
                self.aba = self.planilha.add_worksheet(title="Editais", rows="1000", cols="20")
                self._configurar_cabecalho()
            
            self.logger.info(f"📊 Conectado à planilha: {self.planilha.title}")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Erro ao conectar ao Google Sheets: {e}")
            return False
    
    def _configurar_cabecalho(self):
        """Configura cabeçalho da planilha"""
        cabecalho = [
            "ID", "Título", "Órgão", "Data Publicação", "Data Encerramento",
            "Valor", "Categoria", "Fonte", "Link", "Score", "Status",
            "Urgência", "Data Processamento", "Observações"
        ]
        self.aba.append_row(cabecalho)
        self.logger.info("📝 Cabeçalho configurado")
    
    def executar_coleta_completa(self):
        """Executa coleta completa"""
        self.logger.info("=" * 60)
        self.logger.info(f"🚀 Iniciando coleta - {datetime.now()}")
        self.logger.info("=" * 60)
        
        try:
            # Coletar editais
            if self.coletor:
                editais = self.coletor.coletar_todos()
            else:
                editais = self._dados_exemplo()
            
            self.logger.info(f"📊 Coletados: {len(editais)} editais")
            
            # Processar
            editais_processados = self._processar_editais(editais)
            
            # Salvar no Google Sheets
            self._salvar_no_gsheets(editais_processados)
            
            # Gerar relatório
            self._gerar_relatorio(editais_processados)
            
            self.logger.info("✅ Coleta concluída!")
            
        except Exception as e:
            self.logger.error(f"❌ Erro: {e}", exc_info=True)
    
    def _dados_exemplo(self):
        """Dados de exemplo para teste"""
        return [
            {
                'id': 'GS001',
                'titulo': 'TESTE GOOGLE SHEETS - MEDICAMENTOS',
                'orgao': 'HOSPITAL TESTE',
                'data_publicacao': datetime.now().strftime("%Y-%m-%d"),
                'data_encerramento': (datetime.now() + timedelta(days=15)).strftime("%Y-%m-%d"),
                'valor': 'R$ 100.000,00',
                'categoria': 'medicamentos',
                'fonte': 'Teste Google Sheets',
                'link': 'https://exemplo.com',
                'resumo': 'Teste de integração com Google Sheets'
            }
        ]
    
    def _processar_editais(self, editais):
        """Processa editais"""
        editais_processados = []
        
        for edital in editais:
            try:
                # Simular processamento
                edital['status'] = 'RELEVANTE'
                edital['score'] = 0.85
                edital['urgencia'] = 'NORMAL'
                edital['data_processamento'] = datetime.now().strftime("%Y-%m-%d %H:%M")
                edital['observacoes'] = 'Processado automaticamente'
                
                editais_processados.append(edital)
                
            except Exception as e:
                self.logger.error(f"Erro ao processar edital: {e}")
        
        return editais_processados
    
    def _salvar_no_gsheets(self, editais):
        """Salva editais no Google Sheets"""
        if not self.conectado_gs or not editais:
            return
        
        salvos = 0
        
        for edital in editais:
            try:
                # Preparar linha
                linha = [
                    edital.get('id', ''),
                    edital.get('titulo', ''),
                    edital.get('orgao', ''),
                    edital.get('data_publicacao', ''),
                    edital.get('data_encerramento', ''),
                    edital.get('valor', ''),
                    edital.get('categoria', ''),
                    edital.get('fonte', ''),
                    edital.get('link', ''),
                    edital.get('score', ''),
                    edital.get('status', ''),
                    edital.get('urgencia', ''),
                    edital.get('data_processamento', ''),
                    edital.get('observacoes', '')
                ]
                
                # Adicionar à planilha
                self.aba.append_row(linha)
                salvos += 1
                
                self.logger.info(f"💾 Salvo: {edital.get('titulo', '')[:30]}...")
                
            except Exception as e:
                self.logger.error(f"Erro ao salvar no Google Sheets: {e}")
        
        if salvos > 0:
            self.logger.info(f"✅ {salvos} editais salvos no Google Sheets")
            self._criar_dashboard()
    
    def _criar_dashboard(self):
        """Cria dashboard na planilha"""
        try:
            # Criar ou acessar aba Dashboard
            try:
                dashboard = self.planilha.worksheet("Dashboard")
            except gspread.exceptions.WorksheetNotFound:
                dashboard = self.planilha.add_worksheet(title="Dashboard", rows="50", cols="10")
            
            # Dados do dashboard
            dados = [
                ["📊 DASHBOARD - EDITAIS DE SAÚDE"],
                [f"Atualizado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}"],
                [""],
                ["Total de Editais:", "=COUNTA(Editais!A:A)-1"],
                ["Editais Hoje:", f"=COUNTIF(Editais!D:D, \"{datetime.now().strftime('%Y-%m-%d')}\")"],
                ["Valor Total:", "=SUM(Editais!F:F)"],
                [""],
                ["Última Atualização:", datetime.now().strftime("%d/%m/%Y %H:%M:%S")]
            ]
            
            dashboard.update('A1', dados)
            self.logger.info("📈 Dashboard atualizado")
            
        except Exception as e:
            self.logger.error(f"Erro ao criar dashboard: {e}")
    
    def _gerar_relatorio(self, editais):
        """Gera relatório final"""
        self.logger.info("=" * 60)
        self.logger.info("📋 RELATÓRIO FINAL")
        self.logger.info("=" * 60)
        self.logger.info(f"Total processados: {len(editais)}")
        
        if self.conectado_gs:
            self.logger.info(f"💾 Dados salvos no Google Sheets")
            self.logger.info(f"📊 Acesse: https://docs.google.com/spreadsheets/d/{os.getenv('GOOGLE_SHEETS_ID')}")
        
        self.logger.info("=" * 60)
    
    def executar_continuamente(self, intervalo_horas: int = 6):
        """Executa continuamente"""
        self.logger.info(f"🔄 Execução contínua (intervalo: {intervalo_horas}h)")
        
        self.executar_coleta_completa()
        
        schedule.every(intervalo_horas).hours.do(self.executar_coleta_completa)
        
        while True:
            try:
                schedule.run_pending()
                time.sleep(60)
            except KeyboardInterrupt:
                self.logger.info("⏹️  Interrompido")
                break
            except Exception as e:
                self.logger.error(f"Erro: {e}")
                time.sleep(300)

def main():
    """Função principal"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Sistema com Google Sheets')
    parser.add_argument('--modo', choices=['prod', 'dev'], default='dev')
    parser.add_argument('--intervalo', type=int, default=6)
    parser.add_argument('--once', action='store_true')
    
    args = parser.parse_args()
    
    sistema = SistemaComGoogleSheets(modo=args.modo)
    
    if args.once:
        sistema.executar_coleta_completa()
    else:
        sistema.executar_continuamente(args.intervalo)

if __name__ == "__main__":
    main()

from datetime import timedelta
