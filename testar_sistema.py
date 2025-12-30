#!/usr/bin/env python3
"""
Teste simplificado do sistema de editais
"""

import sys
import os
from pathlib import Path

# Adicionar src ao path
sys.path.append(str(Path(__file__).parent))

from src.utils.logger import setup_logger
from src.utils.config import ConfigLoader

def testar_configuracoes():
    """Testa se as configurações estão carregando corretamente"""
    print("=" * 60)
    print("TESTE DE CONFIGURAÇÕES DO SISTEMA")
    print("=" * 60)
    
    # Testar logger
    logger = setup_logger("teste")
    logger.info("Logger configurado com sucesso!")
    
    # Testar configurações
    config_loader = ConfigLoader()
    config = config_loader.carregar_config()
    
    print(f"\nConfigurações carregadas:")
    print(f"- Modo: {config.get('processamento', {}).get('modo', 'N/A')}")
    print(f"- Fontes ativas: {len([f for f in config.get('fontes_editais', []) if f.get('ativo', False)])}")
    print(f"- Limiar relevância: {config.get('processamento', {}).get('limiar_relevancia', 'N/A')}")
    
    # Testar palavras-chave
    palavras = config_loader.carregar_palavras_chave()
    print(f"\nPalavras-chave carregadas:")
    print(f"- Saúde: {len(palavras.get('saude', []))} palavras")
    print(f"- Exclusão: {len(palavras.get('exclusao', []))} palavras")
    
    print("\n✓ Teste de configurações concluído!")
    return True

if __name__ == "__main__":
    try:
        testar_configuracoes()
    except Exception as e:
        print(f"✗ Erro no teste: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
