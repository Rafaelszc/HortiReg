import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class StatusPedido(str, enum.Enum):
    AGUARDANDO_CONFIRMACAO = "AGUARDANDO_CONFIRMACAO"
    CONFIRMADO = "CONFIRMADO"
    CARREGADO_NO_TURNO = "CARREGADO_NO_TURNO"
    SAIU_PARA_ENTREGA = "SAIU_PARA_ENTREGA"
    CANCELADO = "CANCELADO"
    ENTREGUE = "ENTREGUE"
    EXPIRADO = "EXPIRADO"


class TurnoEntrega(str, enum.Enum):
    MANHA = "MANHA"
    TARDE = "TARDE"


class Admin(Base):
    __tablename__ = "admins"

    id: Mapped[int] = mapped_column(primary_key=True)
    login: Mapped[str] = mapped_column(String(80), unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    tentativas_falhas: Mapped[int] = mapped_column(default=0)
    bloqueado_ate: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Cliente(Base):
    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(primary_key=True)
    telefone: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    nome: Mapped[str | None] = mapped_column(String(120))
    endereco: Mapped[str | None] = mapped_column(String(255))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    pedidos: Mapped[list["Pedido"]] = relationship(back_populates="cliente")


class RascunhoEndereco(Base):
    """Endereço recebido em partes (US-11). Apagado quando completa; só então vai para Cliente.endereco."""

    __tablename__ = "rascunhos_endereco"

    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), primary_key=True)
    rua: Mapped[str | None] = mapped_column(String(120))
    numero: Mapped[str | None] = mapped_column(String(20))
    bairro: Mapped[str | None] = mapped_column(String(60))
    cidade: Mapped[str | None] = mapped_column(String(40))


class Produto(Base):
    __tablename__ = "produtos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), unique=True)
    unidade: Mapped[str] = mapped_column(String(20), default="kg")  # kg, un, maço, caixa...
    preco: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    ativo: Mapped[bool] = mapped_column(default=True)


class AlteracaoCatalogo(Base):
    """Alteração de catálogo pedida por mensagem, aguardando o "sim" do admin (US-18). No máximo uma por autor."""

    __tablename__ = "alteracoes_catalogo"

    autor: Mapped[str] = mapped_column(String(32), primary_key=True)  # telefone ou "tg:<chat_id>"
    acao: Mapped[str] = mapped_column(String(20))
    produto_id: Mapped[int | None] = mapped_column(ForeignKey("produtos.id"))
    nome: Mapped[str] = mapped_column(String(120))
    unidade: Mapped[str] = mapped_column(String(20))
    preco: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    descricao: Mapped[str] = mapped_column(String(300))  # repetida ao admin antes e depois de aplicar
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Pedido(Base):
    __tablename__ = "pedidos"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"))
    status: Mapped[StatusPedido] = mapped_column(
        Enum(StatusPedido), default=StatusPedido.AGUARDANDO_CONFIRMACAO
    )
    observacao: Mapped[str | None] = mapped_column(String(500))
    # Cópia do endereço do cliente no momento da confirmação: trocar o endereço depois não muda o pedido
    endereco: Mapped[str | None] = mapped_column(String(255))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Preenchido quando um pedido confirmado volta a ficar pendente: o prazo de expiração recomeça daqui
    pendente_desde: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Turno de entrega escolhido pelo feirante ao carregar o veículo (US-16): MANHA | TARDE
    turno: Mapped[str | None] = mapped_column(String(20))
    # Mensagem da fila que gerou o pedido: única, para que reprocessá-la não crie outro (BUG-06)
    mensagem_id: Mapped[str | None] = mapped_column(String(128), unique=True, index=True)

    cliente: Mapped[Cliente] = relationship(back_populates="pedidos")
    itens: Mapped[list["ItemPedido"]] = relationship(
        back_populates="pedido", cascade="all, delete-orphan", lazy="selectin"
    )


class ItemPedido(Base):
    __tablename__ = "itens_pedido"

    id: Mapped[int] = mapped_column(primary_key=True)
    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedidos.id"))
    produto_id: Mapped[int | None] = mapped_column(ForeignKey("produtos.id"))
    nome: Mapped[str] = mapped_column(String(120))  # como o cliente falou / normalizado pela LLM
    quantidade: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    unidade: Mapped[str] = mapped_column(String(20), default="un")
    # Preço do catálogo no momento do pedido; None quando o item não casou com um produto.
    preco_unitario: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    pedido: Mapped[Pedido] = relationship(back_populates="itens")


class SituacaoNotificacao(str, enum.Enum):
    PENDENTE = "PENDENTE"  # ainda vai sair (primeiro envio ou reenvio)
    ENVIADA = "ENVIADA"
    FALHOU = "FALHOU"  # reenvios esgotados: o painel mostra "notificação pendente"


class Notificacao(Base):
    """Aviso de mudança de status ao cliente (US-15), gravado na mesma transação da mudança."""

    __tablename__ = "notificacoes"

    id: Mapped[int] = mapped_column(primary_key=True)
    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedidos.id"), index=True)
    status_pedido: Mapped[StatusPedido] = mapped_column(Enum(StatusPedido))
    situacao: Mapped[SituacaoNotificacao] = mapped_column(
        Enum(SituacaoNotificacao), default=SituacaoNotificacao.PENDENTE, index=True
    )
    tentativas: Mapped[int] = mapped_column(default=0)
    proxima_tentativa_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class StatusGeo(str, enum.Enum):
    OK = "OK"
    NAO_ENCONTRADO = "NAO_ENCONTRADO"
    AMBIGUO = "AMBIGUO"


class EnderecoGeo(Base):
    """Resultado da geocodificação por endereço normalizado (US-17). Também é o cache: a mesma chave não é
    consultada de novo. Tabela própria porque create_all não altera tabelas existentes."""

    __tablename__ = "enderecos_geo"

    chave: Mapped[str] = mapped_column(String(255), primary_key=True)
    status: Mapped[StatusGeo] = mapped_column(Enum(StatusGeo))
    latitude: Mapped[float | None]
    longitude: Mapped[float | None]
    consultado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class StatusMensagem(str, enum.Enum):
    PENDENTE = "PENDENTE"  # recebida, ainda sem resposta definitiva (em processamento ou aguardando retentativa)
    PROCESSADA = "PROCESSADA"
    FALHOU = "FALHOU"  # prazo da retentativa esgotado; o cliente foi avisado


class MensagemRecebida(Base):
    """Toda mensagem do WhatsApp é gravada ao chegar (RK-03). O id também barra o reenvio do mesmo evento."""

    __tablename__ = "mensagens_recebidas"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    telefone: Mapped[str] = mapped_column(String(20), index=True)
    payload: Mapped[dict] = mapped_column(JSON)  # esvaziado quando a mensagem sai da fila (LGPD, US-11)
    status: Mapped[StatusMensagem] = mapped_column(Enum(StatusMensagem), default=StatusMensagem.PENDENTE, index=True)
    tentativas: Mapped[int] = mapped_column(default=0)
    avisado: Mapped[bool] = mapped_column(default=False)  # já recebeu o "em processamento"
    proxima_tentativa_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
