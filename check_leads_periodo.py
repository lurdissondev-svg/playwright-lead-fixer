"""
Verifica leads com origem "Não identificado" em um período específico.

Uso:
    python check_leads_periodo.py
    python check_leads_periodo.py --data-inicio 2026-04-07 --data-fim 2026-04-09
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.config import get_settings
from src.services.bitrix_api import BitrixAPI

settings = get_settings()

ORIGEM_NAO_IDENTIFICADO = settings.filter_origem_nao_identificado  # 634


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Lista leads com origem 'Não identificado' em um período",
    )
    parser.add_argument("--data-inicio", default="2026-04-07")
    parser.add_argument("--data-fim", default="2026-04-09")
    parser.add_argument(
        "--todos",
        action="store_true",
        help="Lista todos os leads do período (não apenas não identificados)",
    )
    args = parser.parse_args()

    # Inclui o dia final inteiro (até 23:59:59)
    data_inicio = f"{args.data_inicio}T00:00:00"
    data_fim = f"{args.data_fim}T23:59:59"

    print("\n" + "=" * 80)
    print("LEADS NÃO IDENTIFICADOS - Verificação de Período")
    print("=" * 80)
    print(f"Período: {args.data_inicio} a {args.data_fim}")
    print(f"Origem 'Não identificado' = ID {ORIGEM_NAO_IDENTIFICADO}")
    print()

    api = BitrixAPI()
    try:
        # Busca TODOS os leads do período
        todos = api._fetch_leads_by_filter(
            {
                ">=DATE_CREATE": data_inicio,
                "<=DATE_CREATE": data_fim,
            }
        )

        # Filtra apenas os não identificados
        nao_identificados = [
            l for l in todos
            if l.origem_atual is not None
            and int(l.origem_atual) == ORIGEM_NAO_IDENTIFICADO
        ]

        # Também considera origem vazia/nula como "não identificado"
        sem_origem = [l for l in todos if not l.origem_atual]
    finally:
        api.close()

    print(f"📊 Total de leads no período: {len(todos)}")
    print(f"❌ Com origem 'Não identificado' (ID {ORIGEM_NAO_IDENTIFICADO}): "
          f"{len(nao_identificados)}")
    print(f"⚠️  Com origem vazia/nula: {len(sem_origem)}")
    print()

    # Distribuição de origens
    origens = Counter(str(l.origem_atual or "VAZIO") for l in todos)
    print("Distribuição de origens no período:")
    for origem_id, count in origens.most_common():
        marcador = "  ❌" if origem_id == str(ORIGEM_NAO_IDENTIFICADO) else "   "
        print(f"{marcador} Origem {origem_id}: {count} leads")
    print()

    if args.todos:
        leads_para_mostrar = todos
        titulo = f"Todos os {len(todos)} leads do período"
    else:
        # Mostra não identificados + sem origem
        ids_nao_id = {l.id for l in nao_identificados}
        leads_para_mostrar = nao_identificados + [
            l for l in sem_origem if l.id not in ids_nao_id
        ]
        titulo = f"{len(leads_para_mostrar)} leads NÃO IDENTIFICADOS (origem 634 ou vazia)"

    if not leads_para_mostrar:
        print("✅ Nenhum lead para listar.\n")
        return

    print(f"📋 {titulo}:\n")
    print(f"{'ID':<10} {'Data Criação':<22} {'Origem':<10} {'Campanha':<12} {'Nome'}")
    print("-" * 100)
    for lead in sorted(leads_para_mostrar, key=lambda l: l.data_criacao or ""):
        print(
            f"{lead.id:<10} "
            f"{(lead.data_criacao or '')[:19]:<22} "
            f"{str(lead.origem_atual or '-'):<10} "
            f"{str(lead.campanha_atual or '-'):<12} "
            f"{lead.nome or ''}"
        )
    print()


if __name__ == "__main__":
    main()
