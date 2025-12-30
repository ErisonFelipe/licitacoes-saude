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
from src.dados.google_sheets_real import GoogleSheetsManagerReal
from src.utils.logger import setup_logger
from src.utils.config import ConfigLoader

class SistemaEditaisSaudeCompleto:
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
        self.sheets_manager = GoogleSheetsManagerReal()
        
        # Conectar ao Google Sheets
        self.conectado_gs = self.sheets_manager.conectar()
        
        self.editais_processados = 0
        self.editais_relevantes = 0
        
        self.logger.info(f"Sistema iniciado em modo: {modo}")
        if self.conectado_gs:
            self.logger.info("✅ Conectado ao Google Sheets")
        else:
            self.logger.warning("⚠️  Google Sheets não disponível - usando modo local")
        
    def executar_coleta_completa(self):
        """Executa o fluxo completo de coleta e processamento"""
        self.logger.info("=" * 60)
        self.logger.info(f"🚀 Iniciando coleta - {datetime.now()}")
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
            self.logger.error(f"❌ Erro na execução: {e}", exc_info=True)
            
    def _coletar_editais(self) -> list:
        """Coleta editais de todas as fontes"""
        self.logger.info("🔍 Coletando editais...")
        
        try:
            editais = self.coletor.coletar_todos()
            self.logger.info(f"📊 Coletados: {len(editais)} editais")
            return editais
            
        except Exception as e:
            self.logger.error(f"Erro na coleta: {e}")
            return []
    
    def _processar_edital(self, edital: dict) -> dict:
        """Processa um edital individual"""
        try:
            titulo = edital.get('titulo', 'Sem título')
            self.logger.info(f"🔄 Processando: {titulo[:50]}...")
            
            # Verificar se já existe no Google Sheets
            if self.conectado_gs and self.sheets_manager.verificar_duplicado(edital.get('id', '')):
                self.logger.info(f"⏭️  Duplicado - pulando: {titulo[:30]}...")
                edital['status'] = 'DUPLICADO'
                return edital
            
            # Usar filtro de IA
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
            
            # Determinar urgência (simplificado)
            if 'urgente' in titulo.lower() or 'emergência' in titulo.lower():
                edital['urgencia'] = 'ALTA'
            else:
                edital['urgencia'] = 'NORMAL'
            
            # Calcular valor potencial
            valor_str = str(edital.get('valor', '0')).replace('R$', '').replace('.', '').replace(',', '.').strip()
            try:
                valor = float(valor_str) if valor_str.replace('.', '').isdigit() else 0
                edital['valor_potencial'] = valor * score
            except:
                edital['valor_potencial'] = 0
            
            # Adicionar informações
            edital['status'] = 'RELEVANTE'
            edital['relevancia_score'] = round(score, 3)
            edital['data_processamento'] = datetime.now().isoformat()
            edital['valor_estimado'] = edital.get('valor', 'Não informado')
            
            self.editais_relevantes += 1
            self.logger.info(f"✅ RELEVANTE - Score: {score:.2f}, Cat: {categoria}")
            
            return edital
            
        except Exception as e:
            self.logger.error(f"❌ Erro no processamento: {e}")
            edital['status'] = 'ERRO'
            return edital
    
    def _processar_editais(self, editais: list) -> list:
        """Processa todos os editais"""
        self.logger.info(f"⚙️ Processando {len(editais)} editais...")
        
        editais_processados = []
        
        for i, edital in enumerate(editais, 1):
            self.logger.info(f"📝 [{i}/{len(editais)}] {edital.get('titulo', '')[:40]}...")
            
            edital_processado = self._processar_edital(edital)
            editais_processados.append(edital_processado)
            
            self.editais_processados += 1
            time.sleep(0.3)
        
        return editais_processados
    
    def _salvar_dados(self, editais: list):
        """Salva os dados processados"""
        self.logger.info("💾 Salvando dados...")
        
        editais_relevantes = [e for e in editais if e.get('status') == 'RELEVANTE']
        salvos = 0
        
        for edital in editais_relevantes:
            try:
                if self.conectado_gs:
                    if self.sheets_manager.adicionar_edital(edital):
                        salvos += 1
            except Exception as e:
                self.logger.error(f"Erro ao salvar: {e}")
        
        if self.conectado_gs and salvos > 0:
            self.logger.info(f"✅ {salvos} editais salvos no Google Sheets")
            
            # Criar dashboard
            try:
                self.sheets_manager.criar_dashboard()
                self.logger.info("📊 Dashboard atualizado")
                
                # Exportar backup
                self.sheets_manager.exportar_para_excel()
                
            except Exception as e:
                self.logger.error(f"Erro no dashboard: {e}")
    
    def _gerar_relatorio(self, editais: list):
        """Gera relatório final"""
        self.logger.info("📈 Gerando relatório...")
        
        editais_relevantes = [e for e in editais if e.get('status') == 'RELEVANTE']
        
        # Estatísticas
        total_valor = 0
        for e in editais_relevantes:
            if 'valor_potencial' in e:
                total_valor += e['valor_potencial']
        
        categorias = {}
        for e in editais_relevantes:
            cat = e.get('categoria', 'outros')
            categorias[cat] = categorias.get(cat, 0) + 1
        
        # Relatório
        self.logger.info("=" * 60)
        self.logger.info("📋 RELATÓRIO FINAL")
        self.logger.info("=" * 60)
        self.logger.info(f"📊 Total processados: {len(editais)}")
        self.logger.info(f"✅ Relevantes: {len(editais_relevantes)}")
        self.logger.info(f"💰 Valor potencial: R$ {total_valor:,.2f}")
        
        if categorias:
            self.logger.info("\n🏷️  Categorias:")
            for cat, qtd in categorias.items():
                self.logger.info(f"   {cat}: {qtd}")
        
        if self.conectado_gs:
            self.logger.info(f"\n🌐 Dados salvos no Google Sheets")
            self.logger.info("📊 Dashboard atualizado automaticamente")
        
        self.logger.info("=" * 60)
    
    def executar_continuamente(self, intervalo_horas: int = 6):
        """Executa o sistema continuamente"""
        self.logger.info(f"🔄 Execução contínua (intervalo: {intervalo_horas}h)")
        
        # Executar agora
        self.executar_coleta_completa()
        
        # Agendar
        schedule.every(intervalo_horas).hours.do(self.executar_coleta_completa)
        
        # Loop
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
    
    parser = argparse.ArgumentParser(
        description='Sistema de Editais com Google Sheets'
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
        help='Intervalo em horas'
    )
    parser.add_argument(
        '--once',
        action='store_true',
        help='Executar apenas uma vez'
    )
    
    args = parser.parse_args()
    
    sistema = SistemaEditaisSaudeCompleto(modo=args.modo)
    
    if args.once:
        sistema.executar_coleta_completa()
    else:
        sistema.executar_continuamente(intervalo_horas=args.intervalo)

if __name__ == "__main__":
    main()
