# monitorar.py - Monitora saúde do sistema
import os
import time
from datetime import datetime
from pathlib import Path
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def verificar_sistema():
    """Verifica saúde do sistema"""
    problemas = []
    
    # Verificar pastas
    pastas = ['data/output', 'logs', 'cache/api']
    for pasta in pastas:
        if not Path(pasta).exists():
            problemas.append(f"Pasta {pasta} não existe")
    
    # Verificar arquivos recentes
    data_dir = Path("data/output")
    if data_dir.exists():
        arquivos = list(data_dir.glob("*.csv")) + list(data_dir.glob("*.xlsx"))
        if not arquivos:
            problemas.append("Nenhum arquivo de dados encontrado")
        else:
            # Verificar arquivo mais recente
            mais_recente = max(arquivos, key=lambda x: x.stat().st_mtime)
            idade = time.time() - mais_recente.stat().st_mtime
            if idade > 86400:  # Mais de 24 horas
                problemas.append(f"Dados desatualizados ({int(idade/3600)}h)")
    
    # Verificar logs
    log_dir = Path("logs")
    if log_dir.exists():
        logs = list(log_dir.glob("*.log"))
        if logs:
            tamanho_total = sum(log.stat().st_size for log in logs)
            if tamanho_total > 10000000:  # Mais de 10MB
                problemas.append(f"Logs muito grandes ({tamanho_total/1000000:.1f}MB)")
    
    return problemas

def gerar_relatorio_saude():
    """Gera relatório de saúde do sistema"""
    print("=" * 60)
    print("📊 RELATÓRIO DE SAÚDE DO SISTEMA")
    print("=" * 60)
    
    # Verificar problemas
    problemas = verificar_sistema()
    
    if problemas:
        print("\n⚠️  PROBLEMAS ENCONTRADOS:")
        for problema in problemas:
            print(f"   ❌ {problema}")
    else:
        print("\n✅ Sistema saudável!")
    
    # Estatísticas
    print("\n📈 ESTATÍSTICAS:")
    
    # Dados
    data_dir = Path("data/output")
    if data_dir.exists():
        arquivos = list(data_dir.glob("*.csv")) + list(data_dir.glob("*.xlsx"))
        print(f"   Arquivos de dados: {len(arquivos)}")
        
        if arquivos:
            mais_recente = max(arquivos, key=lambda x: x.stat().st_mtime)
            idade = time.time() - mais_recente.stat().st_mtime
            print(f"   Última coleta: {int(idade/3600)} horas atrás")
    
    # Logs
    log_dir = Path("logs")
    if log_dir.exists():
        logs = list(log_dir.glob("*.log"))
        print(f"   Arquivos de log: {len(logs)}")
    
    print("\n🎯 RECOMENDAÇÕES:")
    if not problemas:
        print("   1. Sistema funcionando normalmente")
        print("   2. Continue com execuções automáticas")
    else:
        print("   1. Execute o sistema manualmente: python sistema_api.py --once")
        print("   2. Verifique logs em logs/sistema.log")
    
    print("=" * 60)

if __name__ == "__main__":
    gerar_relatorio_saude()
