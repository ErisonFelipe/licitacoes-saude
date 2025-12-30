# src/captacao/api_client.py
import requests
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import logging
from urllib.parse import urlencode
import hashlib
import pickle
import os

logger = logging.getLogger(__name__)

class APIClient:
    """Cliente para APIs de editais com cache e retry"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.session = requests.Session()
        self.cache_dir = Path("cache/api")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurar session
        self.session.headers.update({
            'User-Agent': config.get('request', {}).get('user_agent', 
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        })
        
    def buscar_portal_compras(self, termos: List[str], dias: int = 7) -> List[Dict]:
        """Busca editais no Portal de Compras"""
        cache_key = f"portal_compras_{'_'.join(termos)}_{dias}"
        cached = self._get_cache(cache_key)
        if cached:
            logger.info("Usando dados em cache do Portal de Compras")
            return cached
        
        try:
            api_config = self.config['apis']['portal_compras']
            if not api_config.get('ativo', True):
                return []
            
            url = api_config['url']
            
            # Preparar datas
            hoje = datetime.now()
            data_inicio = hoje - timedelta(days=dias)
            
            payload = {
                "search": " OR ".join(termos),
                "page": 0,
                "size": api_config.get('max_results', 20),
                "sort": "publicationDate,desc",
                "publicationDateFrom": data_inicio.strftime("%Y-%m-%d"),
                "publicationDateTo": hoje.strftime("%Y-%m-%d"),
                "modality": ""  # Pode filtrar por modalidade
            }
            
            response = self._request_with_retry(
                'POST', url, 
                json=payload,
                timeout=api_config.get('timeout', 30)
            )
            
            if response.status_code == 200:
                data = response.json()
                editais = self._processar_resposta_portal(data)
                self._save_cache(cache_key, editais)
                return editais
            else:
                logger.warning(f"Portal de Compras retornou {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"Erro ao buscar no Portal de Compras: {e}")
            return []
    
    def buscar_dou(self, termos: List[str], dias: int = 3) -> List[Dict]:
        """Busca editais no Diário Oficial da União"""
        cache_key = f"dou_{'_'.join(termos)}_{dias}"
        cached = self._get_cache(cache_key)
        if cached:
            logger.info("Usando dados em cache do DOU")
            return cached
        
        try:
            api_config = self.config['apis']['diario_oficial']
            if not api_config.get('ativo', True):
                return []
            
            base_url = "https://www.in.gov.br/consulta/-/buscar/dou"
            
            # Preparar parâmetros
            params = {
                'q': ' OR '.join(termos),
                's': 'do1',  # Seção 1
                'exactDate': 'personalizado',
                'publishedSince': (datetime.now() - timedelta(days=dias)).strftime("%d-%m-%Y"),
                'publishedUntil': datetime.now().strftime("%d-%m-%Y"),
                'sortType': '0'
            }
            
            url = f"{base_url}?{urlencode(params)}"
            
            response = self._request_with_retry(
                'GET', url,
                timeout=api_config.get('timeout', 30)
            )
            
            if response.status_code == 200:
                editais = self._parse_html_dou(response.text)
                self._save_cache(cache_key, editais)
                return editais
            else:
                logger.warning(f"DOU retornou {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"Erro ao buscar no DOU: {e}")
            return []
    
    def _request_with_retry(self, method: str, url: str, **kwargs) -> requests.Response:
        """Faz requisição com retry automático"""
        max_retries = self.config.get('request', {}).get('retry_attempts', 3)
        retry_delay = self.config.get('request', {}).get('retry_delay', 2)
        
        for attempt in range(max_retries):
            try:
                response = self.session.request(method, url, **kwargs)
                
                if response.status_code == 200:
                    return response
                elif response.status_code in [429, 503]:  # Too many requests, Service unavailable
                    wait = retry_delay * (2 ** attempt)  # Exponential backoff
                    logger.warning(f"Rate limited, aguardando {wait}s...")
                    time.sleep(wait)
                else:
                    logger.warning(f"Status {response.status_code} em {url}")
                    return response
                    
            except requests.exceptions.RequestException as e:
                logger.warning(f"Tentativa {attempt + 1} falhou: {e}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                else:
                    raise
        
        # Se todas as tentativas falharem
        return requests.Response()
    
    def _processar_resposta_portal(self, data: Dict) -> List[Dict]:
        """Processa resposta da API do Portal de Compras"""
        editais = []
        
        for item in data.get('content', []):
            edital = {
                'id': item.get('id', ''),
                'titulo': item.get('title', ''),
                'orgao': item.get('organ', {}).get('name', ''),
                'data_publicacao': item.get('publicationDate', ''),
                'data_encerramento': item.get('closingDate', ''),
                'valor': self._formatar_valor(item.get('estimatedValue')),
                'modalidade': item.get('modality', ''),
                'link': f"https://www.portaldecompras.gov.br/notice/view/{item.get('id', '')}",
                'fonte': 'Portal de Compras Gov',
                'resumo': item.get('object', '')[:200],
                'objeto': item.get('object', '')
            }
            editais.append(edital)
        
        return editais
    
    def _parse_html_dou(self, html: str) -> List[Dict]:
        """Parseia HTML do DOU"""
        from bs4 import BeautifulSoup
        
        editais = []
        soup = BeautifulSoup(html, 'html.parser')
        
        # Encontrar resultados (ajuste conforme estrutura atual)
        resultados = soup.find_all('li', class_='resultado-item')[:10]
        
        for resultado in resultados:
            try:
                titulo_elem = resultado.find('h2')
                if not titulo_elem:
                    continue
                
                titulo = titulo_elem.text.strip()
                
                edital = {
                    'titulo': titulo,
                    'orgao': self._extrair_texto(resultado, 'span', 'orgao'),
                    'data_publicacao': self._extrair_texto(resultado, 'span', 'data'),
                    'link': resultado.find('a')['href'] if resultado.find('a') else '',
                    'fonte': 'Diário Oficial da União',
                    'resumo': self._extrair_texto(resultado, 'p', 'descricao')[:150],
                    'valor': 'Não informado',
                    'id': hashlib.md5(titulo.encode()).hexdigest()[:8]
                }
                
                editais.append(edital)
                
            except Exception as e:
                logger.warning(f"Erro ao parsear item DOU: {e}")
                continue
        
        return editais
    
    def _extrair_texto(self, elemento, tag: str, classe: str) -> str:
        """Extrai texto de elemento por tag e classe"""
        elem = elemento.find(tag, class_=classe)
        return elem.text.strip() if elem else ''
    
    def _formatar_valor(self, valor: Any) -> str:
        """Formata valor monetário"""
        if not valor:
            return 'Não informado'
        
        try:
            if isinstance(valor, (int, float)):
                return f"R$ {valor:,.2f}"
            elif isinstance(valor, str):
                return valor
            else:
                return str(valor)
        except:
            return 'Não informado'
    
    def _get_cache(self, key: str) -> Optional[List]:
        """Obtém dados do cache"""
        try:
            cache_file = self.cache_dir / f"{key}.pkl"
            cache_time = self.config.get('request', {}).get('cache_time', 300)
            
            if cache_file.exists():
                file_age = time.time() - cache_file.stat().st_mtime
                if file_age < cache_time:
                    with open(cache_file, 'rb') as f:
                        return pickle.load(f)
        except:
            pass
        
        return None
    
    def _save_cache(self, key: str, data: List):
        """Salva dados no cache"""
        try:
            cache_file = self.cache_dir / f"{key}.pkl"
            with open(cache_file, 'wb') as f:
                pickle.dump(data, f)
        except Exception as e:
            logger.warning(f"Erro ao salvar cache: {e}")

from pathlib import Path
