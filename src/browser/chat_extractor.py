"""
Extrator de mensagens do chat de leads no Bitrix24.
Usa Playwright para navegar e extrair conteúdo.
"""

import re
import time
from typing import Any

import structlog
from playwright.sync_api import Page

logger = structlog.get_logger()

BITRIX_URL = "https://crepaldi.bitrix24.com.br"


class ChatExtractor:
    """Extrai mensagens do chat de leads no Bitrix24."""

    def __init__(self, page: Page):
        self.page = page

    def extract_messages(self, lead_id: int) -> list[dict[str, Any]]:
        """
        Extrai mensagens do chat de um lead.

        Args:
            lead_id: ID do lead

        Returns:
            Lista de mensagens com text e sender_type
        """
        logger.info("extracting_messages", lead_id=lead_id)
        messages = []

        try:
            # Navega para o lead
            url = f"{BITRIX_URL}/crm/lead/details/{lead_id}/"
            self.page.goto(url, timeout=30000)
            self.page.wait_for_load_state("domcontentloaded", timeout=20000)
            time.sleep(3)  # Aguarda carregamento dinâmico

            # Tenta clicar na aba "Mensagem" se existir
            self._try_click_message_tab()

            # Extrai da timeline/área de atividades
            messages = self._extract_from_activity_area()

            if not messages:
                # Tenta extrair todo texto da timeline como fallback
                messages = self._extract_timeline_text()

            logger.info("messages_extracted", lead_id=lead_id, count=len(messages))

        except Exception as e:
            logger.error("failed_to_extract_messages", lead_id=lead_id, error=str(e))

        return messages

    def _try_click_message_tab(self) -> None:
        """Tenta clicar na aba de Mensagem se existir."""
        try:
            # Procura abas de mensagem/chat
            tab_selectors = [
                'span:has-text("Mensagem")',
                'span:has-text("Whatsapp")',
                '[data-id="message"]',
                '.ui-tab-content-message',
            ]

            for selector in tab_selectors:
                tab = self.page.locator(selector).first
                if tab.is_visible(timeout=2000):
                    tab.click()
                    time.sleep(1)
                    return

        except Exception:
            pass

    def _extract_from_activity_area(self) -> list[dict[str, Any]]:
        """Extrai mensagens da área de atividades/timeline."""
        messages = []

        try:
            # A área de atividades fica do lado direito
            # Procura por elementos que contêm mensagens de chat
            chat_selectors = [
                ".crm-entity-stream-section-content",
                ".crm-entity-stream-content-event",
                ".crm-timeline-card",
                ".crm-timeline-stream-section",
                "[class*='timeline'] [class*='content']",
                "[class*='stream'] [class*='event']",
            ]

            for selector in chat_selectors:
                try:
                    items = self.page.locator(selector).all()
                    if items:
                        for item in items:
                            try:
                                text = item.inner_text(timeout=2000).strip()
                                if text and len(text) >= 5:
                                    # Verifica se parece mensagem de chat (não evento do sistema)
                                    if self._is_chat_message(text):
                                        messages.append({
                                            "text": self._clean_text(text),
                                            "sender_type": self._detect_sender_type(item, text),
                                        })
                            except Exception:
                                continue
                        if messages:
                            break
                except Exception:
                    continue

        except Exception as e:
            logger.debug("activity_area_extraction_failed", error=str(e))

        return messages

    def _is_chat_message(self, text: str) -> bool:
        """Verifica se o texto parece ser uma mensagem de chat."""
        # Ignora eventos de sistema comuns
        system_patterns = [
            "Criado a partir",
            "Etapa alterada",
            "Lead criado",
            "Item não foi encontrado",
            "Adicionar uma nova atividade",
            "Coisas a fazer",
            "Fluxos de trabalho",
        ]

        text_lower = text.lower()
        for pattern in system_patterns:
            if pattern.lower() in text_lower:
                return False

        # Verifica se contém indicadores de mensagem
        chat_indicators = [
            "bate-papo",
            "chat",
            "mensagem",
            "whatsapp",
            "[",  # Códigos de rastreamento
        ]

        for indicator in chat_indicators:
            if indicator.lower() in text_lower:
                return True

        # Se não tem indicadores claros, assume que é mensagem se for curto
        return len(text) < 500

    def _detect_sender_type(self, item, text: str) -> str:
        """Detecta se é mensagem do cliente ou do sistema."""
        try:
            classes = item.get_attribute("class") or ""

            # Indicadores de mensagem de entrada (cliente)
            if any(ind in classes for ind in ["incoming", "client", "entrada"]):
                return "CLIENTE"

            # Indicadores de mensagem de saída (operador)
            if any(ind in classes for ind in ["outgoing", "operator", "saida"]):
                return "SISTEMA"

        except Exception:
            pass

        # Heurística: se contém código de rastreamento, provavelmente é do cliente
        if re.search(r'\[[a-zA-Z0-9]{2,15}\]', text):
            return "CLIENTE"

        return "SISTEMA"

    def _extract_timeline_text(self) -> list[dict[str, Any]]:
        """Extrai todo texto da timeline como fallback."""
        messages = []

        try:
            # Pega toda a área de timeline
            timeline = self.page.locator('[class*="crm-entity-stream"], [class*="timeline"]').first

            if timeline.is_visible(timeout=3000):
                full_text = timeline.inner_text(timeout=5000)

                # Procura por códigos de rastreamento no texto
                if re.search(r'\[[a-zA-Z0-9]{2,15}\]', full_text):
                    messages.append({
                        "text": self._clean_text(full_text),
                        "sender_type": "CLIENTE",
                    })

        except Exception as e:
            logger.debug("timeline_text_extraction_failed", error=str(e))

        return messages

    def _clean_text(self, text: str) -> str:
        """Limpa texto removendo elementos desnecessários."""
        # Remove timestamps comuns
        text = re.sub(r'\d{2}:\d{2}(:\d{2})?', '', text)

        # Remove múltiplas linhas em branco
        text = re.sub(r'\n+', ' ', text)

        # Remove espaços extras
        text = ' '.join(text.split())

        return text.strip()

    def extract_all_text(self, lead_id: int) -> str:
        """
        Extrai todo texto visível da página do lead.
        Fallback quando extração estruturada falha.

        Args:
            lead_id: ID do lead

        Returns:
            Todo texto da página como string
        """
        try:
            url = f"{BITRIX_URL}/crm/lead/details/{lead_id}/"
            self.page.goto(url, timeout=30000)
            self.page.wait_for_load_state("domcontentloaded", timeout=20000)
            time.sleep(3)

            # Pega todo texto da página
            body_text = self.page.locator("body").inner_text(timeout=10000)
            return self._clean_text(body_text)

        except Exception as e:
            logger.error("failed_to_extract_text", lead_id=lead_id, error=str(e))
            return ""
