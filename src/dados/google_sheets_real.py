import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
from datetime import datetime
import os
from pathlib import Path
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class GoogleSheetsManagerReal:
    def __init__(self):
        self.scope = [
            'https://www.googleapis.com/auth/spreadsheets',
            'https://www.googleapis.com/auth/drive'
        ]
        self.client = None
        self.planilha = None
        self.aba = None
        
    def conectar(self) -> bool:
        """Conecta ao Google Sheets usando credenciais"""
        try:
            # Verificar se há credenciais configuradas
            creds_file = os.getenv('GOOGLE_SHEETS_CREDENTIALS_FILE', 'credenciais.json')
            planilha_id = os.getenv('GOOGLE_SHEETS_ID')
            
            if not planilha_id or planilha_id == 'COLE_AQUI_O_ID_DA_SUA_PLANILHA':
                logger.warning("ID da planilha não configurado no .env")
                return False
            
            if not Path(creds_file).exists():
                logger.error(f"Arquivo de credenciais não encontrado: {creds_file}")
                return False
            
            # Autenticar
            creds = Credentials.from_service_account_file(creds_file, scopes=self.scope)
            self.client = gspread.authorize(creds)
            
            # Abrir planilha
            self.planilha = self.client.open_by_key(planilha_id)
            
            # Tentar abrir aba "Editais" ou criar se não existir
            try:
                self.aba = self.planilha.worksheet("Editais")
            except gspread.exceptions.WorksheetNotFound:
                self.aba = self.planilha.add_worksheet(title="Editais", rows="1000", cols="20")
                self._configurar_cabecalho()
            
            logger.info(f"✅ Conectado ao Google Sheets: {self.planilha.title}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao conectar ao Google Sheets: {e}")
            return False
    
    def _configurar_cabecalho(self):
        """Configura cabeçalho da planilha"""
        cabecalho = [
            "ID", "Título", "Órgão", "Data Publicação", "Data Encerramento",
            "Valor Estimado", "Categoria", "Fonte", "Link", "Score Relevância",
            "Status", "Urgência", "Valor Potencial", "Data Processamento",
            "Observações", "Ações"
        ]
        self.aba.append_row(cabecalho)
        logger.info("Cabeçalho configurado na planilha")
    
    def adicionar_edital(self, edital_data: Dict[str, Any]) -> bool:
        """Adiciona um novo edital à planilha"""
        try:
            if not self.aba:
                if not self.conectar():
                    return False
            
            # Preparar dados para a linha
            linha = [
                edital_data.get('id', ''),
                edital_data.get('titulo', ''),
                edital_data.get('orgao', ''),
                edital_data.get('data_publicacao', ''),
                edital_data.get('data_encerramento', ''),
                edital_data.get('valor_estimado', ''),
                edital_data.get('categoria', ''),
                edital_data.get('fonte', ''),
                edital_data.get('link', ''),
                edital_data.get('relevancia_score', ''),
                edital_data.get('status', ''),
                edital_data.get('urgencia', ''),
                edital_data.get('valor_potencial', ''),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                edital_data.get('observacoes', ''),
                "="  # Coluna para ações manuais
            ]
            
            # Adicionar linha
            self.aba.append_row(linha)
            
            logger.info(f"✅ Edital adicionado: {edital_data.get('titulo', '')[:40]}...")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao adicionar edital: {e}")
            return False
    
    def verificar_duplicado(self, edital_id: str) -> bool:
        """Verifica se edital já existe na planilha"""
        try:
            if not self.aba:
                return False
            
            # Buscar ID na coluna A
            celula = self.aba.find(edital_id, in_column=1)
            return celula is not None
            
        except Exception as e:
            logger.error(f"Erro ao verificar duplicado: {e}")
            return False
    
    def criar_dashboard(self):
        """Cria aba de dashboard com estatísticas"""
        try:
            # Criar ou acessar aba Dashboard
            try:
                dashboard = self.planilha.worksheet("Dashboard")
            except gspread.exceptions.WorksheetNotFound:
                dashboard = self.planilha.add_worksheet(title="Dashboard", rows="50", cols="10")
            
            # Limpar dashboard
            dashboard.clear()
            
            # Obter dados da aba principal
            dados = self.aba.get_all_records()
            if not dados:
                dashboard.update('A1', [["Dashboard - Sem dados disponíveis"]])
                return
            
            df = pd.DataFrame(dados)
            
            # Calcular estatísticas
            total = len(df)
            relevantes = len(df[df['Status'] == 'RELEVANTE']) if 'Status' in df.columns else 0
            
            # Tentar calcular valor total
            valor_total = 0
            if 'Valor Estimado' in df.columns:
                for valor in df['Valor Estimado']:
                    if isinstance(valor, str) and 'R$' in valor:
                        try:
                            valor_limpo = valor.replace('R$', '').replace('.', '').replace(',', '.').strip()
                            valor_total += float(valor_limpo)
                        except:
                            pass
            
                  # Preparar dados para dashboard
            dashboard_data = [
                ["📊 DASHBOARD - EDITAIS DE SAÚDE"],
                ["Atualizado em", datetime.now().strftime("%d/%m/%Y %H:%M")],
                [""],
                ["MÉTRICAS PRINCIPAIS", ""],
                ["Total de Editais", total],
                ["Editais Relevantes", relevantes],
                ["Taxa de Relevância", f"{(relevantes/total*100):.1f}%" if total > 0 else "0%"],
                ["Valor Total Estimado", f"R$ {valor_total:,.2f}"],
                [""],
                ["DISTRIBUIÇÃO POR CATEGORIA", ""]
            ]
            
            # Adicionar categorias se existirem
            if 'Categoria' in df.columns:
                categorias = df['Categoria'].value_counts()
                for categoria, quantidade in categorias.items():
                    dashboard_data.append([categoria, quantidade])
            
            # Adicionar por status
            dashboard_data.append([""])
            dashboard_data.append(["DISTRIBUIÇÃO POR STATUS", ""])
            if 'Status' in df.columns:
                status = df['Status'].value_counts()
                for st, qtd in status.items():
                    dashboard_data.append([st, qtd])
            
            # Adicionar por fonte
            dashboard_data.append([""])
            dashboard_data.append(["DISTRIBUIÇÃO POR FONTE", ""])
            if 'Fonte' in df.columns:
                fontes = df['Fonte'].value_counts()
                for fonte, qtd in fontes.items():
                    dashboard_data.append([fonte, qtd])
            
            # Atualizar dashboard
            dashboard.update('A1', dashboard_data)
            
            # Formatação básica
            dashboard.format('A1:A2', {'textFormat': {'bold': True, 'fontSize': 12}})
            dashboard.format('A4:A9', {'textFormat': {'bold': True}})
            
            logger.info("✅ Dashboard atualizado no Google Sheets")
            
        except Exception as e:
            logger.error(f"❌ Erro ao criar dashboard: {e}")
    
    def limpar_planilha(self, confirmar: bool = False):
        """Limpa a planilha (apenas para desenvolvimento)"""
        if not confirmar:
            logger.warning("Função de limpeza requer confirmação")
            return False
        
        try:
            # Manter apenas cabeçalho
            self.aba.clear()
            self._configurar_cabecalho()
            logger.info("✅ Planilha limpa")
            return True
        except Exception as e:
            logger.error(f"❌ Erro ao limpar planilha: {e}")
            return False
    
    def exportar_para_excel(self, caminho: str = "data/output/backup"):
        """Exporta dados para Excel local"""
        try:
            os.makedirs(caminho, exist_ok=True)
            
            dados = self.aba.get_all_records()
            df = pd.DataFrame(dados)
            
            if not df.empty:
                arquivo = f"{caminho}/backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
                df.to_excel(arquivo, index=False)
                logger.info(f"✅ Backup salvo em: {arquivo}")
                return arquivo
            
        except Exception as e:
            logger.error(f"❌ Erro ao exportar para Excel: {e}")
        
        return None
