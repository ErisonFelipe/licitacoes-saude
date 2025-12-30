# src/utils/notificador.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from datetime import datetime
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

class NotificadorEmail:
    def __init__(self):
        self.host = os.getenv('EMAIL_HOST', '')
        self.port = int(os.getenv('EMAIL_PORT', 587))
        self.user = os.getenv('EMAIL_USER', '')
        self.password = os.getenv('EMAIL_PASS', '')
        self.enabled = all([self.host, self.port, self.user, self.password])
        
    def enviar_relatorio(self, editais_relevantes: List[Dict], total_editais: int):
        """Envia relatório por email"""
        if not self.enabled or not editais_relevantes:
            return False
        
        try:
            # Criar mensagem
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f'🚨 {len(editais_relevantes)} Editais de Saúde Encontrados'
            msg['From'] = self.user
            msg['To'] = self.user
            
            # Corpo do email
            texto = self._criar_corpo_texto(editais_relevantes, total_editais)
            html = self._criar_corpo_html(editais_relevantes, total_editais)
            
            msg.attach(MIMEText(texto, 'plain'))
            msg.attach(MIMEText(html, 'html'))
            
            # Enviar
            with smtplib.SMTP(self.host, self.port) as server:
                server.starttls()
                server.login(self.user, self.password)
                server.send_message(msg)
            
            logger.info(f"📧 Email enviado com {len(editais_relevantes)} editais")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao enviar email: {e}")
            return False
    
    def _criar_corpo_texto(self, editais: List[Dict], total: int) -> str:
        """Cria corpo do email em texto simples"""
        corpo = f"""
        📊 RELATÓRIO DE EDITAIS - SAÚDE
        Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}
        
        📈 Estatísticas:
        - Total processados: {total}
        - Editais relevantes: {len(editais)}
        - Taxa de relevância: {(len(editais)/total*100 if total > 0 else 0):.1f}%
        
        🏆 Principais oportunidades:
        """
        
        for i, edital in enumerate(sorted(editais, 
                                         key=lambda x: x.get('valor_potencial', 0), 
                                         reverse=True)[:5], 1):
            corpo += f"""
            {i}. {edital.get('titulo', '')}
               Órgão: {edital.get('orgao', '')}
               Valor: {edital.get('valor', 'Não informado')}
               Data limite: {edital.get('data_encerramento', '')}
               Urgência: {edital.get('urgencia', 'Normal')}
               Link: {edital.get('link', '')}
            """
        
        corpo += f"""
        
        📁 Sistema automatizado de captação de editais.
        Próxima execução em aproximadamente 6 horas.
        """
        
        return corpo
    
    def _criar_corpo_html(self, editais: List[Dict], total: int) -> str:
        """Cria corpo do email em HTML"""
        oportunidades = ""
        for i, edital in enumerate(sorted(editais, 
                                         key=lambda x: x.get('valor_potencial', 0), 
                                         reverse=True)[:5], 1):
            bg_color = "#ffcccc" if edital.get('urgencia') == 'URGENTE' else "#fff"
            
            oportunidades += f"""
            <tr style="background-color: {bg_color};">
                <td>{i}</td>
                <td><strong>{edital.get('titulo', '')}</strong></td>
                <td>{edital.get('orgao', '')}</td>
                <td>{edital.get('valor', 'Não informado')}</td>
                <td>{edital.get('data_encerramento', '')}</td>
                <td><a href="{edital.get('link', '#')}">Acessar</a></td>
            </tr>
            """
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; }}
                .container {{ max-width: 800px; margin: 0 auto; }}
                .header {{ background-color: #2c3e50; color: white; padding: 20px; text-align: center; }}
                .stats {{ background-color: #ecf0f1; padding: 15px; margin: 20px 0; }}
                table {{ width: 100%; border-collapse: collapse; }}
                th {{ background-color: #3498db; color: white; padding: 10px; }}
                td {{ padding: 8px; border-bottom: 1px solid #ddd; }}
                .urgent {{ color: #e74c3c; font-weight: bold; }}
                .footer {{ margin-top: 30px; font-size: 12px; color: #7f8c8d; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🚨 Editais de Saúde Encontrados</h1>
                    <p>{datetime.now().strftime('%d/%m/%Y %H:%M')}</p>
                </div>
                
                <div class="stats">
                    <h3>📈 Estatísticas da Coleta</h3>
                    <p><strong>Total processados:</strong> {total}</p>
                    <p><strong>Editais relevantes:</strong> {len(editais)}</p>
                    <p><strong>Taxa de relevância:</strong> {(len(editais)/total*100 if total > 0 else 0):.1f}%</p>
                </div>
                
                <h3>🏆 Principais Oportunidades</h3>
                <table>
                    <tr>
                        <th>#</th>
                        <th>Título</th>
                        <th>Órgão</th>
                        <th>Valor</th>
                        <th>Data Limite</th>
                        <th>Ação</th>
                    </tr>
                    {oportunidades}
                </table>
                
                <div class="footer">
                    <p>📁 Sistema automatizado de captação de editais de saúde</p>
                    <p>🔄 Próxima execução automática em aproximadamente 6 horas</p>
                    <p>🔧 Desenvolvido para otimização de oportunidades de licitação</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return html
