"""
Servico de identificacao de origem por palavras-chave.
Carrega mapeamentos do arquivo CAMPANHAS.md.
"""

import re
from pathlib import Path

import structlog

from src.models.schemas import (
    ConfidenceLevel,
    IdentificationSource,
    LeadOriginResult,
)

logger = structlog.get_logger()

# Caminho padrao do arquivo CAMPANHAS.md
DEFAULT_MAPPING_FILE = Path(__file__).parent.parent.parent.parent / "chatbot identificador de lead" / "docs" / "CAMPANHAS.md"


class KeywordMapping:
    """Representa um mapeamento de codigo/palavra-chave para origem."""

    def __init__(
        self,
        codigo: str | None,
        palavras_chave: list[str],
        origem_id: int,
        origem_nome: str,
        campanha_id: int,
        campanha_nome: str,
        ads: str | None = None,
    ):
        self.codigo = codigo.lower() if codigo else None
        self.palavras_chave = [p.lower() for p in palavras_chave]
        self.origem_id = origem_id
        self.origem_nome = origem_nome
        self.campanha_id = campanha_id
        self.campanha_nome = campanha_nome
        self.ads = ads if ads else None


class KeywordService:
    """
    Servico para identificacao de origem de leads por palavras-chave.
    Carrega mapeamentos do arquivo CAMPANHAS.md.
    """

    # Valores padrao quando nada e encontrado
    DEFAULT_ORIGEM = 1790  # Iniciativa do paciente
    DEFAULT_CAMPANHA = 7360  # Nao veio por campanha

    def __init__(self, mapping_file: Path | str | None = None):
        self.mapping_file = Path(mapping_file) if mapping_file else DEFAULT_MAPPING_FILE
        self.mappings: list[KeywordMapping] = []
        self.code_mappings: dict[str, KeywordMapping] = {}
        self._load_mappings()

    def _load_mappings(self) -> None:
        """Carrega mapeamentos do arquivo CAMPANHAS.md."""
        if not self.mapping_file.exists():
            logger.warning("mapping_file_not_found", path=str(self.mapping_file))
            return

        try:
            content = self.mapping_file.read_text(encoding="utf-8")

            # Regex para encontrar secoes com origem_id
            section_pattern = re.compile(
                r'###\s+(.+?)\s*\(origem_id:\s*(\d+)\)\s*\n'
                r'\s*\|[^\n]+\|\s*\n'
                r'\s*\|[-|\s]+\|\s*\n'
                r'((?:\s*\|[^\n]+\|\s*\n)+)',
                re.MULTILINE
            )

            for match in section_pattern.finditer(content):
                origem_nome = match.group(1).strip()
                origem_id = int(match.group(2))
                table_rows = match.group(3)

                row_pattern = re.compile(
                    r'\|\s*`([^`]+)`\s*\|'
                    r'\s*([^|]+)\s*\|'
                    r'\s*`(\d+)`\s*\|'
                    r'\s*([^|]*)\s*\|'
                )

                for row_match in row_pattern.finditer(table_rows):
                    codigo = row_match.group(1).strip().lower()
                    campanha_nome = row_match.group(2).strip()
                    campanha_id = int(row_match.group(3))
                    ads_raw = row_match.group(4).strip()

                    if ads_raw == "-" or not ads_raw:
                        ads = None
                    else:
                        ads = ads_raw.strip("`").strip() or None

                    mapping = KeywordMapping(
                        codigo=codigo,
                        palavras_chave=[],
                        origem_id=origem_id,
                        origem_nome=origem_nome,
                        campanha_id=campanha_id,
                        campanha_nome=campanha_nome,
                        ads=ads,
                    )

                    self.mappings.append(mapping)

                    if mapping.codigo:
                        self.code_mappings[mapping.codigo] = mapping

            logger.info(
                "mappings_loaded",
                total=len(self.mappings),
                codes=len(self.code_mappings),
            )

        except Exception as e:
            logger.error("failed_to_load_mappings", error=str(e))

    def identify_origin(
        self,
        messages: list[str],
        extracted_codes: list[str],
        lead_id: int,
    ) -> LeadOriginResult:
        """
        Identifica origem do lead baseado em codigos e palavras-chave.

        Args:
            messages: Lista de mensagens formatadas
            extracted_codes: Codigos [xxx] extraidos das mensagens
            lead_id: ID do lead para logging

        Returns:
            LeadOriginResult com origem identificada
        """
        logger.debug("keyword_analysis_started", lead_id=lead_id, codes=extracted_codes)

        # 1. Primeiro tenta por codigo de rastreamento
        for code in extracted_codes:
            code_lower = code.lower()
            if code_lower in self.code_mappings:
                mapping = self.code_mappings[code_lower]
                logger.debug("origin_found_by_code", code=code, origem=mapping.origem_nome)
                return LeadOriginResult(
                    origem=mapping.origem_id,
                    origem_nome=mapping.origem_nome,
                    campanha=mapping.campanha_id,
                    campanha_nome=mapping.campanha_nome,
                    ads=mapping.ads,
                    codigo_rastreamento=code,
                    fonte=IdentificationSource.DATABASE,
                    confianca=ConfidenceLevel.HIGH,
                    analise=f"Codigo [{code}] encontrado: {mapping.origem_nome}",
                )

        # 2. Busca por palavras-chave
        all_text = " ".join(messages).lower()

        for mapping in self.mappings:
            if not mapping.palavras_chave:
                continue

            for keyword in mapping.palavras_chave:
                pattern = rf"\b{re.escape(keyword)}\b"
                if re.search(pattern, all_text):
                    logger.debug("origin_found_by_keyword", keyword=keyword, origem=mapping.origem_nome)
                    return LeadOriginResult(
                        origem=mapping.origem_id,
                        origem_nome=mapping.origem_nome,
                        campanha=mapping.campanha_id,
                        campanha_nome=mapping.campanha_nome,
                        ads=mapping.ads,
                        codigo_rastreamento=None,
                        fonte=IdentificationSource.AI,
                        confianca=ConfidenceLevel.MEDIUM,
                        analise=f"Palavra-chave '{keyword}' encontrada: {mapping.origem_nome}",
                    )

        # 3. Nao encontrou nada
        logger.debug("origin_not_identified", lead_id=lead_id)
        return LeadOriginResult(
            origem=self.DEFAULT_ORIGEM,
            origem_nome="Iniciativa do paciente",
            campanha=self.DEFAULT_CAMPANHA,
            campanha_nome="Nao veio por campanha",
            ads=None,
            codigo_rastreamento=None,
            fonte=IdentificationSource.AI,
            confianca=ConfidenceLevel.LOW,
            analise="Nenhum codigo ou palavra-chave identificada",
        )

    def lookup_code(self, codigo: str) -> dict | None:
        """
        Busca informacoes de um codigo de rastreamento.

        Args:
            codigo: Codigo sem colchetes

        Returns:
            Dict com origem, campanha, ads ou None se nao encontrado
        """
        code_lower = codigo.lower()
        if code_lower in self.code_mappings:
            mapping = self.code_mappings[code_lower]
            return {
                "origem": mapping.origem_id,
                "campanha": mapping.campanha_id,
                "ads": mapping.ads,
                "origem_nome": mapping.origem_nome,
                "campanha_nome": mapping.campanha_nome,
            }
        return None
