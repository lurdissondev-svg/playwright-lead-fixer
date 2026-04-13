"""
Script para corrigir campanha de leads específicos.
Força atualização da campanha com o valor correto baseado no código de rastreamento.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import structlog

structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(20),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)

from src.config import get_settings
from src.services.bitrix_api import BitrixAPI
from src.services.keyword_service import KeywordService
from src.utils.message_parser import extract_tracking_codes, format_messages_for_analysis

settings = get_settings()

# Lead IDs sem campanha correta
LEAD_IDS = [
    173010, 173008, 173000, 172998, 172978, 172946, 172942, 172924,
    172922, 172920, 172912, 172887, 172883, 172874, 172846, 172838,
    172826, 172818, 172764, 172748, 172732, 172730, 172718, 172706,
    172698, 172690, 172676, 172662, 172660, 172658, 172640, 172578,
    172438, 172388, 172380, 172340, 172328,
]

DRY_RUN = "--apply" not in sys.argv


def main():
    print("\n" + "=" * 70)
    print("FIX SPECIFIC LEADS - Correção de campanha de leads")
    print("=" * 70)

    if DRY_RUN:
        print("\n⚠️  MODO DRY-RUN: Nenhuma alteração será feita")
        print("   Use --apply para aplicar as correções\n")
    else:
        print("\n🔧 MODO APLICAR: As correções serão aplicadas!\n")

    bitrix_api = BitrixAPI()
    keyword_service = KeywordService(mapping_file=settings.campanhas_path)

    stats = {"atualizado": 0, "pendente": 0, "ignorado": 0, "erro": 0}

    for i, lead_id in enumerate(LEAD_IDS, 1):
        # Busca dados do lead
        lead_data = bitrix_api.get_lead(lead_id)
        if not lead_data:
            print(f"[{i}/{len(LEAD_IDS)}] Lead {lead_id}: ❌ Não encontrado")
            stats["erro"] += 1
            continue

        nome = lead_data.get("TITLE") or f"{lead_data.get('NAME', '')} {lead_data.get('LAST_NAME', '')}".strip()
        origem_atual = lead_data.get(settings.bitrix_field_origem)
        campanha_atual = lead_data.get(settings.bitrix_field_campanha)

        try:
            origem_atual = int(origem_atual) if origem_atual else None
        except (ValueError, TypeError):
            origem_atual = None
        try:
            campanha_atual = int(campanha_atual) if campanha_atual else None
        except (ValueError, TypeError):
            campanha_atual = None

        print(f"[{i}/{len(LEAD_IDS)}] Lead {lead_id}: {nome}")
        print(f"    Origem atual: {origem_atual} | Campanha atual: {campanha_atual}")

        # Busca mensagens de chat
        messages = bitrix_api.get_chat_messages(lead_id)
        if not messages:
            print(f"    ⚠️  Sem mensagens de chat")
            stats["ignorado"] += 1
            continue

        # Extrai códigos de rastreamento
        codes = extract_tracking_codes(messages)
        formatted = format_messages_for_analysis(messages)

        # Identifica origem correta
        identification = keyword_service.identify_origin(
            messages=formatted,
            extracted_codes=codes,
            lead_id=lead_id,
        )

        campanha_correta = identification.campanha
        campanha_nome = identification.campanha_nome
        origem_correta = identification.origem
        origem_nome = identification.origem_nome
        ads_correto = identification.ads
        codigo = identification.codigo_rastreamento

        if not codigo:
            print(f"    ⚠️  Nenhum código de rastreamento encontrado - ignorado")
            stats["ignorado"] += 1
            continue

        print(f"    Código: [{codigo}]")
        print(f"    Campanha correta: {campanha_nome} ({campanha_correta})")
        print(f"    Origem correta: {origem_nome} ({origem_correta})")

        # Verifica se a campanha já está correta
        if campanha_atual == campanha_correta:
            print(f"    ✅ Campanha já está correta!")
            stats["ignorado"] += 1
            continue

        # Atualiza
        if DRY_RUN:
            print(f"    🔄 SERIA ATUALIZADO: campanha {campanha_atual} → {campanha_correta} ({campanha_nome})")
            stats["pendente"] += 1
        else:
            success = bitrix_api.update_lead(
                lead_id=lead_id,
                campanha=campanha_correta,
                ads=ads_correto,
            )
            if success:
                print(f"    ✅ ATUALIZADO: campanha {campanha_atual} → {campanha_correta} ({campanha_nome})")
                stats["atualizado"] += 1
            else:
                print(f"    ❌ ERRO ao atualizar")
                stats["erro"] += 1

        print()

    # Resumo
    print("=" * 70)
    print("RESUMO")
    print("=" * 70)
    print(f"Total processados: {len(LEAD_IDS)}")
    for status, count in stats.items():
        if count > 0:
            print(f"  {status}: {count}")

    bitrix_api.close()


if __name__ == "__main__":
    main()
