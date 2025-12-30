#!/usr/bin/env python3
"""
Script de inicialização amigável do Sistema de Editais de Saúde
"""

import os
import sys
import time
from pathlib import Path

def mostrar_banner():
    """Mostra banner do sistema"""
    print("""
    ╔══════════════════════════════════════════════════╗
    ║   SISTEMA DE CAPTAÇÃO DE EDITAIS - SAÚDE        ║
    ║        (Versão Simplificada)                    ║
    ╚══════════════════════════════════════════════════╝
    """)

def verificar_ambiente():
    """Verifica ambiente"""
    print("🔍 Verificando ambiente...")
    
    problemas = []
    
    # Verificar pastas
    pastas = ['config', 'data/output', 'src']
    for pasta in pastas:
        if not Path(pasta).exists():
            problemas.append(f"Pasta '{pasta}' não encontrada")
    
    # Verificar arquivos
    arquivos = ['config/config.yaml', 'src/main.py']
    for arquivo in arquivos:
        if not Path(arquivo).exists():
            problemas.append(f"Arquivo '{arquivo}' não encontrado")
    
    if problemas:
        print("\n❌ PROBLEMAS ENCONTRADOS:")
        for p in problemas:
            print(f"  - {p}")
        return False
    else:
        print("✅ Ambiente verificado com sucesso!")
        return True

def menu_principal():
    """Exibe menu principal"""
    print("\n" + "═" * 50)
    print("MENU PRINCIPAL")
    print("═" * 50)
    print("1. 🚀 Executar coleta única (teste)")
    print("2. 🔄 Executar em modo contínuo")
    print("3. 📊 Ver dados coletados")
    print("4. ⚙️  Testar configurações")
    print("5. ❌ Sair")
    print("═" * 50)
    
    while True:
        try:
            opcao = input("\n📝 Digite sua opção (1-5): ").strip()
            if opcao in ['1', '2', '3', '4', '5']:
                return opcao
            print("❌ Opção inválida. Digite um número de 1 a 5.")
        except KeyboardInterrupt:
            return '5'

def executar_coleta():
    """Executa coleta única"""
    print("\n🚀 Iniciando coleta única...")
    os.system(f"{sys.executable} src/main.py --modo dev --once")
    
def executar_continuo():
    """Executa modo contínuo"""
    intervalo = input("\n⏰ Intervalo em horas (padrão: 6): ").strip()
    intervalo = intervalo if intervalo else "6"
    
    print(f"\n🔄 Iniciando modo contínuo (intervalo: {intervalo}h)...")
    print("📌 Pressione Ctrl+C para parar")
    time.sleep(2)
    
    os.system(f"{sys.executable} src/main.py --modo prod --intervalo {intervalo}")

def ver_dados():
    """Mostra dados coletados"""
    print("\n📊 Dados coletados:")
    print("═" * 50)
    
    data_dir = Path("data/output")
    if data_dir.exists():
        arquivos = list(data_dir.glob("*.csv")) + list(data_dir.glob("*.xlsx"))
        
        if arquivos:
            for arquivo in sorted(arquivos, key=lambda x: x.stat().st_mtime, reverse=True)[:5]:
                print(f"📁 {arquivo.name}")
                print(f"   📅 Modificado: {time.ctime(arquivo.stat().st_mtime)}")
                print(f"   📏 Tamanho: {arquivo.stat().st_size:,} bytes")
                
                if arquivo.suffix == '.csv':
                    try:
                        import pandas as pd
                        df = pd.read_csv(arquivo)
                        print(f"   📈 Registros: {len(df)}")
                        if 'categoria' in df.columns:
                            print(f"   🏷️  Categorias: {df['categoria'].value_counts().to_dict()}")
                    except:
                        pass
                print()
        else:
            print("📭 Nenhum arquivo de dados encontrado.")
    else:
        print("📭 Pasta data/output não existe.")
    
    input("\n📋 Pressione Enter para continuar...")

def main():
    """Função principal"""
    mostrar_banner()
    
    if not verificar_ambiente():
        input("\n⚠️  Corrija os problemas e pressione Enter para sair...")
        return
    
    while True:
        opcao = menu_principal()
        
        if opcao == '1':
            executar_coleta()
            
        elif opcao == '2':
            executar_continuo()
            
        elif opcao == '3':
            ver_dados()
            
        elif opcao == '4':
            print("\n⚙️  Testando configurações...")
            os.system(f"{sys.executable} testar_sistema.py")
            
        elif opcao == '5':
            print("\n👋 Saindo do sistema...")
            break
        
        if opcao != '5':
            input("\n⏸️  Pressione Enter para voltar ao menu...")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Erro inesperado: {e}")
        input("Pressione Enter para sair...")
