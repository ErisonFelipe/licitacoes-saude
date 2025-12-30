import yaml
import json
import os
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv

load_dotenv()

class ConfigLoader:
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config_path = Path(config_path)
        
    def carregar_config(self) -> Dict[str, Any]:
        """Carrega configurações do arquivo YAML"""
        try:
            if not self.config_path.exists():
                print(f"Arquivo de configuração não encontrado: {self.config_path}")
                return self._config_padrao()
                
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                
            # Sobrescrever com variáveis de ambiente
            if os.getenv('MODO_EXECUCAO'):
                config['processamento']['modo'] = os.getenv('MODO_EXECUCAO')
            if os.getenv('INTERVALO_COLETA'):
                config['processamento']['intervalo_execucao'] = int(os.getenv('INTERVALO_COLETA')) * 3600
            if os.getenv('LIMIAR_RELEVANCIA'):
                config['processamento']['limiar_relevancia'] = float(os.getenv('LIMIAR_RELEVANCIA'))
                
            return config or {}
            
        except Exception as e:
            print(f"Erro ao carregar configuração: {e}")
            return self._config_padrao()
    
    def carregar_apis_config(self) -> Dict[str, Any]:
        """Carrega configurações de APIs"""
        try:
            apis_path = Path("config/apis.yaml")
            if apis_path.exists():
                with open(apis_path, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f)
        except Exception as e:
            print(f"Erro ao carregar configurações de APIs: {e}")
        
        return self._apis_config_padrao()
    
    def _config_padrao(self) -> Dict[str, Any]:
        """Retorna configuração padrão"""
        return {
            'fontes_editais': [
                {
                    'nome': 'Portal de Compras Gov',
                    'url': 'https://www.portaldecompras.gov.br',
                    'tipo': 'api',
                    'ativo': True
                }
            ],
            'palavras_chave': {
                'saude': ['saúde', 'hospital', 'médic', 'enferm', 'medicamento'],
                'exclusao': ['educação', 'obras', 'construção']
            },
            'google_sheets': {
                'planilha_id': os.getenv('GOOGLE_SHEETS_ID', ''),
                'aba_principal': 'Editais'
            },
            'processamento': {
                'intervalo_execucao': int(os.getenv('INTERVALO_COLETA', '6')) * 3600,
                'limiar_relevancia': float(os.getenv('LIMIAR_RELEVANCIA', '0.7')),
                'modo': os.getenv('MODO_EXECUCAO', 'dev')
            }
        }
    
    def _apis_config_padrao(self) -> Dict[str, Any]:
        """Configuração padrão para APIs"""
        return {
            'apis': {
                'portal_compras': {
                    'url': 'https://api.portaldecompras.gov.br/api/v1/notices/search',
                    'ativo': True,
                    'timeout': 30
                },
                'diario_oficial': {
                    'ativo': True,
                    'timeout': 30
                }
            },
            'busca': {
                'termos_saude': ['saúde', 'hospital', 'médic'],
                'termos_exclusao': ['educação', 'obras']
            }
        }
    
    def carregar_palavras_chave(self) -> Dict[str, Any]:
        """Carrega palavras-chave do arquivo JSON"""
        try:
            palavras_path = Path("config/palavras_chave.json")
            if palavras_path.exists():
                with open(palavras_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Erro ao carregar palavras-chave: {e}")
        
        # Retornar padrão se arquivo não existir
        return {
            "saude": ["saúde", "hospital", "médic", "enferm"],
            "exclusao": ["educação", "obras"]
        }
