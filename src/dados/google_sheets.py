import pandas as pd
from datetime import datetime
import os
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class GoogleSheetsManager:
    def __init__(self):
        self.dados = []
        
    def conectar_planilha(self, planilha_id: str, aba: str = "Editais") -> bool:
        """Simula conexão com Google Sheets"""
        logger.info("Modo simulado: usando armazenamento local")
        return True
    
    def adicionar_edital(self, edital_data: Dict[str, Any]) -> bool:
        """Adiciona um novo edital (versão local)"""
        try:
            # Adicionar data de processamento
            edital_data['data_processamento'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.dados.append(edital_data)
            
            # Salvar em CSV local
            self.salvar_local()
            
            logger.info(f"Edital adicionado: {edital_data.get('titulo', '')[:30]}...")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao adicionar edital: {e}")
            return False
    
    def salvar_local(self):
        """Salva dados em CSV local"""
        try:
            if self.dados:
                df = pd.DataFrame(self.dados)
                
                # Ordenar por score de relevância
                if 'relevancia_score' in df.columns:
                    df = df.sort_values('relevancia_score', ascending=False)
                
                # Criar pasta de output se não existir
                os.makedirs('data/output', exist_ok=True)
                
                # Salvar CSV
                csv_path = f'data/output/editais_{datetime.now().strftime("%Y%m%d_%H%M")}.csv'
                df.to_csv(csv_path, index=False, encoding='utf-8-sig')
                logger.info(f"Dados salvos em: {csv_path}")
                
                # Salvar também em Excel
                excel_path = f'data/output/editais_{datetime.now().strftime("%Y%m%d")}.xlsx'
                df.to_excel(excel_path, index=False)
                
        except Exception as e:
            logger.error(f"Erro ao salvar dados locais: {e}")
    
    def criar_dashboard(self):
        """Cria relatório/dashboard local"""
        try:
            if not self.dados:
                logger.info("Nenhum dado para dashboard")
                return
            
            df = pd.DataFrame(self.dados)
            
            # Criar resumo
            resumo = {
                'total_editais': len(df),
                'editais_relevantes': len(df[df.get('status') == 'RELEVANTE']),
                'valor_total': df.get('valor_estimado', pd.Series([0])).apply(
                    lambda x: float(str(x).replace('R$', '').replace('.', '').replace(',', '.').strip())
                    if str(x).replace('.', '').replace(',', '').replace('R$', '').strip().isdigit()
                    else 0
                ).sum(),
                'categorias': df.get('categoria', 'outros').value_counts().to_dict()
            }
            
            # Salvar resumo
            resumo_path = 'data/output/resumo.txt'
            with open(resumo_path, 'w', encoding='utf-8') as f:
                f.write("=== RESUMO DO SISTEMA ===\n")
                f.write(f"Data: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Total de editais: {resumo['total_editais']}\n")
                f.write(f"Editais relevantes: {resumo['editais_relevantes']}\n")
                f.write(f"Valor total estimado: R$ {resumo['valor_total']:,.2f}\n\n")
                f.write("Distribuição por categoria:\n")
                for cat, qtd in resumo['categorias'].items():
                    f.write(f"  {cat}: {qtd}\n")
            
            logger.info(f"Dashboard salvo em: {resumo_path}")
            
        except Exception as e:
            logger.error(f"Erro ao criar dashboard: {e}")
