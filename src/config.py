"""
Configurações da aplicação usando Pydantic Settings.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações centralizadas da aplicação."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Credenciais Bitrix24
    bitrix_email: str = Field(default="")
    bitrix_password: str = Field(default="")

    # Webhook API REST
    bitrix_webhook_url: str = Field(
        default="https://crepaldi.bitrix24.com.br/rest/126490/7ckld4dli6jds9b2/"
    )

    # Caminho para arquivo de campanhas
    campanhas_file: str = Field(
        default="../chatbot identificador de lead/docs/CAMPANHAS.md"
    )

    # Campos customizados Bitrix - Lead
    bitrix_field_origem: str = Field(default="UF_CRM_1692640693814")
    bitrix_field_campanha: str = Field(default="UF_CRM_1729176132205")
    bitrix_field_ads: str = Field(default="UF_CRM_1732313201238")

    # Filtros de busca
    filter_origem_nao_identificado: int = Field(default=634)
    filter_campanha_orelha_rasgada: int = Field(default=8206)

    # Configurações Playwright
    headless: bool = Field(default=False)
    slow_mo: int = Field(default=100)

    # Diretórios
    reports_dir: str = Field(default="reports")
    session_dir: str = Field(default=".session")

    @property
    def campanhas_path(self) -> Path:
        """Retorna o caminho absoluto do arquivo de campanhas."""
        path = Path(self.campanhas_file)
        if not path.is_absolute():
            path = Path(__file__).parent.parent / path
        return path.resolve()


@lru_cache
def get_settings() -> Settings:
    """Retorna instância singleton das configurações."""
    return Settings()
