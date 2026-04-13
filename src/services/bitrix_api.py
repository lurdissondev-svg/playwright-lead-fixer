"""
Cliente API REST do Bitrix24.
Busca e atualiza leads via webhook.
"""

import time
from datetime import datetime
from typing import Any

import httpx
import structlog

from src.config import get_settings
from src.models.schemas import LeadData

logger = structlog.get_logger()
settings = get_settings()


class BitrixAPI:
    """Cliente para API REST do Bitrix24."""

    def __init__(self, webhook_url: str | None = None):
        self.webhook_url = (webhook_url or settings.bitrix_webhook_url).rstrip("/")
        self.client = httpx.Client(timeout=30.0)

    def _call(self, method: str, params: dict | None = None, max_retries: int = 5) -> dict[str, Any]:
        """Faz chamada à API do Bitrix com retry automático para rate limit."""
        url = f"{self.webhook_url}/{method}"
        for attempt in range(max_retries):
            try:
                response = self.client.post(url, json=params or {})
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429 and attempt < max_retries - 1:
                    wait = 2 ** attempt + 1  # 2, 3, 5, 9, 17 seconds
                    logger.warning("rate_limited_retrying", method=method, attempt=attempt + 1, wait=wait)
                    time.sleep(wait)
                    continue
                logger.error("bitrix_api_error", method=method, error=str(e))
                raise
            except httpx.HTTPError as e:
                logger.error("bitrix_api_error", method=method, error=str(e))
                raise

    def get_leads_to_fix(
        self,
        origem_nao_identificado: int = 634,
        campanha_orelha_rasgada: int = 8214,
        data_inicio: str = "2025-01-01",
        data_fim: str = "2025-12-31",
        campanha_vazia: bool = False,
    ) -> list[LeadData]:
        """
        Busca leads que precisam ser corrigidos.

        Critérios:
        - Origem = "Não identificado" (634) OU
        - Campanha = "Tratamento de Orelha Rasgada" (8214) OU
        - Campanha vazia (se campanha_vazia=True)
        - Data de criação em janeiro/2026
        """
        leads = []

        # Busca leads com origem não identificada
        leads_origem = self._fetch_leads_by_filter(
            {
                settings.bitrix_field_origem: origem_nao_identificado,
                ">=DATE_CREATE": data_inicio,
                "<=DATE_CREATE": data_fim,
            }
        )
        leads.extend(leads_origem)

        if campanha_vazia:
            # Busca leads com campanha vazia/não preenchida
            leads_campanha = self._fetch_leads_by_filter(
                {
                    settings.bitrix_field_campanha: "",
                    ">=DATE_CREATE": data_inicio,
                    "<=DATE_CREATE": data_fim,
                }
            )
        else:
            # Busca leads com campanha errada (orelha rasgada)
            leads_campanha = self._fetch_leads_by_filter(
                {
                    settings.bitrix_field_campanha: campanha_orelha_rasgada,
                    ">=DATE_CREATE": data_inicio,
                    "<=DATE_CREATE": data_fim,
                }
            )

        # Adiciona apenas leads que não estão na lista
        lead_ids = {l.id for l in leads}
        for lead in leads_campanha:
            if lead.id not in lead_ids:
                leads.append(lead)

        logger.info("leads_to_fix_found", count=len(leads))
        return leads

    def _fetch_leads_by_filter(self, filter_params: dict) -> list[LeadData]:
        """Busca leads com paginação."""
        leads = []
        start = 0

        while True:
            result = self._call(
                "crm.lead.list",
                {
                    "filter": filter_params,
                    "select": [
                        "ID",
                        "TITLE",
                        "NAME",
                        "LAST_NAME",
                        "DATE_CREATE",
                        settings.bitrix_field_origem,
                        settings.bitrix_field_campanha,
                        settings.bitrix_field_ads,
                    ],
                    "start": start,
                },
            )

            items = result.get("result", [])
            if not items:
                break

            for item in items:
                nome = item.get("TITLE") or f"{item.get('NAME', '')} {item.get('LAST_NAME', '')}".strip()
                leads.append(
                    LeadData(
                        id=int(item["ID"]),
                        nome=nome or f"Lead {item['ID']}",
                        origem_atual=item.get(settings.bitrix_field_origem),
                        campanha_atual=item.get(settings.bitrix_field_campanha),
                        ads_atual=item.get(settings.bitrix_field_ads),
                        data_criacao=item.get("DATE_CREATE"),
                    )
                )

            # Verifica se tem mais páginas
            if result.get("next"):
                start = result["next"]
            else:
                break

        return leads

    def get_lead(self, lead_id: int) -> dict[str, Any] | None:
        """Busca dados de um lead específico."""
        try:
            result = self._call("crm.lead.get", {"id": lead_id})
            return result.get("result")
        except Exception as e:
            logger.error("failed_to_get_lead", lead_id=lead_id, error=str(e))
            return None

    def update_lead(
        self,
        lead_id: int,
        origem: int | None = None,
        campanha: int | None = None,
        ads: str | None = None,
    ) -> bool:
        """
        Atualiza campos de origem do lead.

        Args:
            lead_id: ID do lead
            origem: ID da nova origem
            campanha: ID da nova campanha
            ads: Tag de ads

        Returns:
            True se atualizado com sucesso
        """
        fields = {}

        if origem is not None:
            fields[settings.bitrix_field_origem] = origem
        if campanha is not None:
            fields[settings.bitrix_field_campanha] = campanha
        if ads is not None:
            fields[settings.bitrix_field_ads] = ads

        if not fields:
            return True

        try:
            result = self._call(
                "crm.lead.update",
                {"id": lead_id, "fields": fields},
            )
            success = result.get("result", False)
            if success:
                logger.info(
                    "lead_updated",
                    lead_id=lead_id,
                    origem=origem,
                    campanha=campanha,
                )
            return success
        except Exception as e:
            logger.error("failed_to_update_lead", lead_id=lead_id, error=str(e))
            return False

    def get_lead_activities(self, lead_id: int) -> list[dict]:
        """Busca atividades/timeline do lead (inclui mensagens)."""
        try:
            result = self._call(
                "crm.activity.list",
                {
                    "filter": {
                        "OWNER_TYPE_ID": 1,  # Lead
                        "OWNER_ID": lead_id,
                    },
                    "select": ["*", "COMMUNICATIONS"],
                },
            )
            return result.get("result", [])
        except Exception as e:
            logger.error("failed_to_get_activities", lead_id=lead_id, error=str(e))
            return []

    def get_chat_messages(self, lead_id: int) -> list[dict]:
        """
        Busca mensagens de chat de um lead via API Open Lines.

        Returns:
            Lista de mensagens com text e sender_type
        """
        messages = []

        try:
            # 1. Busca atividades de chat (Open Lines)
            activities = self._call(
                "crm.activity.list",
                {
                    "filter": {
                        "OWNER_TYPE_ID": 1,
                        "OWNER_ID": lead_id,
                        "PROVIDER_ID": "IMOPENLINES_SESSION",
                    },
                    "select": ["ID", "ASSOCIATED_ENTITY_ID", "SUBJECT"],
                },
            )

            for activity in activities.get("result", []):
                session_id = activity.get("ASSOCIATED_ENTITY_ID")
                if not session_id:
                    continue

                # 2. Busca histórico de mensagens da sessão
                try:
                    history = self._call(
                        "imopenlines.session.history.get",
                        {"SESSION_ID": int(session_id)},
                    )

                    result = history.get("result", {})
                    msgs = result.get("message", {})

                    for msg_id, msg_data in msgs.items():
                        text = msg_data.get("text", "")
                        sender_id = msg_data.get("senderid", "0")

                        # Ignora mensagens de sistema
                        if not text or sender_id == "0":
                            continue

                        # Remove BBCode mas PRESERVA códigos de rastreamento [xxx]
                        import re
                        text = re.sub(r'\[USER=[^\]]+\][^\[]*\[/USER\]', '', text)
                        # Remove apenas BBCodes conhecidos, não códigos de rastreamento
                        text = re.sub(r'\[/?(URL|b|i|s|u|code|quote|size|color|img|table|tr|td|hr|left|right|center)\b[^\]]*\]', '', text, flags=re.IGNORECASE)
                        # Remove URLs entre colchetes que sobraram
                        text = re.sub(r'https?://\S+', '', text)

                        if len(text.strip()) < 3:
                            continue

                        # Determina tipo: se é do bot/operador ou cliente
                        # Operadores tem IDs grandes, clientes tem IDs específicos do chat
                        is_client = sender_id.startswith("chat") or int(sender_id) > 100000

                        messages.append({
                            "text": text.strip(),
                            "sender_type": "CLIENTE" if is_client else "SISTEMA",
                        })

                except Exception as e:
                    logger.debug("failed_to_get_session_history", session_id=session_id, error=str(e))

            logger.info("chat_messages_found", lead_id=lead_id, count=len(messages))

        except Exception as e:
            logger.error("failed_to_get_chat_messages", lead_id=lead_id, error=str(e))

        return messages

    def get_leads_with_empty_fields(
        self,
        data_inicio: str = "2026-01-01",
        data_fim: str = "2026-12-31",
    ) -> list[LeadData]:
        """
        Busca leads com origem OU campanha vazios no período.

        Retorna leads onde pelo menos um dos campos não está preenchido.
        Usa False como filtro (campos de lista no Bitrix usam false para vazio).
        """
        leads = []
        lead_ids: set[int] = set()

        # Busca leads com origem vazia (false = campo não preenchido)
        for lead in self._fetch_leads_by_filter({
            settings.bitrix_field_origem: False,
            ">=DATE_CREATE": data_inicio,
            "<=DATE_CREATE": data_fim,
        }):
            if lead.id not in lead_ids:
                leads.append(lead)
                lead_ids.add(lead.id)

        logger.info("leads_origem_vazia", count=len(leads))

        # Busca leads com campanha vazia
        count_before = len(leads)
        for lead in self._fetch_leads_by_filter({
            settings.bitrix_field_campanha: False,
            ">=DATE_CREATE": data_inicio,
            "<=DATE_CREATE": data_fim,
        }):
            if lead.id not in lead_ids:
                leads.append(lead)
                lead_ids.add(lead.id)

        logger.info("leads_campanha_vazia_extra", count=len(leads) - count_before)
        logger.info("leads_with_empty_fields_total", count=len(leads))
        return leads

    def close(self):
        """Fecha o cliente HTTP."""
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
