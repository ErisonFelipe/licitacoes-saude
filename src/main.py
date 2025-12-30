#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sistema Inteligente para Captação e Análise de Editais de Licitação em Saúde
"""

import sys
import os
import schedule
import time
from datetime import datetime
import logging
from pathlib import Path

# Adicionar src ao path
sys.path.append(str(Path(__file__).parent))

from src.captacao.fontes import ColetorEditais
from src.processamento.filtro_ia import FiltroInteligente
from src.dados.google_sheets import GoogleSheetsManager
from src.utils.logger import setup_logger
from src.utils.config import ConfigLoader

class SistemaEditaisSaude:
    def __init__(self, modo: str = "dev"):
        """
        Inicializa o sistema de captação e análise de editais
        """
        self.modo = modo
        self.logger = setup_logger(__name__)
        self.config = ConfigLoader().carregar_config()
        
        # Inicializar componentes
        self.coletor = ColetorEditais()
        self.filtro_ia = FiltroInteligente()
        self.sheets_manager = GoogleSheetsManager()
        
        self.editais_processados = 0
        self.editais_relevantes = 0
        
        self.logger.info(f"Sistema iniciado em modo: {modo}")
        
    def executar_coleta_completa(self):
        """Executa o fluxo completo de coleta e processamento"""
        self.logger.info("=" * 60)
        self.logger.info(f"Iniciando coleta de editais - {datetime.now()}")
        self.logger.info("=" * 60)
        
        try:
            # 1. Coletar editais
            editais_coletados = self._coletar_editais()
            
            # 2. Processar cada edital
            editais_processados = self._processar_editais(editais_coletados)
            
            # 3. Salvar dados
            if editais_processados:
                self._salvar_dados(editais_processados)
            
            # 4. Gerar relatório
            self._gerar_relatorio(editais_processados)
            
            self.logger.info("✅ Coleta concluída com sucesso!")
            
        except Exception as e:
            self.logger.error(f"❌ Erro na execução da coleta: {e}", exc_info=True)
            
    def _coletar_editais(self) -> list:
        """Coleta editais de todas as fontes configuradas"""
        self.logger.info("🔍 Coletando editais das fontes...")
        
        try:
            editais = self.coletor.coletar_todos()
            self.logger.info(f"📊 Total de editais coletados: {len(editais)}")
            return editais
            
        except Exception as e:
            self.logger.error(f"Erro na coleta de editais: {e}")
            return []
    
    def _processar_edital(self, edital: dict) -> dict:
        """Processa um edital individual"""
        try:
            titulo = edital.get('titulo', 'Sem título')
            self.logger.info(f"🔄 Processando: {titulo[:50]}...")
            
            # Usar filtro de IA para relevância
            relevante, score = self.filtro_ia.filtrar_por_relevancia(
                edital.get('resumo', ''),
                titulo
            )
            
            if not relevante:
                edital['status'] = 'IRRELEVANTE'
                edital['relevancia_score'] = score
                return edital
            
            # Classificar categoria
            texto_analise = f"{titulo} {edital.get('resumo', '')}"
            categoria = self.filtro_ia.classificar_categoria(texto_analise)
            edital['categoria'] = categoria
            
            # Adicionar informações de processamento
            edital['status'] = 'RELEVANTE'
            edital['relevancia_score'] = score
            edital['data_processamento'] = datetime.now().isoformat()
            edital['valor_estimado'] = edital.get('valor', 'Não informado')
            
            self.editais_relevantes += 1
            self.logger.info(f"✅ RELEVANTE - Score: {score:.2f}, Categoria: {categoria}")
            
            return edital
            
        except Exception as e:
            self.logger.error(f"Erro no processamento do edital: {e}")
            edital['status'] = 'ERRO_PROCESSAMENTO'
            return edital
    
    def _processar_editais(self, editais: list) -> list:
        """Processa todos os editais coletados"""
        self.logger.info(f"⚙️ Processando {len(editais)} editais...")
        
        editais_processados = []
        
        for i, edital in enumerate(editais, 1):
            self.logger.info(f"📝 Edital {i}/{len(editais)}")
            
            edital_processado = self._processar_edital(edital)
            editais_processados.append(edital_processado)
            
            self.editais_processados += 1
            
            # Pequena pausa para simular processamento
            time.sleep(0.5)
        
        return editais_processados
    
    def _salvar_dados(self, editais: list):
        """Salva os dados processados"""
        self.logger.info("💾 Salvando dados...")
        
        editais_relevantes = [e for e in editais if e.get('status') == 'RELEVANTE']
        
        for edital in editais_relevantes:
            try:
                success = self.sheets_manager.adicionar_edital(edital)
                if not success:
                    self.logger.warning(f"Falha ao salvar edital")
            except Exception as e:
                self.logger.error(f"Erro ao salvar edital: {e}")
        
        # Criar dashboard
        try:
            self.sheets_manager.criar_dashboard()
            self.logger.info("📊 Dashboard atualizado")
        except Exception as e:
            self.logger.error(f"Erro ao criar dashboard: {e}")
    
    def _gerar_relatorio(self, editais: list):
        """Gera relatório da execução"""
        self.logger.info("📈 Gerando relatório...")
        
        editais_relevantes = [e for e in editais if e.get('status') == 'RELEVANTE']
        editais_irrelevantes = [e for e in editais if e.get('status') == 'IRRELEVANTE']
        
        # Estatísticas
        total_valor = 0
        for e in editais_relevantes:
            valor_str = str(e.get('valor_estimado', '0')).replace('R$', '').replace('.', '').replace(',', '.').strip()
            try:
                total_valor += float(valor_str) if valor_str.replace('.', '').isdigit() else 0
            except:
                pass
        
        # Log do relatório
        self.logger.info("=" * 60)
        self.logger.info("📋 RELATÓRIO FINAL")
        self.logger.info("=" * 60)
        self.logger.info(f"Total processados: {len(editais)}")
        self.logger.info(f"Editais relevantes: {len(editais_relevantes)}")
        self.logger.info(f"Editais irrelevantes: {len(editais_irrelevantes)}")
        self.logger.info(f"Valor total estimado: R$ {total_valor:,.2f}")
        
        if editais_relevantes:
            self.logger.info("\n📌 Editais relevantes encontrados:")
            for i, edital in enumerate(editais_relevantes, 1):
                self.logger.info(f"{i}. {edital.get('titulo')}")
                self.logger.info(f"   Órgão: {edital.get('orgao')}")
                self.logger.info(f"   Valor: {edital.get('valor_estimado')}")
                self.logger.info(f"   Categoria: {edital.get('categoria')}")
                self.logger.info(f"   Score: {edital.get('relevancia_score', 0):.2f}")
        
        self.logger.info("=" * 60)
    
    def executar_continuamente(self, intervalo_horas: int = 6):
        """Executa o sistema continuamente"""
        self.logger.info(f"🔄 Iniciando execução contínua (intervalo: {intervalo_horas}h)")
        
        # Executar imediatamente
        self.executar_coleta_completa()
        
        # Agendar execuções
        schedule.every(intervalo_horas).hours.do(self.executar_coleta_completa)
        
        # Manter rodando
        while True:
            try:
                schedule.run_pending()
                time.sleep(60)
            except KeyboardInterrupt:
                self.logger.info("⏹️ Execução interrompida pelo usuário")
                break
            except Exception as e:
                self.logger.error(f"Erro na execução contínua: {e}")
                time.sleep(300)

def main():
    """Função principal do sistema"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Sistema de Captação de Editais de Licitação em Saúde'
    )
    parser.add_argument(
        '--modo',
        choices=['prod', 'dev', 'test'],
        default='dev',
        help='Modo de execução (prod, dev, test)'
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
    
    args = parser.parse_args()
    
    # Criar e executar sistema
    sistema = SistemaEditaisSaude(modo=args.modo)
    
    if args.once:
        sistema.executar_coleta_completa()
    else:
        sistema.executar_continuamente(intervalo_horas=args.intervalo)

if __name__ == "__main__":
    main()
