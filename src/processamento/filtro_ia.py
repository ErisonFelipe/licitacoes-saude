import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
import joblib
import os
from typing import List, Dict, Tuple

class FiltroInteligente:
    def __init__(self):
        self.palavras_chave_saude = [
            'saúde', 'hospital', 'médic', 'enferm', 'medicamento',
            'equipamento', 'hospitalar', 'UTI', 'prótese', 'vacina'
        ]
        
        self.palavras_exclusao = [
            'educação', 'obras', 'construção', 'transporte', 'agricultura'
        ]
        
    def filtrar_por_relevancia(self, texto: str, titulo: str) -> Tuple[bool, float]:
        """Filtra edital por relevância para saúde (versão simplificada)"""
        texto_completo = f"{titulo} {texto}".lower()
        
        # Verificação por palavras-chave
        pontos_saude = 0
        for palavra in self.palavras_chave_saude:
            if palavra in texto_completo:
                pontos_saude += 1
        
        # Verificação por exclusão
        pontos_exclusao = 0
        for palavra in self.palavras_exclusao:
            if palavra in texto_completo:
                pontos_exclusao += 1
        
        # Score simples
        score = (pontos_saude * 0.2) - (pontos_exclusao * 0.3)
        score = max(0, min(1, score))
        
        relevante = score > 0.5
        return relevante, score
    
    def classificar_categoria(self, texto: str) -> str:
        """Classifica o edital em categorias específicas"""
        categorias = {
            'medicamentos': ['medicamento', 'fármaco', 'droga', 'remédio'],
            'equipamentos': ['equipamento', 'aparelho', 'instrumento'],
            'materiais': ['material', 'consumível', 'gaze', 'luva'],
            'servicos': ['serviço', 'manutenção', 'enfermagem'],
            'outros': []
        }
        
        texto = texto.lower()
        for categoria, palavras in categorias.items():
            for palavra in palavras:
                if palavra in texto:
                    return categoria
        
        return 'outros'
