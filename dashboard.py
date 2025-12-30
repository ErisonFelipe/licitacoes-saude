# dashboard.py - Dashboard web simples
from flask import Flask, render_template, jsonify
import pandas as pd
import os
from datetime import datetime
from pathlib import Path

app = Flask(__name__)

def carregar_dados():
    """Carrega dados dos arquivos CSV"""
    dados = []
    data_dir = Path("data/output")
    
    for arquivo in data_dir.glob("*.csv"):
        try:
            df = pd.read_csv(arquivo)
            dados.extend(df.to_dict('records'))
        except:
            pass
    
    return dados

@app.route('/')
def index():
    """Página principal do dashboard"""
    dados = carregar_dados()
    
    # Estatísticas
    total = len(dados)
    relevantes = len([d for d in dados if d.get('status') == 'RELEVANTE'])
    categorias = {}
    
    for d in dados:
        if d.get('status') == 'RELEVANTE':
            cat = d.get('categoria', 'outros')
            categorias[cat] = categorias.get(cat, 0) + 1
    
    return render_template('dashboard.html',
                         total=total,
                         relevantes=relevantes,
                         categorias=categorias,
                         dados=dados[:10])

@app.route('/api/dados')
def api_dados():
    """API para dados em JSON"""
    dados = carregar_dados()
    return jsonify({
        'total': len(dados),
        'dados': dados[:50]
    })

@app.route('/api/estatisticas')
def api_estatisticas():
    """API para estatísticas"""
    dados = carregar_dados()
    
    relevantes = [d for d in dados if d.get('status') == 'RELEVANTE']
    
    # Por categoria
    categorias = {}
    for d in relevantes:
        cat = d.get('categoria', 'outros')
        categorias[cat] = categorias.get(cat, 0) + 1
    
    # Por fonte
    fontes = {}
    for d in dados:
        fonte = d.get('fonte', 'desconhecida')
        fontes[fonte] = fontes.get(fonte, 0) + 1
    
    return jsonify({
        'total': len(dados),
        'relevantes': len(relevantes),
        'categorias': categorias,
        'fontes': fontes
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
