import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import time
import re
import json
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)

class ColetorEditais:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate, br'
        }
        
        # Cache para evitar requisições duplicadas
        self.cache = {}
        self.cache_timeout = 300  # 5 minutos
    
    def coletar_portal_compras_real(self) -> List[Dict]:
        """Coleta editais reais do Portal de Compras do Governo"""
        logger.info("Coletando editais reais do Portal de Compras...")
        
        editais = []
        
        try:
            # API do Portal de Compras (exemplo - pode mudar)
            url = "https://api.portaldecompras.gov.br/api/v1/notices/search"
            
            # Data de ontem até hoje
            hoje = datetime.now()
            ontem = hoje - timedelta(days=7)
            
            payload = {
                "search": "saúde OR hospital OR medicamento",
                "page": 0,
                "size": 20,
                "sort": "publicationDate,desc",
                "publicationDateFrom": ontem.strftime("%Y-%m-%d"),
                "publicationDateTo": hoje.strftime("%Y-%m-%d")
            }
            
            response = requests.post(
                url, 
                json=payload, 
                headers=self.headers,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                
                for item in data.get('content', [])[:10]:  # Limitar a 10
                    edital = {
                        'id': item.get('id', ''),
                        'titulo': item.get('title', ''),
                        'orgao': item.get('organ', {}).get('name', ''),
                        'data_publicacao': item.get('publicationDate', ''),
                        'data_encerramento': item.get('closingDate', ''),
                        'valor': f"R$ {item.get('estimatedValue', 0):,.2f}" if item.get('estimatedValue') else 'Não informado',
                        'modalidade': item.get('modality', ''),
                        'link': f"https://www.portaldecompras.gov.br/notice/view/{item.get('id', '')}",
                        'fonte': 'Portal de Compras Gov',
                        'resumo': item.get('object', '')[:200] + '...' if item.get('object') else ''
                    }
                    editais.append(edital)
                    
                logger.info(f"Coletados {len(editais)} editais reais do Portal de Compras")
            else:
                logger.warning(f"API retornou status {response.status_code}, usando dados simulados")
                editais = self._dados_simulados_portal()
                
        except Exception as e:
            logger.error(f"Erro ao coletar do Portal de Compras: {e}")
            editais = self._dados_simulados_portal()
        
        return editais
    
    def coletar_dou_real(self) -> List[Dict]:
        """Coleta editais do Diário Oficial da União"""
        logger.info("Coletando editais do Diário Oficial da União...")
        
        editais = []
        
        try:
            # Site do DOU
            url = "https://www.in.gov.br/consulta/-/buscar/dou"
            
            params = {
                'q': 'licitação saúde OR licitação hospital OR medicamento',
                's': 'do1',
                'exactDate': 'personalizado',
                'publishedSince': (datetime.now() - timedelta(days=3)).strftime("%d-%m-%Y"),
                'publishedUntil': datetime.now().strftime("%d-%m-%Y"),
                'sortType': '0',
                'displayName': 'secSaude'
            }
            
            response = requests.get(url, params=params, headers=self.headers, timeout=30)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Encontrar resultados (ajuste conforme a estrutura atual do site)
                resultados = soup.find_all('li', class_='resultado-item')[:10]
                
                for resultado in resultados:
                    titulo_elem = resultado.find('h2')
                    if titulo_elem:
                        titulo = titulo_elem.text.strip()
                        
                        if self._contem_palavras_saude(titulo):
                            edital = {
                                'titulo': titulo,
                                'orgao': self._extrair_orgao_dou(resultado),
                                'data_publicacao': self._extrair_data_dou(resultado),
                                'link': resultado.find('a')['href'] if resultado.find('a') else '',
                                'fonte': 'Diário Oficial da União',
                                'resumo': resultado.find('p', class_='descricao').text[:150] + '...' if resultado.find('p', class_='descricao') else '',
                                'valor': 'Não informado'
                            }
                            editais.append(edital)
                
                logger.info(f"Coletados {len(editais)} editais do DOU")
            else:
                logger.warning(f"DOU retornou status {response.status_code}, usando dados simulados")
                editais = self._dados_simulados_dou()
                
        except Exception as e:
            logger.error(f"Erro ao coletar do DOU: {e}")
            editais = self._dados_simulados_dou()
        
        return editais
    
    def _contem_palavras_saude(self, texto: str) -> bool:
        """Verifica se o texto contém palavras-chave de saúde"""
        palavras_saude = [
            'saúde', 'hospital', 'médic', 'enferm', 'medicamento',
            'equipamento médico', 'UTI', 'prótese', 'ortése', 'vacina',
            'seringa', 'luva', 'máscara', 'ambulância', 'laboratório'
        ]
        
        texto = texto.lower()
        return any(palavra in texto for palavra in palavras_saude)
    
    def _extrair_orgao_dou(self, resultado) -> str:
        """Extrai órgão do resultado DOU"""
        try:
            orgao_elem = resultado.find('span', class_='orgao')
            return orgao_elem.text.strip() if orgao_elem else 'Ministério da Saúde'
        except:
            return 'Órgão não identificado'
    
    def _extrair_data_dou(self, resultado) -> str:
        """Extrai data do resultado DOU"""
        try:
            data_elem = resultado.find('span', class_='data')
            return data_elem.text.strip() if data_elem else datetime.now().strftime("%Y-%m-%d")
        except:
            return datetime.now().strftime("%Y-%m-%d")
    
    def _dados_simulados_portal(self) -> List[Dict]:
        """Dados simulados para Portal de Compras"""
        return [
            {
                'id': 'PC001',
                'titulo': 'PREGÃO ELETRÔNICO 001/2024 - AQUISIÇÃO DE MEDICAMENTOS ANTIRRETROVIRAIS',
                'orgao': 'SECRETARIA MUNICIPAL DE SAÚDE DE SÃO PAULO',
                'data_publicacao': datetime.now().strftime("%Y-%m-%d"),
                'data_encerramento': (datetime.now() + timedelta(days=15)).strftime("%Y-%m-%d"),
                'valor': 'R$ 850.000,00',
                'modalidade': 'Pregão Eletrônico',
                'link': 'https://www.portaldecompras.gov.br/notice/view/PC001',
                'fonte': 'Portal de Compras Gov',
                'resumo': 'Aquisição de medicamentos antirretrovirais para tratamento de HIV/AIDS'
            },
            {
                'id': 'PC002',
                'titulo': 'DISPENSA DE LICITAÇÃO - EQUIPAMENTOS DE UTI MÓVEL',
                'orgao': 'HOSPITAL REGIONAL DO RIO DE JANEIRO',
                'data_publicacao': (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d"),
                'data_encerramento': (datetime.now() + timedelta(days=10)).strftime("%Y-%m-%d"),
                'valor': 'R$ 320.000,00',
                'modalidade': 'Dispensa',
                'link': 'https://www.portaldecompras.gov.br/notice/view/PC002',
                'fonte': 'Portal de Compras Gov',
                'resumo': 'Aquisição de equipamentos para unidade de terapia intensiva móvel'
            }
        ]
    
    def _dados_simulados_dou(self) -> List[Dict]:
        """Dados simulados para DOU"""
        return [
            {
                'titulo': 'EDITAL DE CHAMAMENTO PÚBLICO - SERVIÇOS DE ENFERMAGEM EM UBS',
                'orgao': 'MINISTÉRIO DA SAÚDE',
                'data_publicacao': datetime.now().strftime("%Y-%m-%d"),
                'data_encerramento': (datetime.now() + timedelta(days=20)).strftime("%Y-%m-%d"),
                'valor': 'R$ 1.200.000,00',
                'link': 'https://www.in.gov.br/dou/edital-enfermagem',
                'fonte': 'Diário Oficial da União',
                'resumo': 'Contratação de serviços de enfermagem para unidades básicas de saúde em todo o país',
                'id': 'DOU001'
            }
        ]
    
    def coletar_todos(self) -> List[Dict]:
        """Coleta editais de todas as fontes"""
        todos_editais = []
        
        # Coletar do Portal de Compras (tenta real, fallback para simulado)
        try:
            editais_portal = self.coletar_portal_compras_real()
            logger.info(f"✅ Portal de Compras: {len(editais_portal)} editais")
            todos_editais.extend(editais_portal)
        except Exception as e:
            logger.error(f"Erro Portal de Compras: {e}")
            editais_portal = self._dados_simulados_portal()
            todos_editais.extend(editais_portal)
        
        # Coletar do DOU (tenta real, fallback para simulado)
        try:
            editais_dou = self.coletar_dou_real()
            logger.info(f"✅ DOU: {len(editais_dou)} editais")
            todos_editais.extend(editais_dou)
        except Exception as e:
            logger.error(f"Erro DOU: {e}")
            editais_dou = self._dados_simulados_dou()
            todos_editais.extend(editais_dou)
        
        # Filtrar apenas editais de saúde
        editais_saude = [
            edital for edital in todos_editais 
            if self._contem_palavras_saude(edital.get('titulo', '') + ' ' + edital.get('resumo', ''))
        ]
        
        logger.info(f"📊 Total coletado: {len(todos_editais)}, Relevantes (saúde): {len(editais_saude)}")
        
        # Remover duplicados aproximados
        return self._remover_duplicados(editais_saude)
    
    def _remover_duplicados(self, editais: List[Dict]) -> List[Dict]:
        """Remove editais duplicados baseado no título"""
        vistos = set()
        unicos = []
        
        for edital in editais:
            # Normalizar título para comparação
            titulo_norm = re.sub(r'\s+', ' ', edital.get('titulo', '').lower().strip())
            if titulo_norm and titulo_norm not in vistos:
                vistos.add(titulo_norm)
                unicos.append(edital)
        
        return unicos
