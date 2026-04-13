"""
Autenticação no Bitrix24 via Playwright.
Gerencia login e sessão do navegador.
"""

from pathlib import Path

import structlog
from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright

from src.config import get_settings

logger = structlog.get_logger()
settings = get_settings()

BITRIX_URL = "https://crepaldi.bitrix24.com.br"
SESSION_FILE = Path(settings.session_dir) / "bitrix_session.json"


class BitrixBrowser:
    """Gerencia navegador e autenticação no Bitrix24."""

    def __init__(self, headless: bool | None = None, slow_mo: int | None = None):
        self.headless = headless if headless is not None else settings.headless
        self.slow_mo = slow_mo if slow_mo is not None else settings.slow_mo
        self.playwright = None
        self.browser: Browser | None = None
        self.context: BrowserContext | None = None
        self.page: Page | None = None

    def start(self) -> Page:
        """Inicia navegador e retorna página autenticada."""
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(
            headless=self.headless,
            slow_mo=self.slow_mo,
        )

        # Tenta carregar sessão salva
        if SESSION_FILE.exists():
            logger.info("loading_saved_session")
            try:
                self.context = self.browser.new_context(
                    storage_state=str(SESSION_FILE)
                )
                self.page = self.context.new_page()

                # Verifica se sessão ainda é válida
                if self._is_logged_in():
                    logger.info("session_valid")
                    return self.page

                logger.info("session_expired")
                self.context.close()
            except Exception as e:
                logger.warning("failed_to_load_session", error=str(e))

        # Cria novo contexto e faz login
        self.context = self.browser.new_context()
        self.page = self.context.new_page()
        self._do_login()

        return self.page

    def _is_logged_in(self) -> bool:
        """Verifica se está logado no Bitrix."""
        try:
            self.page.goto(f"{BITRIX_URL}/crm/lead/", timeout=15000)
            self.page.wait_for_load_state("networkidle", timeout=10000)

            # Verifica se redirecionou para login
            if "/auth/" in self.page.url or "/login/" in self.page.url:
                return False

            # Verifica se tem elemento de usuário logado
            return self.page.locator(".ui-icon-set--person").count() > 0

        except Exception:
            return False

    def _do_login(self) -> None:
        """Realiza login no Bitrix24 (fluxo de duas etapas)."""
        import time

        email = settings.bitrix_email
        password = settings.bitrix_password

        if not email or not password:
            raise ValueError(
                "Credenciais não configuradas. "
                "Defina BITRIX_EMAIL e BITRIX_PASSWORD no .env"
            )

        logger.info("starting_login", email=email)

        # Acessa página de login
        self.page.goto(f"{BITRIX_URL}/auth/", timeout=60000)
        self.page.wait_for_load_state("domcontentloaded", timeout=30000)
        time.sleep(2)

        # ETAPA 1: Preenche email
        # O Bitrix24 usa um campo de texto simples para email/telefone
        email_input = self.page.locator('input[type="text"], input[type="email"]').first

        if not email_input.is_visible(timeout=5000):
            self.page.screenshot(path="login_debug.png")
            raise ValueError("Não encontrou campo de email")

        email_input.fill(email)

        # Clica em Continuar
        continuar_btn = self.page.locator('button:has-text("Continuar"), button:has-text("Continue")').first
        if continuar_btn.is_visible(timeout=3000):
            continuar_btn.click()
        else:
            # Tenta Enter
            email_input.press("Enter")

        time.sleep(2)
        self.page.wait_for_load_state("domcontentloaded", timeout=15000)

        # ETAPA 2: Preenche senha
        password_input = self.page.locator('input[type="password"]').first

        if not password_input.is_visible(timeout=10000):
            self.page.screenshot(path="login_debug_step2.png")
            raise ValueError("Não encontrou campo de senha (etapa 2)")

        password_input.fill(password)
        time.sleep(1)

        # Clica em Entrar/Login
        login_btn = self.page.locator('button:has-text("Entrar"), button:has-text("Login"), button:has-text("Sign in"), button[type="submit"]').first
        if login_btn.is_visible(timeout=3000):
            login_btn.click()
        else:
            password_input.press("Enter")

        # Aguarda navegação
        time.sleep(3)
        self.page.wait_for_load_state("domcontentloaded", timeout=30000)

        # Verifica se login foi bem-sucedido
        current_url = self.page.url
        if "/auth/" in current_url or "login" in current_url.lower():
            logger.warning("login_may_require_2fa_or_failed")
            print("\n⚠️  Complete o login manualmente no navegador (2FA ou verificação)...")
            print("   Aguardando até 2 minutos...")
            # Aguarda usuário completar manualmente
            try:
                self.page.wait_for_url(lambda url: "/auth/" not in url and "login" not in url.lower(), timeout=120000)
            except Exception:
                self.page.screenshot(path="login_failed.png")
                raise ValueError("Falha no login - verifique credenciais ou complete 2FA")

        # Salva sessão
        self._save_session()
        logger.info("login_successful")

    def _save_session(self) -> None:
        """Salva estado da sessão para reutilização."""
        SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
        self.context.storage_state(path=str(SESSION_FILE))
        logger.info("session_saved", path=str(SESSION_FILE))

    def goto_lead(self, lead_id: int) -> None:
        """Navega para página de um lead específico."""
        url = f"{BITRIX_URL}/crm/lead/details/{lead_id}/"
        self.page.goto(url)
        self.page.wait_for_load_state("networkidle")

    def close(self) -> None:
        """Fecha navegador e limpa recursos."""
        if self.context:
            self._save_session()
            self.context.close()
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *args):
        self.close()
