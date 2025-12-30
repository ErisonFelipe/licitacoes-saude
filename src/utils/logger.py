import logging
import sys
from pathlib import Path
from datetime import datetime
import os

def setup_logger(name: str, log_level: str = None) -> logging.Logger:
    """Configura logger com formatação adequada"""
    
    if log_level is None:
        log_level = os.getenv('LOG_LEVEL', 'INFO')
    
    # Criar logger
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Evitar logs duplicados
    if logger.handlers:
        return logger
    
    # Formatação
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Handler para console
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Handler para arquivo
    log_dir = Path(os.getenv('LOG_DIR', 'logs'))
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / f"editais_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger
