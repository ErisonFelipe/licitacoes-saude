#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sistema de Editais com APIs Reais
"""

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

from src.captacao.api_client import APIClient
from src.processamento.filtro_ia import FiltroInteligente
from src.dados.google_sheets_real import GoogleSheetsManagerReal
from src.utils.logger import setup_logger
from src.utils.config import ConfigLoader

class SistemaEditaisAPI:
    def __init__(self, modo: str = "dev"):
        """
        Inicializa o sistema com APIs reais
        """
        self.modo = modo
        self.logger = setup_logger(__name__)
        self.config_loader = ConfigLoader()
        self.config = self.config_loader.carregar_config()
        self.apis_config = self.config_loader.carregar_apis_config()
        
        # Inicializar componentes
        self.api_client = APIClient(self.apis_config)
        self.filtro_ia = FiltroInteligente()
        self.sheets_manager = GoogleSheetsManagerReal()
        
        # Conectar ao Google Sheets
        self.conectado_gs = self.sheets_manager.conectar()
        
        self.editais_processados = 0
        self.editais_relevantes = 0
        
        self.logger.info(f"🚀 Sistema iniciado em modo: {modo}")
        if self.conectado_gs:
            self.logger.info("✅ Conectado ao Google Sheets")
        else:
            self.logger.warning("⚠️  Google Sheets não disponível - salvando localmente")
        
    def executar_coleta_completa(self):
        """Executa o fluxo completo com APIs reais"""
        self.logger.info("=" * 70)
        self.logger.info(f"🌐 COLETA COM APIs REAIS - {datetime.now()}")
        self.logger.info("=" * 70)
        
        try:
            # 1. Coletar editais de APIs reais
            editais_coletados = self._coletar_editais_apis()
            
            # 2. Processar cada edital
            editais_processados = self._processar_editais(editais_coletados)
            
            # 3. Salvar dados
            if editais_processados:
                self._salvar_dados(editais_processados)
            
            # 4. Gerar relatório completo
            self._gerar_relatorio_detalhado(editais_processados)
            
            self.logger.info("🎉 Coleta concluída com sucesso!")
            
        except Exception as e:
            self.logger.error(f"💥 Erro na execução: {e}", exc_info=True)
            
    def _coletar_editais_apis(self) -> list:
        """Coleta editais usando APIs reais"""
        self.logger.info("🔍 Coletando editais de APIs...")
        
        todos_editais = []
        
        # Termos de busca das APIs
        termos = self.apis_config.get('busca', {}).get('termos_saude', ['saúde', 'hospital'])
        
        # 1. Portal de Compras
        self.logger.info("📊 Buscando no Portal de Compras...")
        editais_portal = self.api_client.buscar_portal_compras(termos, dias=7)
        self.logger.info(f"   ✅ {len(editais_portal)} editais encontrados")
        todos_editais.extend(editais_portal)
        
        # 2. Diário Oficial da União
        self.logger.info("📰 Buscando no Diário Oficial...")
        editais_dou = self.api_client.buscar_dou(termos, dias=3)
        self.logger.info(f"   ✅ {len(editais_dou)} editais encontrados")
        todos_editais.extend(editais_dou)
        
        self.logger.info(f"📈 Total coletado das APIs: {len(todos_editais)} editais")
        
        # Se APIs não retornarem nada, usar dados simulados
        if not todos_editais:
            self.logger.warning("⚠️  APIs não retornaram dados, usando dados de exemplo")
            todos_editais = self._dados_exemplo_fallback()
        
        return todos_editais
    
    def _dados_exemplo_fallback(self) -> list:
        """Dados de exemplo se as APIs falharem"""
        from datetime import datetime, timedelta
        
        return [
            {
                'id': 'API001',
                'titulo': 'PREGÃO ELETRÔNICO PARA MEDICAMENTOS HOSPITALARES',
                'orgao': 'SECRETARIA ESTADUAL DE SAÚDE',
                'data_publicacao': datetime.now().strftime("%Y-%m-%d"),
                'data_encerramento': (datetime.now() + timedelta(days=15)).strftime("%Y-%m-%d"),
                'valor': 'R$ 450.000,00',
                'modalidade': 'Pregão Eletrônico',
                'link': 'https://exemplo.com/edital/001',
                'fonte': 'Portal de Compras Gov',
                'resumo': 'Aquisição de medicamentos para hospitais estaduais',
                'objeto': 'Medicamentos diversos para uso hospitalar'
            },
            {
                'id': 'API002',
                'titulo': 'AQUISIÇÃO DE EQUIPAMENTOS PARA LABORATÓRIO',
                'orgao': 'HOSPITAL UNIVERSITÁRIO',
                'data_publicacao': (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d"),
                'data_encerramento': (datetime.now() + timedelta(days=12)).strftime("%Y-%m-%d"),
                'valor': 'R$ 280.000,00',
                'modalidade': 'Concorrência',
                'link': 'https://exemplo.com/edital/002',
                'fonte': 'Diário Oficial da União',
                'resumo': 'Compra de equipamentos para laboratório de análises clínicas',
                'objeto': 'Equipamentos laboratoriais diversos'
            }
        ]
    
    def _processar_edital(self, edital: dict) -> dict:
        """Processa um edital com IA"""
        try:
            titulo = edital.get('titulo', 'Sem título')
            self.logger.info(f"🔄 Processando: {titulo[:40]}...")
            
            # Verificar duplicado no Google Sheets
            if self.conectado_gs and self.sheets_manager.verificar_duplicado(edital.get('id', '')):
                self.logger.info(f"⏭️  Duplicado - pulando")
                edital['status'] = 'DUPLICADO'
                return edital
            
            # Texto para análise
            texto_analise = f"{titulo} {edital.get('resumo', '')} {edital.get('objeto', '')}"
            
            # Filtro de IA
            relevante, score = self.filtro_ia.filtrar_por_relevancia(
                texto_analise,
                titulo
            )
            
            if not relevante:
                edital['status'] = 'IRRELEVANTE'
                edital['relevancia_score'] = round(score, 3)
                return edital
            
            # Classificação
            categoria = self.filtro_ia.classificar_categoria(texto_analise)
            edital['categoria'] = categoria
            
            # Análise de urgência
            edital['urgencia'] = self._analisar_urgencia(edital)
            
            # Valor potencial
            edital['valor_potencial'] = self._calcular_valor_potencial(edital, score)
            
            # Marcar como relevante
            edital['status'] = 'RELEVANTE'
            edital['relevancia_score'] = round(score, 3)
            edital['data_processamento'] = datetime.now().isoformat()
            
            self.editais_relevantes += 1
            self.logger.info(f"✅ RELEVANTE - Score: {score:.3f}, Cat: {categoria}")
            
            return edital
            
        except Exception as e:
            self.logger.error(f"❌ Erro no processamento: {e}")
            edital['status'] = 'ERRO'
            return edital
    
    def _analisar_urgencia(self, edital: dict) -> str:
        """Analisa urgência do edital"""
        try:
            if 'data_encerramento' in edital:
                from datetime import datetime
                data_enc = datetime.strptime(edital['data_encerramento'], "%Y-%m-%d")
                dias_restantes = (data_enc - datetime.now()).days
                
                if dias_restantes <= 3:
                    return 'URGENTE'
                elif dias_restantes <= 7:
                    return 'ALTA'
                elif dias_restantes <= 15:
                    return 'MÉDIA'
            
            # Verificar palavras-chave
            texto = f"{edital.get('titulo', '')} {edital.get('resumo', '')}".lower()
            if any(palavra in texto for palavra in ['urgente', 'emergência', 'imediat', 'prioritário']):
                return 'ALTA'
            
            return 'NORMAL'
            
        except:
            return 'NORMAL'
    
    def _calcular_valor_potencial(self, edital: dict, score: float) -> float:
        """Calcula valor potencial do edital"""
        try:
            valor_str = edital.get('valor', '0')
            if 'R$' in valor_str:
                valor_limpo = valor_str.replace('R$', '').replace('.', '').replace(',', '.').strip()
                valor = float(valor_limpo)
                return valor * score
        except:
            pass
        
        return 0.0
    
    def _processar_editais(self, editais: list) -> list:
        """Processa todos os editais"""
        self.logger.info(f"⚙️  Processando {len(editais)} editais...")
        
        editais_processados = []
        
        for i, edital in enumerate(editais, 1):
            self.logger.info(f"📝 [{i}/{len(editais)}] {edital.get('titulo', '')[:50]}...")
            
            edital_processado = self._processar_edital(edital)
            editais_processados.append(edital_processado)
            
            self.editais_processados += 1
            
            # Pausa para não sobrecarregar
            time.sleep(0.1)
        
        return editais_processados
    
    def _salvar_dados(self, editais: list):
        """Salva dados processados"""
        self.logger.info("💾 Salvando dados...")
        
        editais_relevantes = [e for e in editais if e.get('status') == 'RELEVANTE']
        salvos = 0
        
        if not editais_relevantes:
            self.logger.info("📭 Nenhum edital relevante para salvar")
            return
        
        for edital in editais_relevantes:
            try:
                if self.conectado_gs:
                    if self.sheets_manager.adicionar_edital(edital):
                        salvos += 1
                else:
                    # Salvar localmente
                    self._salvar_local(edital)
                    salvos += 1
                    
            except Exception as e:
                self.logger.error(f"Erro ao salvar: {e}")
        
        if salvos > 0:
            self.logger.info(f"✅ {salvos} editais salvos")
            
            # Dashboard e backup
            if self.conectado_gs:
                try:
                    self.sheets_manager.criar_dashboard()
                    self.sheets_manager.exportar_para_excel()
                    self.logger.info("📊 Dashboard e backup atualizados")
                except Exception as e:
                    self.logger.error(f"Erro no dashboard: {e}")
    
    def _salvar_local(self, edital: dict):
        """Salva edital localmente em CSV"""
        import csv
        import os
        
        arquivo = 'data/output/editais_api.csv'
        file_exists = os.path.exists(arquivo)
        
        with open(arquivo, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=edital.keys())
            
            if not file_exists:
                writer.writeheader()
            
            writer.writerow(edital)
    
    def _gerar_relatorio_detalhado(self, editais: list):
        """Gera relatório detalhado"""
        self.logger.info("📊 Gerando relatório detalhado...")
        
        editais_relevantes = [e for e in editais if e.get('status') == 'RELEVANTE']
        categorias = {}
        fontes = {}
        valor_total = 0
        
        for e in editais_relevantes:
            # Categorias
            cat = e.get('categoria', 'outros')
            categorias[cat] = categorias.get(cat, 0) + 1
            
            # Fontes
            fonte = e.get('fonte', 'desconhecida')
            fontes[fonte] = fontes.get(fonte, 0) + 1
            
            # Valor
            valor_total += e.get('valor_potencial', 0)
        
        # Relatório
        self.logger.info("=" * 70)
        self.logger.info("📋 RELATÓRIO DETALHADO")
        self.logger.info("=" * 70)
        self.logger.info(f"📈 Total processados: {len(editais)}")
        self.logger.info(f"✅ Relevantes: {len(editais_relevantes)}")
        self.logger.info(f"💰 Valor potencial total: R$ {valor_total:,.2f}")
        
        if categorias:
            self.logger.info("\n🏷️  Distribuição por categoria:")
            for cat, qtd in sorted(categorias.items(), key=lambda x: x[1], reverse=True):
                self.logger.info(f"   {cat}: {qtd}")
        
        if fontes:
            self.logger.info("\n🌐 Fontes de dados:")
            for fonte, qtd in fontes.items():
                self.logger.info(f"   {fonte}: {qtd}")
        
        if editais_relevantes:
            self.logger.info("\n🏆 Principais oportunidades:")
            for i, edital in enumerate(sorted(editais_relevantes, 
                                              key=lambda x: x.get('valor_potencial', 0), 
                                              reverse=True)[:3], 1):
                self.logger.info(f"{i}. {edital.get('titulo')}")
                self.logger.info(f"   Valor: {edital.get('valor')}")
                self.logger.info(f"   Score: {edital.get('relevancia_score', 0):.3f}")
                self.logger.info(f"   Urgência: {edital.get('urgencia', 'NORMAL')}")
        
        self.logger.info("=" * 70)
    
    def executar_continuamente(self, intervalo_horas: int = 6):
        """Executa o sistema continuamente"""
        self.logger.info(f"🔄 Iniciando execução contínua (intervalo: {intervalo_horas}h)")
        
        # Executar agora
        self.executar_coleta_completa()
        
        # Agendar
        schedule.every(intervalo_horas).hours.do(self.executar_coleta_completa)
        
        # Loop principal
        while True:
            try:
                schedule.run_pending()
                time.sleep(60)  # Verificar a cada minuto
                
                # Log de status a cada hora
                if datetime.now().minute == 0:
                    self.logger.info("⏰ Sistema ativo e monitorando...")
                    
            except KeyboardInterrupt:
                self.logger.info("⏹️  Execução interrompida pelo usuário")
                break
            except Exception as e:
                self.logger.error(f"⚠️  Erro no loop principal: {e}")
                time.sleep(300)  # Esperar 5 minutos em caso de erro

def main():
    """Função principal"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Sistema de Editais com APIs Reais'
    )
    parser.add_argument(
        '--modo',
        choices=['prod', 'dev', 'test'],
        default='dev',
        help='Modo de execução'
    )
    parser.add_argument(
        '--intervalo',
        type=int,
        default=6,
        help='Intervalo em horas para execução contínua'
    )
    parser.add_argument(
        '--once',
        action='store_true',
        help='Executar apenas uma vez'
    )
    parser.add_argument(
        '--teste-api',
        action='store_true',
        help='Testar apenas as APIs sem processar'
    )
    
    args = parser.parse_args()
    
    if args.teste_api:
        # Teste rápido das APIs
        from src.captacao.api_client import APIClient
        from src.utils.config import ConfigLoader
        
        config_loader = ConfigLoader()
        apis_config = config_loader.carregar_apis_config()
        api_client = APIClient(apis_config)
        
        termos = ['saúde', 'hospital']
        print(f"\n🔍 Testando APIs com termos: {termos}")
        
        print("\n📊 Portal de Compras:")
        editais = api_client.buscar_portal_compras(termos, dias=2)
        print(f"   ✅ {len(editais)} editais encontrados")
        for e in editais[:2]:
            print(f"   - {e.get('titulo', '')[:60]}...")
        
        print("\n📰 Diário Oficial:")
        editais = api_client.buscar_dou(termos, dias=2)
        print(f"   ✅ {len(editais)} editais encontrados")
        for e in editais[:2]:
            print(f"   - {e.get('titulo', '')[:60]}...")
        
        return
    
    # Sistema completo
    sistema = SistemaEditaisAPI(modo=args.modo)
    
    if args.once:
        sistema.executar_coleta_completa()
    else:
        sistema.executar_continuamente(intervalo_horas=args.intervalo)

if __name__ == "__main__":
    main()
