#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sistema Simplificado de Editais - Modo Local
"""

import sys
import os
import time
from datetime import datetime
import logging

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/sistema.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Importar módulos locais
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from src.captacao.fontes import ColetorEditais
    from src.processamento.filtro_ia import FiltroInteligente
    HAS_MODULES = True
except ImportError as e:
    logger.warning(f"Módulos não encontrados: {e}")
    HAS_MODULES = False

class SistemaLocal:
    def __init__(self):
        self.logger = logger
        self.dados_coletados = []
        
        if HAS_MODULES:
            self.coletor = ColetorEditais()
            self.filtro = FiltroInteligente()
        else:
            self.coletor = None
            self.filtro = None
    
    def executar(self):
        """Executa o sistema em modo local"""
        print("=" * 60)
        print("SISTEMA LOCAL DE EDITAIS - SAÚDE")
        print("=" * 60)
        
        # Dados de exemplo se os módulos não existirem
        if not HAS_MODULES:
            print("\n⚠️  Usando dados de exemplo...")
            self._usar_dados_exemplo()
        else:
            print("\n🔍 Coletando editais...")
            self.dados_coletados = self.coletor.coletar_todos()
        
        print(f"\n📊 Total de editais: {len(self.dados_coletados)}")
        
        # Salvar em CSV
        self._salvar_csv()
        
        print("\n✅ Execução concluída!")
        print(f"📁 Dados salvos em: data/output/editais_local.csv")
    
    def _usar_dados_exemplo(self):
        """Usa dados de exemplo se os módulos não estiverem disponíveis"""
        exemplos = [
            {
                'id': 'EX001',
                'titulo': 'PREGÃO PARA MEDICAMENTOS HOSPITALARES',
                'orgao': 'SECRETARIA MUNICIPAL DE SAÚDE',
                'data_publicacao': '2024-01-15',
                'data_encerramento': '2024-01-30',
                'valor': 'R$ 150.000,00',
                'categoria': 'medicamentos',
                'fonte': 'Exemplo'
            },
            {
                'id': 'EX002',
                'titulo': 'AQUISIÇÃO DE EQUIPAMENTOS DE UTI',
                'orgao': 'HOSPITAL REGIONAL',
                'data_publicacao': '2024-01-14',
                'data_encerramento': '2024-01-25',
                'valor': 'R$ 85.000,00',
                'categoria': 'equipamentos',
                'fonte': 'Exemplo'
            },
            {
                'id': 'EX003',
                'titulo': 'CONSTRUÇÃO DE ESCOLA MUNICIPAL',
                'orgao': 'SECRETARIA DE EDUCAÇÃO',
                'data_publicacao': '2024-01-13',
                'data_encerramento': '2024-02-10',
                'valor': 'R$ 1.500.000,00',
                'categoria': 'obras',
                'fonte': 'Exemplo'
            }
        ]
        self.dados_coletados = exemplos
    
    def _salvar_csv(self):
        """Salva dados em CSV"""
        import csv
        
        # Criar pasta se não existir
        os.makedirs('data/output', exist_ok=True)
        
        arquivo = 'data/output/editais_local.csv'
        
        if self.dados_coletados:
            # Obter todos os campos possíveis
            campos = set()
            for edital in self.dados_coletados:
                campos.update(edital.keys())
            
            cabecalhos = sorted(list(campos))
            
            with open(arquivo, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=cabecalhos)
                writer.writeheader()
                writer.writerows(self.dados_coletados)
            
            print(f"💾 Dados salvos em: {arquivo}")
            
            # Mostrar resumo
            print("\n📋 RESUMO:")
            for edital in self.dados_coletados:
                titulo = edital.get('titulo', '')
                if 'saúde' in titulo.lower() or 'médic' in titulo.lower() or 'hospital' in titulo.lower():
                    print(f"✅ {titulo}")
                    print(f"   Valor: {edital.get('valor', 'N/A')}")
                    print(f"   Categoria: {edital.get('categoria', 'N/A')}")
                else:
                    print(f"⏭️  {titulo} (fora do escopo)")

def main():
    """Função principal"""
    sistema = SistemaLocal()
    sistema.executar()

if __name__ == "__main__":
    main()
