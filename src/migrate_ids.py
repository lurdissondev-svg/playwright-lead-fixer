"""
Migração direta de IDs de campanha antigos para novos.

Busca leads com IDs de campanha antigos no Bitrix e atualiza para os novos IDs corretos.
Muito mais rápido que o processo padrão - não precisa ler mensagens de chat.

Uso:
    python -m src.migrate_ids --dry-run          # Modo teste
    python -m src.migrate_ids                     # Executa migração
    python -m src.migrate_ids --data-inicio 2025-06-01  # A partir de uma data
"""

import argparse
import csv
import time
from datetime import datetime
from pathlib import Path

import httpx
import structlog

from src.config import get_settings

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

# Mapeamento: ID antigo → ID novo
CAMPANHA_ID_MIGRATION = {
    7426: 7416,   # Massagem Cranio Facial
    7428: 7418,   # Massagem com Pindas
    7430: 7420,   # Massagem Relaxante
    7302: 7300,   # Day Spa de Aniversário
    7434: 7424,   # Geral
    7690: 7688,   # Face Skin Koreano
    7720: 7718,   # Chikungunya
    7348: 7346,   # Ultraforme III
    7324: 7322,   # Limpeza de Pele
    7412: 7410,   # Fotona
    7342: 7340,   # Volnewmer
    7474: 7472,   # Melasma
    7714: 7712,   # Pure Skin Ritual
    7704: 7700,   # Drenagem
    3306: 3720,   # Depilação a Laser
    8028: 8026,   # Dia dos Namorados
    7432: 7422,   # Botox
    7276: 7266,   # Blefaroplastia
    8210: 8202,   # Ácido Hialurônico
    7318: 7316,   # Soft Lift
    8216: 8208,   # Rinomodelação
    7480: 7478,   # Zfield
    7354: 7352,   # Power Shape
    7360: 7358,   # Não veio por campanha
    7366: 7364,   # Heccus
}

# Nomes para exibição
CAMPANHA_NAMES = {
    7416: "Massagem Cranio Facial",
    7418: "Massagem com Pindas",
    7420: "Massagem Relaxante",
    7300: "Day Spa de Aniversário",
    7424: "Geral",
    7688: "Face Skin Koreano",
    7718: "Chikungunya",
    7346: "Ultraforme III",
    7322: "Limpeza de Pele",
    7410: "Fotona",
    7340: "Volnewmer",
    7472: "Melasma",
    7712: "Pure Skin Ritual",
    7700: "Drenagem",
    3720: "Depilação a Laser",
    8026: "Dia dos Namorados",
    7422: "Botox",
    7266: "Blefaroplastia",
    8202: "Ácido Hialurônico",
    7316: "Soft Lift",
    8208: "Rinomodelação",
    7478: "Zfield",
    7352: "Power Shape",
    7358: "Não veio por campanha",
    7364: "Heccus",
}


def api_call(client: httpx.Client, method: str, params: dict | None = None, max_retries: int = 5) -> dict:
    """Faz chamada à API do Bitrix com retry."""
    url = f"{settings.bitrix_webhook_url.rstrip('/')}/{method}"
    for attempt in range(max_retries):
        try:
            response = client.post(url, json=params or {})
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429 and attempt < max_retries - 1:
                wait = 2 ** attempt + 1
                logger.warning("rate_limited", attempt=attempt + 1, wait=wait)
                time.sleep(wait)
                continue
            raise
    return {}


def fetch_leads_by_campanha(client: httpx.Client, campanha_id: int, data_inicio: str, data_fim: str) -> list[dict]:
    """Busca todos os leads com um determinado ID de campanha."""
    leads = []
    start = 0

    while True:
        result = api_call(
            client,
            "crm.lead.list",
            {
                "filter": {
                    settings.bitrix_field_campanha: campanha_id,
                    ">=DATE_CREATE": data_inicio,
                    "<=DATE_CREATE": data_fim,
                },
                "select": [
                    "ID",
                    "TITLE",
                    "NAME",
                    "LAST_NAME",
                    "DATE_CREATE",
                    settings.bitrix_field_origem,
                    settings.bitrix_field_campanha,
                ],
                "start": start,
            },
        )

        items = result.get("result", [])
        if not items:
            break

        for item in items:
            nome = item.get("TITLE") or f"{item.get('NAME', '')} {item.get('LAST_NAME', '')}".strip()
            leads.append({
                "id": int(item["ID"]),
                "nome": nome or f"Lead {item['ID']}",
                "campanha_atual": item.get(settings.bitrix_field_campanha),
                "data_criacao": item.get("DATE_CREATE"),
            })

        if result.get("next"):
            start = result["next"]
        else:
            break

    return leads


def main():
    parser = argparse.ArgumentParser(description="Migra IDs de campanha antigos para novos")
    parser.add_argument("--dry-run", action="store_true", help="Modo teste: não altera nada")
    parser.add_argument("--data-inicio", default="2025-01-01", help="Data início (YYYY-MM-DD)")
    parser.add_argument("--data-fim", default="2025-12-31", help="Data fim (YYYY-MM-DD)")
    args = parser.parse_args()

    print("\n" + "=" * 60)
    print("MIGRAÇÃO DE IDs DE CAMPANHA")
    print("=" * 60)

    if args.dry_run:
        print("\n⚠️  MODO DRY-RUN: Nenhuma alteração será feita")

    print(f"📅 Período: {args.data_inicio} a {args.data_fim}")
    print(f"🔄 {len(CAMPANHA_ID_MIGRATION)} IDs para migrar\n")

    client = httpx.Client(timeout=30.0)
    report_rows = []
    total_found = 0
    total_updated = 0
    total_errors = 0

    for old_id, new_id in CAMPANHA_ID_MIGRATION.items():
        nome_campanha = CAMPANHA_NAMES.get(new_id, f"ID {new_id}")
        print(f"🔍 Buscando leads com campanha {old_id} → {new_id} ({nome_campanha})...")

        leads = fetch_leads_by_campanha(client, old_id, args.data_inicio, args.data_fim)

        if not leads:
            print(f"   ✅ Nenhum lead encontrado\n")
            continue

        print(f"   📋 {len(leads)} leads encontrados")
        total_found += len(leads)

        for lead in leads:
            if args.dry_run:
                status = "pendente"
                print(f"   🔄 Lead {lead['id']}: {lead['nome']} - seria migrado")
            else:
                try:
                    result = api_call(
                        client,
                        "crm.lead.update",
                        {
                            "id": lead["id"],
                            "fields": {
                                settings.bitrix_field_campanha: new_id,
                            },
                        },
                    )
                    if result.get("result"):
                        status = "atualizado"
                        total_updated += 1
                        print(f"   ✅ Lead {lead['id']}: {lead['nome']} - migrado")
                    else:
                        status = "erro"
                        total_errors += 1
                        print(f"   ❌ Lead {lead['id']}: {lead['nome']} - falha")
                except Exception as e:
                    status = "erro"
                    total_errors += 1
                    print(f"   ❌ Lead {lead['id']}: {lead['nome']} - {e}")

            report_rows.append({
                "lead_id": lead["id"],
                "nome": lead["nome"],
                "campanha_antiga": old_id,
                "campanha_nova": new_id,
                "campanha_nome": nome_campanha,
                "status": status,
            })

        print()

    # Salva relatório CSV
    report_dir = Path(settings.reports_dir)
    report_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    mode = "dryrun" if args.dry_run else "apply"
    report_path = report_dir / f"migration_{mode}_{timestamp}.csv"

    with open(report_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["lead_id", "nome", "campanha_antiga", "campanha_nova", "campanha_nome", "status"])
        writer.writeheader()
        writer.writerows(report_rows)

    # Resumo
    print("=" * 60)
    print("RESUMO DA MIGRAÇÃO")
    print("=" * 60)
    print(f"📋 Total de leads encontrados: {total_found}")
    if not args.dry_run:
        print(f"✅ Atualizados: {total_updated}")
        print(f"❌ Erros: {total_errors}")
    else:
        print(f"🔄 Pendentes (dry-run): {total_found}")
    print(f"\n📄 Relatório salvo em: {report_path}")

    client.close()


if __name__ == "__main__":
    main()
