import pandas as pd
from transformers import pipeline
import spacy
from typing import Dict, List, Any
import re

class ClassificadorAvancado:
    def __init__(self):
        # Carregar modelo de análise de sentimentos em português
        try:
            self.analisador_sentimento = pipeline(
                "sentiment-analysis",
                model="nlptown/bert-base-multilingual-uncased-sentiment"
            )
        except:
            self.analisador_sentimento = None
        
        # Carregar spaCy para NER (Reconhecimento de Entidades Nomeadas)
        try:
            self.nlp = spacy.load("pt_core_news_sm")
        except:
            print("Instale o modelo do spaCy: python -m spacy download pt_core_news_sm")
            self.nlp = None
    
    def extrair_entidades(self, texto: str) -> Dict[str, List[str]]:
        """Extrai entidades nomeadas do texto"""
        if not self.nlp:
            return {}
        
        doc = self.nlp(texto[:5000])  # Limitar para performance
        
        entidades = {
            'ORG': [],  # Organizações
            'LOC': [],  # Localizações
            'MONEY': [],  # Valores monetários
            'DATE': [],  # Datas
            'PRODUCT': []  # Produtos
        }
        
        for ent in doc.ents:
            if ent.label_ in entidades:
                if ent.text not in entidades[ent.label_]:
                    entidades[ent.label_].append(ent.text)
        
        return entidades
    
    def analisar_urgencia(self, edital_info: Dict[str, Any]) -> str:
        """Analisa urgência do edital baseado em prazos"""
        import datetime
        from dateutil import parser
        
        try:
            hoje = datetime.datetime.now()
            
            # Tentar parsear data de encerramento
            if edital_info.get('data_encerramento'):
                try:
                    data_enc = parser.parse(edital_info['data_encerramento'], dayfirst=True)
                    dias_restantes = (data_enc - hoje).days
                    
                    if dias_restantes < 3:
                        return "URGENTE"
                    elif dias_restantes < 7:
                        return "ALTA"
                    elif dias_restantes < 15:
                        return "MÉDIA"
                    else:
                        return "BAIXA"
                except:
                    pass
            
            # Análise por palavras-chave de urgência
            texto = f"{edital_info.get('titulo', '')} {edital_info.get('objeto', '')}"
            texto = texto.lower()
            
            palavras_urgentes = [
                'urgente', 'emergência', 'imediat', 'prioritário',
                'crítico', 'necessidade imediata'
            ]
            
            if any(palavra in texto for palavra in palavras_urgentes):
                return "ALTA"
            
            return "BAIXA"
            
        except Exception as e:
            print(f"Erro na análise de urgência: {e}")
            return "DESCONHECIDA"
    
    def calcular_valor_potencial(self, edital_info: Dict[str, Any]) -> float:
        """Calcula valor potencial/prioridade do edital"""
        valor = 0.0
        
        # Baseado no valor monetário
        if edital_info.get('valor_estimado'):
            try:
                # Converter para float
                valor_str = str(edital_info['valor_estimado'])
                valor_num = float(valor_str.replace('R$', '').replace('.', '').replace(',', '.').strip())
                
                # Normalizar (log scale para lidar com grandes variações)
                import math
                if valor_num > 0:
                    valor += math.log10(valor_num) * 10
            except:
                pass
        
        # Bônus por urgência
        urgencia = edital_info.get('urgencia', 'BAIXA')
        bonus_urgencia = {
            'URGENTE': 50,
            'ALTA': 30,
            'MÉDIA': 15,
            'BAIXA': 5
        }
        valor += bonus_urgencia.get(urgencia, 0)
        
        # Bônus por categoria específica
        categoria = edital_info.get('categoria', 'outros')
        bonus_categoria = {
            'medicamentos': 20,
            'equipamentos': 25,
            'materiais_consumiveis': 15,
            'servicos': 10
        }
        valor += bonus_categoria.get(categoria, 0)
        
        return valor