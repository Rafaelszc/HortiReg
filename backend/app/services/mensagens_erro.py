"""Mensagens das situações de erro que não pertencem a um fluxo específico (RK-09 / DA-USAB-I3-03).

As mensagens de cada fluxo ficam junto dele (routers/webhook.py e services/telegram_bot.py). O catálogo completo,
com o teste de cada situação, está em docs/qa/mensagens-de-erro.md.
"""

MSG_TIPO_NAO_SUPORTADO = (
    "Ainda não consigo ler esse tipo de mensagem. Pode escrever o pedido ou mandar um áudio? 🙏\n"
    'Exemplo: "quero 2 kg de tomate e 1 caixa de banana".'
)
MSG_ERRO_INESPERADO = "Tive um problema ao tratar sua mensagem. Pode mandar de novo daqui a pouco? 🙏"

# Tipos que o cliente envia esperando resposta. Reações, edições e avisos do app ficam sem resposta de propósito.
TIPOS_NAO_SUPORTADOS_WHATSAPP = frozenset(
    {"imageMessage", "videoMessage", "documentMessage", "stickerMessage", "locationMessage", "contactMessage"}
)
TIPOS_NAO_SUPORTADOS_TELEGRAM = frozenset(
    {"photo", "video", "video_note", "document", "sticker", "location", "contact", "animation"}
)
