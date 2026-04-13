"""
Cliente para API da Belle Software.
Gerencia agendamentos via webhook.
"""

from typing import Any
import httpx
import structlog

logger = structlog.get_logger()

BELLE_WEBHOOK_URL = "http://187.60.56.72:25256"


class BelleService:
    """Cliente para API da Belle Software."""

    def __init__(self, webhook_url: str = BELLE_WEBHOOK_URL):
        self.webhook_url = webhook_url
        self.client = httpx.Client(timeout=30.0)

    def criar_agendamento(
        self,
        lead_id: int,
        cliente_nome: str,
        cliente_telefone: str,
        cliente_codigo: str | None,
        data_agendamento: str,
        horario: str,
        estabelecimento_codigo: int,
        profissional_codigo: int,
        tipo_agendamento: str,
        servicos: list[str],
        tempo: int = 15,
        equipamento_codigo: int | None = None,
        novo_card: bool = False,
        observacao: str = "",
    ) -> dict[str, Any]:
        """
        Cria um agendamento na Belle Software.

        Returns:
            Resposta da Belle com código do agendamento
        """
        payload = {
            "lead_id": lead_id,
            "cliente": {
                "nome": cliente_nome,
                "telefone": cliente_telefone,
                "codigo": cliente_codigo,
            },
            "agendamento": {
                "data": data_agendamento,
                "horario": horario,
                "estabelecimento": estabelecimento_codigo,
                "profissional": profissional_codigo,
                "tipo": tipo_agendamento,
                "servicos": servicos,
                "tempo": tempo,
                "equipamento": equipamento_codigo,
                "novo_card": novo_card,
                "observacao": observacao,
            },
        }

        try:
            logger.info(
                "belle_criar_agendamento",
                lead_id=lead_id,
                estabelecimento=estabelecimento_codigo,
                profissional=profissional_codigo,
            )

            response = self.client.post(
                f"{self.webhook_url}/agendar",
                json=payload,
            )
            response.raise_for_status()
            result = response.json()

            logger.info(
                "belle_agendamento_criado",
                lead_id=lead_id,
                codigo_agendamento=result.get("codigo_agendamento"),
            )

            return result

        except httpx.HTTPError as e:
            logger.error(
                "belle_erro_agendamento",
                lead_id=lead_id,
                error=str(e),
            )
            raise

    def close(self):
        """Fecha o cliente HTTP."""
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
