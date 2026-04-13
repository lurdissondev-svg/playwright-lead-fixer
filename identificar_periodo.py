"""
Identifica leads sem origem em um período específico.

Diferente de `src/main.py --campos-vazios`, esse script:
1. Busca TODOS os leads do período (sem filtro por campo vazio do Bitrix)
2. Filtra localmente quem está com origem/campanha vazia
3. Roda a mesma lógica de identificação (KeywordService) em cada um

O filtro nativo do Bitrix `{origem: False}` combinado com filtro de data
ignora muitos leads sem origem — por isso precisamos dessa varredura local.

Uso:
    python identificar_periodo.py --dry-run
    python identificar_periodo.py --dry-run --data-inicio 2026-04-07 --data-fim 2026-04-09
    python identificar_periodo.py  # aplica as alterações (sem --dry-run)
"""

import argparse
import sys
from pathlib import Path

import structlog

sys.path.insert(0, str(Path(__file__).parent))

from src.config import get_settings
from src.main import process_lead
from src.services.bitrix_api import BitrixAPI
from src.services.keyword_service import KeywordService
from src.utils.report import ReportGenerator

structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(20),  # INFO+
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)

settings = get_settings()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Identifica leads sem origem no período via varredura local",
    )
    parser.add_argument("--data-inicio", default="2026-04-07")
    parser.add_argument("--data-fim", default="2026-04-09")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Não altera nada, apenas mostra o que seria feito",
    )
    parser.add_argument("--limit", type=int, default=0, help="Limite de leads")
    args = parser.parse_args()

    data_inicio = f"{args.data_inicio}T00:00:00"
    data_fim = f"{args.data_fim}T23:59:59"

    print("\n" + "=" * 70)
    print("IDENTIFICAÇÃO DE LEADS SEM ORIGEM NO PERÍODO")
    print("=" * 70)
    print(f"Período: {args.data_inicio} a {args.data_fim}")
    if args.dry_run:
        print("⚠️  MODO DRY-RUN: Nenhuma alteração será feita")
    print()

    bitrix_api = BitrixAPI()
    keyword_service = KeywordService(mapping_file=settings.campanhas_path)
    report = ReportGenerator()

    try:
        # 1. Busca TODOS os leads do período
        todos = bitrix_api._fetch_leads_by_filter(
            {
                ">=DATE_CREATE": data_inicio,
                "<=DATE_CREATE": data_fim,
            }
        )

        # 2. Filtra localmente leads com origem OU campanha vazia
        sem_origem_ou_campanha = [
            lead for lead in todos
            if not lead.origem_atual or not lead.campanha_atual
        ]

        print(f"📊 Total de leads no período: {len(todos)}")
        print(f"❌ Leads com origem/campanha vazia: {len(sem_origem_ou_campanha)}")
        print()

        if args.limit > 0:
            sem_origem_ou_campanha = sem_origem_ou_campanha[: args.limit]
            print(f"   (limitado a {args.limit} leads)\n")

        if not sem_origem_ou_campanha:
            print("✅ Nenhum lead para identificar.\n")
            return

        # 3. Processa cada lead usando a mesma lógica do main.py
        for i, lead in enumerate(sem_origem_ou_campanha, 1):
            print(f"[{i}/{len(sem_origem_ou_campanha)}] Lead {lead.id}: {lead.nome}")

            result = process_lead(
                lead_id=lead.id,
                nome=lead.nome,
                origem_atual=lead.origem_atual,
                campanha_atual=lead.campanha_atual,
                keyword_service=keyword_service,
                bitrix_api=bitrix_api,
                dry_run=args.dry_run,
                preencher_padrao=True,  # Preenche com padrões se não achar código
            )

            report.add_result(result)

            status_icon = {
                "atualizado": "✅",
                "pendente": "🔄",
                "ignorado": "⏭️ ",
                "erro": "❌",
            }.get(result.status, "❓")

            print(f"    {status_icon} {result.status}: {result.mensagem}")
            if result.codigo_encontrado:
                print(f"       Código: [{result.codigo_encontrado}]")
            if result.origem_nome_nova:
                print(f"       Origem: {result.origem_nome_nova}")
            if result.campanha_nome_nova:
                print(f"       Campanha: {result.campanha_nome_nova}")
            if result.confianca:
                print(f"       Confiança: {result.confianca}")
            print()

    finally:
        bitrix_api.close()

    report_path = report.save()
    print(f"\n📄 Relatório salvo em: {report_path}")
    report.print_summary()


if __name__ == "__main__":
    main()
