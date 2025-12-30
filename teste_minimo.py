# teste_minimo.py
print("Teste mínimo do sistema")
print("=" * 40)

import sys
print(f"Python version: {sys.version}")
print(f"Current directory: {sys.path[0]}")

try:
    import os
    print("✓ os importado")
    
    import yaml
    print("✓ yaml importado")
    
    import pandas
    print("✓ pandas importado")
    
    print("\n✓ Todas as dependências estão OK!")
    
except ImportError as e:
    print(f"\n✗ Erro de importação: {e}")
    print("\nInstale as dependências com: pip install -r requirements.txt")
