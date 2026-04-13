"""
Schemas e modelos de dados.
"""

from enum import Enum

from pydantic import BaseModel


class ConfidenceLevel(str, Enum):
    """Nivel de confianca da identificacao."""

    HIGH = "alta"
    MEDIUM = "media"
    LOW = "baixa"


class IdentificationSource(str, Enum):
    """Fonte da identificacao."""

    CACHE = "cache"
    DATABASE = "database"
    AI = "ai"
    NOT_IDENTIFIED = "not_identified"


class LeadOriginResult(BaseModel):
    """Resultado da identificacao de origem do lead."""

    origem: int | None = None
    origem_nome: str | None = None
    campanha: int | None = None
    campanha_nome: str | None = None
    ads: str | None = None
    codigo_rastreamento: str | None = None
    fonte: IdentificationSource = IdentificationSource.NOT_IDENTIFIED
    confianca: ConfidenceLevel = ConfidenceLevel.LOW
    analise: str | None = None


class LeadData(BaseModel):
    """Dados de um lead do Bitrix."""

    id: int
    nome: str | None = None
    origem_atual: int | None = None
    origem_nome_atual: str | None = None
    campanha_atual: int | None = None
    campanha_nome_atual: str | None = None
    ads_atual: str | None = None
    data_criacao: str | None = None


class LeadFixResult(BaseModel):
    """Resultado da correção de um lead."""

    lead_id: int
    nome: str | None = None
    origem_anterior: int | None = None
    origem_nova: int | None = None
    origem_nome_nova: str | None = None
    campanha_anterior: int | None = None
    campanha_nova: int | None = None
    campanha_nome_nova: str | None = None
    ads_novo: str | None = None
    codigo_encontrado: str | None = None
    confianca: str | None = None
    status: str = "pendente"  # pendente, atualizado, erro, ignorado
    mensagem: str | None = None
