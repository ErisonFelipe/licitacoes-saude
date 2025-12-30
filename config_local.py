# config_local.py - Configuração local sem .env

CONFIG = {
    # Google Sheets (deixe vazio se não configurou)
    'GOOGLE_SHEETS_ID': '',
    'CREDENTIALS_FILE': 'credenciais.json',
    
    # Sistema
    'MODO': 'dev',
    'INTERVALO_COLETA': 6,
    'LIMIAR_RELEVANCIA': 0.7,
    'LOG_LEVEL': 'INFO',
    
    # Fontes de dados
    'FONTES_ATIVAS': ['portal_compras', 'dou'],
    
    # Palavras-chave
    'PALAVRAS_SAUDE': [
        'saúde', 'hospital', 'médic', 'enferm', 'medicamento',
        'equipamento', 'hospitalar', 'UTI', 'vacina', 'seringa'
    ]
}

def get_config():
    """Retorna configurações"""
    return CONFIG.copy()

def tem_google_sheets():
    """Verifica se Google Sheets está configurado"""
    return bool(CONFIG['GOOGLE_SHEETS_ID']) and os.path.exists(CONFIG['CREDENTIALS_FILE'])

# Adicionar ao path do sistema
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
