# teste_completo.py
import sys
import os
from pathlib import Path
import traceback

print("=" * 70)
print("TESTE COMPLETO DO SISTEMA DE EDITAIS")
print("=" * 70)

# Adicionar src ao path
sys.path.insert(0, str(Path(__file__).parent))

testes_passed = 0
testes_total = 0

def testar_modulo(nome, modulo_path, classe=None):
    """Testa um módulo específico"""
    global testes_passed, testes_total
    testes_total += 1
    
    try:
        if not Path(modulo_path).exists():
            print(f"❌ {nome}: Arquivo não encontrado")
            return False
        
        # Testar importação
        if classe:
            exec(f"from {modulo_path.replace('/', '.').replace('.py', '')} import {classe}")
            print(f"✅ {nome}: {classe} importado")
        else:
            exec(f"import {modulo_path.replace('/', '.').replace('.py', '')}")
            print(f"✅ {nome}: Módulo importado")
        
        testes_passed += 1
        return True
        
    except Exception as e:
        print(f"❌ {nome}: Erro na importação")
        print(f"   Erro: {e}")
        return False

# Testar módulos básicos
print("\n📦 TESTANDO MÓDULOS BÁSICOS:")
testar_modulo("utils.config", "src.utils.config", "ConfigLoader")
testar_modulo("utils.logger", "src.utils.logger", "setup_logger")

# Testar módulos de captação
print("\n🔍 TESTANDO MÓDULOS DE CAPTAÇÃO:")
testar_modulo("captacao.fontes", "src.captacao.fontes", "ColetorEditais")

# Testar módulos de processamento
print("\n⚙️  TESTANDO MÓDULOS DE PROCESSAMENTO:")
testar_modulo("processamento.filtro_ia", "src.processamento.filtro_ia", "FiltroInteligente")

# Testar módulos de dados
print("\n💾 TESTANDO MÓDULOS DE DADOS:")
testar_modulo("dados.google_sheets_real", "src.dados.google_sheets_real", "GoogleSheetsManagerReal")

# Testar sistema principal
print("\n🚀 TESTANDO SISTEMA PRINCIPAL:")
testes_total += 1
try:
    from src.main_completo import SistemaEditaisSaudeCompleto
    print("✅ Sistema principal: SistemaEditaisSaudeCompleto importado")
    testes_passed += 1
except Exception as e:
    print(f"❌ Sistema principal: Erro na importação")
    print(f"   Erro: {e}")

# Testar configurações
print("\n⚙️  TESTANDO CONFIGURAÇÕES:")
testes_total += 1
try:
    from src.utils.config import ConfigLoader
    config = ConfigLoader().carregar_config()
    print(f"✅ Configurações carregadas")
    print(f"   Fontes ativas: {len(config.get('fontes_editais', []))}")
    print(f"   Limiar: {config.get('processamento', {}).get('limiar_relevancia', 'N/A')}")
    testes_passed += 1
except Exception as e:
    print(f"❌ Erro ao carregar configurações: {e}")

# Resumo
print("\n" + "=" * 70)
print("📊 RESUMO DOS TESTES:")
print(f"   Testes passados: {testes_passed}/{testes_total}")
print(f"   Taxa de sucesso: {(testes_passed/testes_total*100):.1f}%")

if testes_passed == testes_total:
    print("\n✅ TODOS OS TESTES PASSARAM! O sistema está pronto.")
    print("\n📌 Para executar o sistema:")
    print("   python src/main_completo.py --modo dev --once")
else:
    print(f"\n⚠️  {testes_total - testes_passed} teste(s) falharam.")
    print("\n📌 Solução de problemas:")
    print("   1. Instale dependências faltantes: pip install -r requirements.txt")
    print("   2. Verifique se todos os arquivos foram criados")
    print("   3. Execute o sistema local primeiro: python sistema_local.py")

print("=" * 70)
