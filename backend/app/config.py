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
    telegram_bot_name: str = "HortiReg"
    telegram_bot_username: str = "HortRegBot"
    telegram_webhook_secret: str = ""
    telegram_webhook_url: str = ""
    telegram_polling: bool = False
    telegram_estado_timeout_segundos: int = 300
    telegram_api_url: str = "https://api.telegram.org"

    # Gemini
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_fallback_model: str = "gemini-3.8-flash"

    # Pedido por áudio (US-06): limite de duração, tamanho do arquivo e espera pela IA
    audio_max_segundos: int = 60
    audio_max_bytes: int = 5_000_000
    audio_timeout_segundos: float = 45
    # Pedido por texto (RK-03): espera máxima pela IA antes de avisar o cliente
    ia_texto_timeout_segundos: float = 30
    # Controle de concorrência nas chamadas à LLM no pico pré-feira (DA-DISP-I1-02 / RK-04)
    llm_max_concorrencia: int = 5

    # Versão em execução (o deploy define APP_VERSAO com a tag da imagem)
    app_versao: str = "dev"

    # Fuso da feira em horas a partir do UTC (Campina Grande: -3). Define o "hoje" dos pedidos do dia (US-12)
    fuso_horario_utc: int = -3

    # Fila de retentativa (RK-03 / DA-CONF-I3-01): a espera dobra a cada falha até o teto; vencido o prazo, desiste
    fila_espera_inicial_segundos: float = 15
    fila_espera_maxima_segundos: float = 300
    fila_prazo_minutos: int = 60  # cobre 30 min de IA fora do ar mais o reprocessamento
    fila_intervalo_segundos: float = 10
    # Reserva da mensagem enquanto alguém a processa (evita dois processamentos simultâneos)
    fila_reserva_segundos: float = 120

    # Geocodificação dos endereços (US-17): Nominatim/OpenStreetMap, 1 req/s e User-Agent obrigatórios
    geocoder_ativo: bool = True
    geocoder_url: str = "https://nominatim.openstreetmap.org"
    geocoder_user_agent: str = "HortiReg/2.0 (trabalho academico UEPB)"
    geocoder_cidade_padrao: str = "Campina Grande, PB"
    geocoder_timeout_segundos: float = 10
    geocoder_ambiguo_km: float = 1.0  # resultados mais distantes que isso entre si = endereço ambíguo

    # Monitor das sessões (DA-DISP-I3-02): detecção em até 2 min e alerta em até 5 min após a queda
    monitor_intervalo_segundos: float = 30
    monitor_alerta_segundos: float = 210  # somado ao intervalo e à atualização do painel, fica abaixo de 5 min
    monitor_reiniciar_segundos: float = 90  # tempo preso em "connecting" antes de reiniciar a instância

    # Resposta ao cliente que falha ao sair (RK-09): total de tentativas e espera (cresce a cada uma)
    envio_tentativas: int = 3
    envio_espera_segundos: float = 1

    # Aviso de status ao cliente (US-15): reenvios após o primeiro envio e espera antes de cada um (dobra a cada falha).
    # 1 + 2 + 4 min cobrem a reconexão automática do canal (DA-DISP-I3-02)
    notificacao_reenvios: int = 3
    notificacao_espera_segundos: float = 60

    # Token do webhook (SCRUM: segurança). Vazio = webhook aberto; defina em qualquer ambiente exposto.
    webhook_token: str = ""

    # Admins (lista separada por vírgula)
    admin_numbers: str = ""
    # chat_id do Telegram dos administradores (lista separada por vírgula), para o catálogo por mensagem (US-18)
    telegram_admin_ids: str = ""
    # Envio automático diário do relatório de separação aos admins, "HH:MM" no fuso do painel; vazio = desligado
    relatorio_diario_hora: str = ""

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
    def telegram_admin_list(self) -> list[str]:
        return [n.strip() for n in self.telegram_admin_ids.split(",") if n.strip()]


settings = Settings()
