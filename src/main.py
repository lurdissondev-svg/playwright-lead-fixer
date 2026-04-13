"""
Lead Fixer - Corrige leads não identificados ou com campanha errada.

Uso:
    python -m src.main --dry-run          # Modo teste (não altera nada)
    python -m src.main --limit 10         # Processa apenas 10 leads
    python -m src.main                    # Executa completo
"""

import argparse
import sys
from pathlib import Path

import structlog

# Adiciona src ao path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import get_settings
from src.models.schemas import ConfidenceLevel, LeadFixResult
from src.services.bitrix_api import BitrixAPI
from src.services.keyword_service import KeywordService
from src.utils.message_parser import extract_tracking_codes, format_messages_for_analysis
from src.utils.report import ReportGenerator

# Configura logging
structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(0),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()
settings = get_settings()


def process_lead(
    lead_id: int,
    nome: str,
    origem_atual: int | None,
    campanha_atual: int | None,
    keyword_service: KeywordService,
    bitrix_api: BitrixAPI,
    dry_run: bool = False,
    preencher_padrao: bool = False,
) -> LeadFixResult:
    """
    Processa um lead: extrai mensagens via API, identifica origem e atualiza.

    Args:
        lead_id: ID do lead
        nome: Nome do lead
        origem_atual: Origem atual
        campanha_atual: Campanha atual
        keyword_service: Serviço de identificação
        bitrix_api: API do Bitrix
        dry_run: Se True, não atualiza
        preencher_padrao: Se True, preenche com valores padrão mesmo sem código

    Returns:
        Resultado da correção
    """
    result = LeadFixResult(
        lead_id=lead_id,
        nome=nome,
        origem_anterior=origem_atual,
        campanha_anterior=campanha_atual,
    )

    try:
        # 1. Extrai mensagens do chat via API (muito mais rápido!)
        logger.info("processing_lead", lead_id=lead_id, nome=nome)
        messages = bitrix_api.get_chat_messages(lead_id)

        if not messages and not preencher_padrao:
            result.status = "ignorado"
            result.mensagem = "Nenhuma mensagem de chat encontrada"
            logger.warning("no_messages_found", lead_id=lead_id)
            return result

        if not messages:
            messages = []

        # 2. Extrai códigos de rastreamento
        codes = extract_tracking_codes(messages)
        formatted = format_messages_for_analysis(messages)

        # 3. Identifica origem
        identification = keyword_service.identify_origin(
            messages=formatted,
            extracted_codes=codes,
            lead_id=lead_id,
        )

        result.origem_nova = identification.origem
        result.origem_nome_nova = identification.origem_nome
        result.campanha_nova = identification.campanha
        result.campanha_nome_nova = identification.campanha_nome
        result.ads_novo = identification.ads
        result.codigo_encontrado = identification.codigo_rastreamento
        result.confianca = identification.confianca.value

        # 4. Verifica se precisa atualizar
        if (
            result.origem_nova == origem_atual
            and result.campanha_nova == campanha_atual
        ):
            result.status = "ignorado"
            result.mensagem = "Já está correto"
            logger.info("lead_already_correct", lead_id=lead_id)
            return result

        # 4b. Pula leads com confiança baixa (sem código de rastreamento)
        #     A menos que preencher_padrao esteja ativo
        if identification.confianca == ConfidenceLevel.LOW and not preencher_padrao:
            result.status = "ignorado"
            result.mensagem = "Confiança baixa - ignorado"
            logger.info("low_confidence_skipped", lead_id=lead_id)
            return result

        # 5. Determina quais campos atualizar
        #    Se preencher_padrao, só atualiza campos que estão vazios
        update_origem = result.origem_nova
        update_campanha = result.campanha_nova
        update_ads = result.ads_novo

        if preencher_padrao:
            if origem_atual:
                update_origem = None  # Já tem valor, não sobrescrever
            if campanha_atual:
                update_campanha = None  # Já tem valor, não sobrescrever

            # Se ambos já estão preenchidos, ignorar
            if update_origem is None and update_campanha is None:
                result.status = "ignorado"
                result.mensagem = "Campos já preenchidos"
                return result

        # 6. Atualiza se não for dry-run
        if dry_run:
            result.status = "pendente"
            result.mensagem = "Dry-run: não atualizado"
            logger.info(
                "dry_run_would_update",
                lead_id=lead_id,
                origem_nova=result.origem_nome_nova,
                campanha_nova=result.campanha_nome_nova,
                codigo=result.codigo_encontrado,
            )
        else:
            success = bitrix_api.update_lead(
                lead_id=lead_id,
                origem=update_origem,
                campanha=update_campanha,
                ads=update_ads,
            )

            if success:
                result.status = "atualizado"
                result.mensagem = "Atualizado com sucesso"
                logger.info(
                    "lead_updated",
                    lead_id=lead_id,
                    origem_nova=result.origem_nome_nova,
                    campanha_nova=result.campanha_nome_nova,
                )
            else:
                result.status = "erro"
                result.mensagem = "Falha ao atualizar"
                logger.error("lead_update_failed", lead_id=lead_id)

    except Exception as e:
        result.status = "erro"
        result.mensagem = str(e)
        logger.error("lead_processing_error", lead_id=lead_id, error=str(e))

    return result


def main():
    """Função principal."""
    parser = argparse.ArgumentParser(
        description="Corrige leads não identificados ou com campanha errada"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Modo teste: não altera nada, apenas mostra o que seria feito",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Limite de leads a processar (0 = todos)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Modo verbose: mostra mais detalhes",
    )
    parser.add_argument(
        "--campanha-vazia",
        action="store_true",
        help="Busca leads com campanha vazia (não preenchida)",
    )
    parser.add_argument(
        "--campos-vazios",
        action="store_true",
        help="Busca leads com origem OU campanha vazios e preenche (inclui confiança baixa)",
    )
    parser.add_argument(
        "--data-inicio",
        default=None,
        help="Data início do filtro (YYYY-MM-DD). Padrão: início do ano",
    )
    parser.add_argument(
        "--data-fim",
        default=None,
        help="Data fim do filtro (YYYY-MM-DD). Padrão: fim do ano",
    )

    args = parser.parse_args()

    print("\n" + "=" * 60)
    print("LEAD FIXER - Correção de Leads Não Identificados")
    print("=" * 60)

    if args.dry_run:
        print("\n⚠️  MODO DRY-RUN: Nenhuma alteração será feita")

    if args.campos_vazios:
        print("🔍 Buscando leads com ORIGEM ou CAMPANHA VAZIOS (não preenchidos)")
        print("   ℹ️  Leads sem código serão preenchidos com valores padrão\n")
    elif args.campanha_vazia:
        print("🔍 Buscando leads com CAMPANHA VAZIA (não preenchida)\n")
    else:
        print()

    # Inicializa serviços
    logger.info("initializing_services")
    bitrix_api = BitrixAPI()
    keyword_service = KeywordService(mapping_file=settings.campanhas_path)
    report = ReportGenerator()

    # Busca leads para corrigir
    logger.info("fetching_leads_to_fix")

    if args.campos_vazios:
        data_inicio = args.data_inicio or "2026-01-01"
        data_fim = args.data_fim or "2026-12-31"
        print(f"📅 Período: {data_inicio} a {data_fim}\n")
        leads = bitrix_api.get_leads_with_empty_fields(
            data_inicio=data_inicio,
            data_fim=data_fim,
        )
    else:
        leads = bitrix_api.get_leads_to_fix(
            origem_nao_identificado=settings.filter_origem_nao_identificado,
            campanha_orelha_rasgada=settings.filter_campanha_orelha_rasgada,
            campanha_vazia=args.campanha_vazia,
        )

    if not leads:
        print("\n✅ Nenhum lead encontrado para corrigir!\n")
        return

    print(f"\n📋 Encontrados {len(leads)} leads para processar")

    if args.limit > 0:
        leads = leads[: args.limit]
        print(f"   (limitado a {args.limit} leads)")

    print()

    # Processa cada lead (via API, sem Playwright!)
    for i, lead in enumerate(leads, 1):
        print(f"[{i}/{len(leads)}] Processando lead {lead.id}: {lead.nome}")

        result = process_lead(
            lead_id=lead.id,
            nome=lead.nome,
            origem_atual=lead.origem_atual,
            campanha_atual=lead.campanha_atual,
            keyword_service=keyword_service,
            bitrix_api=bitrix_api,
            dry_run=args.dry_run,
            preencher_padrao=args.campos_vazios,
        )

        report.add_result(result)

        # Mostra resultado
        status_icon = {
            "atualizado": "✅",
            "pendente": "🔄",
            "ignorado": "⏭️",
            "erro": "❌",
        }.get(result.status, "❓")

        print(f"    {status_icon} {result.status}: {result.mensagem}")
        if result.codigo_encontrado:
            print(f"       Código: [{result.codigo_encontrado}]")
        if result.origem_nome_nova:
            print(f"       Origem: {result.origem_nome_nova}")
        print()

    # Salva relatório
    report_path = report.save()
    print(f"\n📄 Relatório salvo em: {report_path}")

    # Mostra resumo
    report.print_summary()

    # Fecha API
    bitrix_api.close()


if __name__ == "__main__":
    main()
