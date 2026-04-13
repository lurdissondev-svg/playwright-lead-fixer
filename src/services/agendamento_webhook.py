"""
Webhook Server para processar agendamentos do Bitrix.

Recebe dados do workflow do Bitrix, envia para Belle Software,
atualiza o lead e move para etapa "Agendados".

Uso:
    uvicorn src.services.agendamento_webhook:app --host 0.0.0.0 --port 8000 --reload
"""

from datetime import datetime
from typing import Any

import httpx
import structlog
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from src.config import get_settings

logger = structlog.get_logger()
settings = get_settings()

app = FastAPI(
    title="Agendamento Webhook",
    description="Processa agendamentos do Bitrix para Belle Software",
    version="1.0.0",
)

# URLs
BELLE_WEBHOOK_URL = "http://187.60.56.72:25256"
BITRIX_WEBHOOK_URL = settings.bitrix_webhook_url.rstrip("/")

# Campos do Lead no Bitrix
FIELD_DATA_AGENDAMENTO = "UF_CRM_1725475287"
FIELD_CODIGO_AGENDAMENTO = "UF_CRM_1725475314"
FIELD_PROFISSIONAL = "UF_CRM_1725475343"
FIELD_ESTABELECIMENTO = "UF_CRM_1725475371"
FIELD_PROCEDIMENTO = "UF_CRM_1725475399"
FIELD_TIPO_CONSULTA = "UF_CRM_1732829755"
FIELD_EQUIPAMENTO = "UF_CRM_1732829791"
FIELD_CODIGO_CLIENTE_BELLE = "UF_CRM_1702053628"

# Etapa "Agendado" no funil de Leads (converte lead e cria negócio)
ETAPA_AGENDADOS = "CONVERTED"


class AgendamentoRequest(BaseModel):
    """Dados recebidos do workflow Bitrix."""

    # Dados do Lead
    lead_id: int
    lead_nome: str | None = None
    lead_telefone: str | None = None
    codigo_cliente_belle: str | None = None

    # Dados do Agendamento
    data_agendamento: str  # formato: dd/mm/yyyy
    horario: str  # formato: HH:MM
    estabelecimento_codigo: int
    estabelecimento_nome: str | None = None
    profissional_codigo: int
    profissional_nome: str | None = None
    tipo_agendamento: str
    servicos: str  # lista separada por vírgula
    tempo: int = 15
    equipamento_codigo: int | None = None
    equipamento_nome: str | None = None
    novo_card: bool = False
    observacao: str = ""


class AgendamentoResponse(BaseModel):
    """Resposta do webhook."""

    success: bool
    message: str
    codigo_agendamento: str | None = None
    lead_id: int | None = None
    warning: str | None = None


def bitrix_call(method: str, params: dict | None = None) -> dict[str, Any]:
    """Faz chamada à API do Bitrix."""
    url = f"{BITRIX_WEBHOOK_URL}/{method}"
    try:
        response = httpx.post(url, json=params or {}, timeout=30.0)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as e:
        logger.error("bitrix_api_error", method=method, error=str(e))
        raise


def belle_call(endpoint: str, payload: dict) -> dict[str, Any]:
    """Faz chamada à API da Belle Software."""
    url = f"{BELLE_WEBHOOK_URL}{endpoint}"
    try:
        response = httpx.post(url, json=payload, timeout=30.0)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as e:
        logger.error("belle_api_error", endpoint=endpoint, error=str(e))
        raise


def adicionar_comentario_lead(lead_id: int, comentario: str) -> bool:
    """Adiciona um comentário na timeline do lead."""
    try:
        result = bitrix_call(
            "crm.timeline.comment.add",
            {
                "fields": {
                    "ENTITY_ID": lead_id,
                    "ENTITY_TYPE": "lead",
                    "COMMENT": comentario,
                }
            }
        )
        return result.get("result", False)
    except Exception as e:
        logger.error("erro_adicionar_comentario", lead_id=lead_id, error=str(e))
        return False


def atualizar_lead(lead_id: int, campos: dict) -> bool:
    """Atualiza campos do lead no Bitrix."""
    try:
        result = bitrix_call(
            "crm.lead.update",
            {
                "id": lead_id,
                "fields": campos,
            }
        )
        return result.get("result", False)
    except Exception as e:
        logger.error("erro_atualizar_lead", lead_id=lead_id, error=str(e))
        return False


def mover_para_etapa_agendados(lead_id: int) -> bool:
    """Move o lead para a etapa 'Agendados'."""
    try:
        result = bitrix_call(
            "crm.lead.update",
            {
                "id": lead_id,
                "fields": {
                    "STATUS_ID": ETAPA_AGENDADOS,
                }
            }
        )
        logger.info("lead_movido_agendados", lead_id=lead_id)
        return result.get("result", False)
    except Exception as e:
        logger.error("erro_mover_etapa", lead_id=lead_id, error=str(e))
        return False


def validar_estabelecimento(estabelecimento_codigo: int, estabelecimento_nome: str | None) -> str | None:
    """
    Valida se o estabelecimento está correto.
    Retorna mensagem de aviso se houver problema.
    """
    # Lista de estabelecimentos válidos (ajustar conforme necessário)
    estabelecimentos_validos = {
        1: "CLINICA CREPALDI DERMATO",
        2: "CLINICA BELA LASER",
        3: "NUTROLOGIA",
        # Adicionar outros...
    }

    if estabelecimento_codigo not in estabelecimentos_validos:
        return f"Estabelecimento {estabelecimento_codigo} ({estabelecimento_nome}) pode estar incorreto!"

    return None


@app.get("/")
async def root():
    """Endpoint de health check."""
    return {"status": "ok", "service": "Agendamento Webhook"}


@app.post("/webhook/agendar", response_model=AgendamentoResponse)
async def processar_agendamento(request: Request, dados: AgendamentoRequest):
    """
    Processa agendamento recebido do Bitrix.

    1. Valida estabelecimento
    2. Envia para Belle Software
    3. Atualiza campos do lead
    4. Adiciona comentário na timeline
    5. Move para etapa "Agendados"
    """
    logger.info(
        "webhook_recebido",
        lead_id=dados.lead_id,
        estabelecimento=dados.estabelecimento_codigo,
        profissional=dados.profissional_codigo,
    )

    warning = None

    try:
        # 1. Valida estabelecimento
        aviso_estabelecimento = validar_estabelecimento(
            dados.estabelecimento_codigo,
            dados.estabelecimento_nome
        )
        if aviso_estabelecimento:
            warning = aviso_estabelecimento
            adicionar_comentario_lead(
                dados.lead_id,
                f"⚠️ AVISO: {aviso_estabelecimento}"
            )

        # 2. Prepara payload para Belle Software
        servicos_lista = [s.strip() for s in dados.servicos.split(",") if s.strip()]

        belle_payload = {
            "codCliente": dados.codigo_cliente_belle,
            "nomeCliente": dados.lead_nome,
            "telefoneCliente": dados.lead_telefone,
            "dataAgendamento": dados.data_agendamento,
            "horaAgendamento": dados.horario,
            "codEstabelecimento": dados.estabelecimento_codigo,
            "codProfissional": dados.profissional_codigo,
            "tipoAgendamento": dados.tipo_agendamento,
            "servicos": servicos_lista,
            "tempo": dados.tempo,
            "codEquipamento": dados.equipamento_codigo,
            "novoCard": dados.novo_card,
            "observacao": dados.observacao,
            "leadId": dados.lead_id,
        }

        # 3. Envia para Belle Software
        logger.info("enviando_para_belle", lead_id=dados.lead_id)
        belle_response = belle_call("/agendar", belle_payload)

        codigo_agendamento = belle_response.get("codAgendamento") or belle_response.get("codigo_agendamento")

        if not codigo_agendamento:
            raise HTTPException(
                status_code=500,
                detail=f"Belle não retornou código de agendamento: {belle_response}"
            )

        logger.info(
            "agendamento_criado_belle",
            lead_id=dados.lead_id,
            codigo_agendamento=codigo_agendamento,
        )

        # 4. Atualiza campos do lead no Bitrix
        data_formatada = f"{dados.data_agendamento} {dados.horario}:00"

        campos_atualizar = {
            FIELD_DATA_AGENDAMENTO: data_formatada,
            FIELD_CODIGO_AGENDAMENTO: str(codigo_agendamento),
            FIELD_PROFISSIONAL: dados.profissional_nome or str(dados.profissional_codigo),
            FIELD_ESTABELECIMENTO: dados.estabelecimento_nome or str(dados.estabelecimento_codigo),
            FIELD_PROCEDIMENTO: dados.servicos,
            FIELD_TIPO_CONSULTA: dados.tipo_agendamento,
        }

        if dados.equipamento_nome:
            campos_atualizar[FIELD_EQUIPAMENTO] = dados.equipamento_nome

        atualizar_lead(dados.lead_id, campos_atualizar)
        logger.info("lead_atualizado", lead_id=dados.lead_id)

        # 5. Adiciona comentário de sucesso na timeline
        comentario = f"""✅ **Agendamento Criado com Sucesso**

📅 **Código do Agendamento:** {codigo_agendamento}
📆 **Data:** {dados.data_agendamento}
⏰ **Hora:** {dados.horario}
👨‍⚕️ **Profissional:** {dados.profissional_nome or dados.profissional_codigo}
🏥 **Estabelecimento:** {dados.estabelecimento_nome or dados.estabelecimento_codigo}
💉 **Serviços:** {dados.servicos}
"""
        if dados.equipamento_nome:
            comentario += f"🔧 **Equipamento:** {dados.equipamento_nome}\n"

        adicionar_comentario_lead(dados.lead_id, comentario)

        # 6. Move para etapa "Agendados" (cria negócio automaticamente)
        mover_para_etapa_agendados(dados.lead_id)

        return AgendamentoResponse(
            success=True,
            message="Agendamento processado com sucesso",
            codigo_agendamento=str(codigo_agendamento),
            lead_id=dados.lead_id,
            warning=warning,
        )

    except httpx.HTTPError as e:
        logger.error(
            "erro_http_agendamento",
            lead_id=dados.lead_id,
            error=str(e),
        )

        # Adiciona comentário de erro
        adicionar_comentario_lead(
            dados.lead_id,
            f"❌ **Erro ao criar agendamento:**\n{str(e)}"
        )

        raise HTTPException(status_code=500, detail=str(e))

    except Exception as e:
        logger.error(
            "erro_processar_agendamento",
            lead_id=dados.lead_id,
            error=str(e),
        )

        # Adiciona comentário de erro
        adicionar_comentario_lead(
            dados.lead_id,
            f"❌ **Erro ao processar agendamento:**\n{str(e)}"
        )

        raise HTTPException(status_code=500, detail=str(e))


@app.post("/webhook/bitrix")
async def webhook_bitrix_raw(request: Request):
    """
    Endpoint alternativo que recebe dados raw do Bitrix.
    Útil para debug e para workflows que enviam formato diferente.
    """
    try:
        # Tenta JSON primeiro
        try:
            body = await request.json()
        except:
            # Se não for JSON, tenta form data
            body = dict(await request.form())

        logger.info("webhook_bitrix_raw", body=body)

        # Extrai dados do formato do Bitrix
        lead_id = body.get("document_id[2]") or body.get("DOCUMENT_ID[2]") or body.get("lead_id")

        if not lead_id:
            return {"error": "lead_id não encontrado", "body_received": body}

        # Retorna os dados recebidos para debug
        return {
            "status": "received",
            "lead_id": lead_id,
            "data": body,
        }

    except Exception as e:
        logger.error("erro_webhook_raw", error=str(e))
        return {"error": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
