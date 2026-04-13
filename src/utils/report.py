"""
Gerador de relatórios CSV.
"""

import csv
from datetime import datetime
from pathlib import Path

import structlog

from src.config import get_settings
from src.models.schemas import LeadFixResult

logger = structlog.get_logger()
settings = get_settings()


class ReportGenerator:
    """Gera relatórios CSV das correções de leads."""

    def __init__(self, output_dir: str | Path | None = None):
        self.output_dir = Path(output_dir or settings.reports_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.results: list[LeadFixResult] = []

    def add_result(self, result: LeadFixResult) -> None:
        """Adiciona resultado ao relatório."""
        self.results.append(result)

    def add_results(self, results: list[LeadFixResult]) -> None:
        """Adiciona múltiplos resultados ao relatório."""
        self.results.extend(results)

    def save(self, filename: str | None = None) -> Path:
        """
        Salva relatório em CSV.

        Args:
            filename: Nome do arquivo (opcional, gera automaticamente)

        Returns:
            Caminho do arquivo salvo
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"lead_fixes_{timestamp}.csv"

        filepath = self.output_dir / filename

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "lead_id",
                    "nome",
                    "origem_anterior",
                    "origem_nova",
                    "origem_nome_nova",
                    "campanha_anterior",
                    "campanha_nova",
                    "campanha_nome_nova",
                    "ads_novo",
                    "codigo_encontrado",
                    "confianca",
                    "status",
                    "mensagem",
                ],
            )
            writer.writeheader()

            for result in self.results:
                writer.writerow(result.model_dump())

        logger.info("report_saved", path=str(filepath), count=len(self.results))
        return filepath

    def get_summary(self) -> dict:
        """Retorna resumo das correções."""
        total = len(self.results)
        atualizados = sum(1 for r in self.results if r.status == "atualizado")
        erros = sum(1 for r in self.results if r.status == "erro")
        ignorados = sum(1 for r in self.results if r.status == "ignorado")
        pendentes = sum(1 for r in self.results if r.status == "pendente")

        return {
            "total": total,
            "atualizados": atualizados,
            "erros": erros,
            "ignorados": ignorados,
            "pendentes": pendentes,
        }

    def print_summary(self) -> None:
        """Imprime resumo no console."""
        summary = self.get_summary()
        print("\n" + "=" * 50)
        print("RESUMO DA EXECUÇÃO")
        print("=" * 50)
        print(f"Total de leads processados: {summary['total']}")
        print(f"  - Atualizados: {summary['atualizados']}")
        print(f"  - Erros: {summary['erros']}")
        print(f"  - Ignorados: {summary['ignorados']}")
        print(f"  - Pendentes: {summary['pendentes']}")
        print("=" * 50 + "\n")

    def clear(self) -> None:
        """Limpa resultados."""
        self.results = []
