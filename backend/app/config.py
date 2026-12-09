from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Lê as variáveis de ambiente (docker-compose injeta o .env)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Banco (no Docker, o docker-compose sobrescreve com host "postgres")
    database_url: str = "postgresql+asyncpg://sgv:sgv@localhost:5432/sgv"

    # Evolution API
    evolution_url: str = "http://localhost:8080"
    evolution_api_key: str = ""
    evolution_instance: str = "sgv"

    # Telegram Bot (HortiReg / @HortRegBot)
    telegram_bot_token: str = ""
    telegram_webhook_secret: str = ""
    telegram_webhook_url: str = ""
    telegram_polling: bool = False
    telegram_api_url: str = "https://api.telegram.org"

    # Monitoramento e alertas de disponibilidade (RK-06 / DA-DISP-I3-02)
    telegram_monitor_ativo: bool = False
    telegram_health_intervalo_segundos: int = 60
    telegram_health_limiar_falhas: int = 3
    alerta_cooldown_segundos: int = 900
    alerta_webhook_url: str = ""
    alerta_telegram_chat_ids: str = ""
    heartbeat_url: str = ""

    # Gemini
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # Pedido por áudio (US-06): limite de duração, tamanho do arquivo e espera pela IA
    audio_max_segundos: int = 60
    audio_max_bytes: int = 5_000_000
    audio_timeout_segundos: float = 45
    # Pedido por texto (RK-03): espera máxima pela IA antes de avisar o cliente
    ia_texto_timeout_segundos: float = 30

    # Token do webhook (SCRUM: segurança). Vazio = webhook aberto; defina em qualquer ambiente exposto.
    webhook_token: str = ""

    # Admins (lista separada por vírgula)
    admin_numbers: str = ""

    # Painel: sessão do administrador
    jwt_secret: str
    admin_login: str = ""
    admin_password: str = ""
    session_minutes: int = 30
    lockout_attempts: int = 5
    lockout_minutes: int = 15

    # Pedido não confirmado expira depois deste prazo (US-10)
    pedido_expira_minutos: int = 30

    @property
    def admin_list(self) -> list[str]:
        return [n.strip() for n in self.admin_numbers.split(",") if n.strip()]

    @property
    def alerta_telegram_chats(self) -> list[str]:
        return [c.strip() for c in self.alerta_telegram_chat_ids.split(",") if c.strip()]


settings = Settings()
