import pdfplumber
import requests
import os
from typing import Optional, Dict, Any
import io
import PyPDF2
import re
from datetime import datetime

class PDFProcessor:
    def __init__(self, download_dir: str = "data/raw"):
        self.download_dir = download_dir
        os.makedirs(download_dir, exist_ok=True)
    
    def baixar_pdf(self, url: str, filename: Optional[str] = None) -> Optional[str]:
        """Baixa um PDF da URL fornecida"""
        try:
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            if not filename:
                filename = f"edital_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            
            filepath = os.path.join(self.download_dir, filename)
            
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            return filepath
            
        except Exception as e:
            print(f"Erro ao baixar PDF: {e}")
            return None
    
    def extrair_texto_pdf(self, pdf_path: str) -> str:
        """Extrai texto de um PDF"""
        texto_completo = ""
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for pagina in pdf.pages:
                    texto = pagina.extract_text()
                    if texto:
                        texto_completo += texto + "\n"
        
        except Exception as e:
            print(f"Erro ao extrair texto do PDF: {e}")
            # Tentar com PyPDF2 como fallback
            texto_completo = self._extrair_com_pypdf2(pdf_path)
        
        return texto_completo
    
    def _extrair_com_pypdf2(self, pdf_path: str) -> str:
        """Extrai texto usando PyPDF2 como fallback"""
        texto = ""
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                for page in reader.pages:
                    texto += page.extract_text() + "\n"
        except:
            pass
        
        return texto
    
    def extrair_informacoes_estruturadas(self, texto: str) -> Dict[str, Any]:
        """Extrai informações específicas do texto do edital"""
        info = {
            'titulo': self._extrair_titulo(texto),
            'orgao': self._extrair_orgao(texto),
            'data_abertura': self._extrair_data(texto, 'abertura'),
            'data_encerramento': self._extrair_data(texto, 'encerramento'),
            'valor_estimado': self._extrair_valor(texto),
            'objeto': self._extrair_objeto(texto),
            'contato': self._extrair_contato(texto),
            'requisitos': self._extrair_requisitos(texto),
            'prazo_entrega': self._extrair_prazo(texto)
        }
        
        return info
    
    def _extrair_titulo(self, texto: str) -> str:
        """Extrai título do edital"""
        # Procura por padrões comuns de título
        padroes = [
            r'EDITAL (?:DE )?LICITAÇÃO N[º°]?\s*(\d+/\d+)',
            r'PROCESSO N[º°]?\s*(\d+\.\d+\.\d+)',
            r'CHAMADA PÚBLICA N[º°]?\s*(\d+)',
            r'PREGÃO (?:ELETRÔNICO )?N[º°]?\s*(\d+/\d+)'
        ]
        
        for padrao in padroes:
            match = re.search(padrao, texto[:1000], re.IGNORECASE)
            if match:
                return match.group(0)
        
        # Se não encontrar padrão, retorna as primeiras linhas
        linhas = texto.split('\n')
        for linha in linhas[:5]:
            if len(linha.strip()) > 10:
                return linha.strip()[:200]
        
        return "Título não identificado"
    
    def _extrair_orgao(self, texto: str) -> str:
        """Extrai o órgão responsável"""
        padroes = [
            r'ÓRGÃO:\s*(.+)',
            r'UNIDADE GESTORA:\s*(.+)',
            r'CONTRATANTE:\s*(.+)',
            r'MINISTÉRIO DA SAÚDE',
            r'SECRETARIA (?:MUNICIPAL|ESTADUAL) DA SAÚDE'
        ]
        
        for padrao in padroes:
            match = re.search(padrao, texto, re.IGNORECASE)
            if match:
                return match.group(0).strip()
        
        return "Órgão não identificado"
    
    def _extrair_valor(self, texto: str) -> Optional[float]:
        """Extrai valor estimado"""
        padroes = [
            r'R\$\s*([\d.,]+)',
            r'VALOR (?:ESTIMADO|TOTAL):\s*R\$\s*([\d.,]+)',
            r'(\d[\d.,]*)\s*(?:reais|R\$)'
        ]
        
        for padrao in padroes:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                # Pega o maior valor encontrado (geralmente é o total)
                valores = []
                for match in matches:
                    if isinstance(match, tuple):
                        match = match[0]
                    valor_str = match.replace('.', '').replace(',', '.')
                    try:
                        valor = float(valor_str)
                        valores.append(valor)
                    except:
                        pass
                
                if valores:
                    return max(valores)
        
        return None
    
    def _extrair_data(self, texto: str, tipo: str) -> Optional[str]:
        """Extrai datas do texto"""
        if tipo == 'abertura':
            padroes = [
                r'DATA (?:DE )?ABERTURA:\s*(\d{2}/\d{2}/\d{4})',
                r'ABERTURA:\s*(\d{2}/\d{2}/\d{4})',
                r'(\d{2}/\d{2}/\d{4}).*?(?:abertura|sessão pública)'
            ]
        else:  # encerramento
            padroes = [
                r'DATA (?:DE )?ENCERRAMENTO:\s*(\d{2}/\d{2}/\d{4})',
                r'RECEBIMENTO.*?(\d{2}/\d{2}/\d{4})',
                r'(\d{2}/\d{2}/\d{4}).*?(?:encerramento|encerra)'
            ]
        
        for padrao in padroes:
            match = re.search(padrao, texto, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None