import { type FormEvent, useEffect, useState } from "react";
import { ApiError, historicoPedidos, type FiltrosHistorico, type PedidoDoDia, type StatusPedido } from "./api";

type Props = { token: string; onExpirada: () => void };

const SEM_FILTRO: FiltrosHistorico = { de: "", ate: "", cliente: "", status: "" };

const brl = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const num = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 3 });
const quando = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" });

const STATUS: Record<StatusPedido, string> = {
  AGUARDANDO_CONFIRMACAO: "Aguardando",
  CONFIRMADO: "Confirmado",
  CARREGADO_NO_TURNO: "Carregado no turno",
  SAIU_PARA_ENTREGA: "Saiu para entrega",
  CANCELADO: "Cancelado",
  ENTREGUE: "Entregue",
  EXPIRADO: "Expirado",
};

export default function Historico({ token, onExpirada }: Props) {
  const [campos, setCampos] = useState(SEM_FILTRO);
  const [aplicados, setAplicados] = useState(SEM_FILTRO);
  const [pedidos, setPedidos] = useState<PedidoDoDia[] | null>(null);
  const [erro, setErro] = useState("");

  useEffect(() => {
    // Resposta de um filtro antigo que chega atrasada é ignorada
    let atual = true;
    setPedidos(null);
    setErro("");
    historicoPedidos(token, aplicados)
      .then((p) => atual && setPedidos(p))
      .catch((e: unknown) => {
        if (!atual) return;
        if (e instanceof ApiError && e.status === 401) onExpirada();
        else setErro((e as Error).message);
      });
    return () => {
      atual = false;
    };
  }, [token, onExpirada, aplicados]);

  const mudar = (campo: keyof FiltrosHistorico) => (valor: string) => setCampos((c) => ({ ...c, [campo]: valor }));

  function filtrar(e: FormEvent) {
    e.preventDefault();
    setAplicados({ ...campos });
  }

  function limpar() {
    setCampos(SEM_FILTRO);
    setAplicados({ ...SEM_FILTRO });
  }

  return (
    <section aria-labelledby="titulo-historico">
      <div className="cabecalho">
        <h1 id="titulo-historico">Histórico de pedidos</h1>
      </div>

      <form className="filtros" onSubmit={filtrar}>
        <div className="campo">
          <label htmlFor="h-de">De</label>
          <input id="h-de" type="date" value={campos.de} onChange={(e) => mudar("de")(e.target.value)} />
        </div>
        <div className="campo">
          <label htmlFor="h-ate">Até</label>
          <input id="h-ate" type="date" value={campos.ate} onChange={(e) => mudar("ate")(e.target.value)} />
        </div>
        <div className="campo">
          <label htmlFor="h-cliente">Cliente (nome ou telefone)</label>
          <input
            id="h-cliente"
            maxLength={120}
            value={campos.cliente}
            onChange={(e) => mudar("cliente")(e.target.value)}
          />
        </div>
        <div className="campo">
          <label htmlFor="h-status">Status</label>
          <select id="h-status" value={campos.status} onChange={(e) => mudar("status")(e.target.value)}>
            <option value="">Todos</option>
            {Object.entries(STATUS).map(([valor, rotulo]) => (
              <option key={valor} value={valor}>
                {rotulo}
              </option>
            ))}
          </select>
        </div>
        <button type="submit" className="botao botao-primario">
          Filtrar
        </button>
        <button type="button" className="botao botao-fantasma" onClick={limpar}>
          Limpar filtros
        </button>
      </form>

      {erro && (
        <div className="nota nota-erro" role="alert">
          <p>{erro}</p>
        </div>
      )}

      {pedidos === null && !erro && <p className="dica">Carregando…</p>}

      {pedidos?.length === 0 && (
        <p className="estado" data-cy="historico-vazio">
          Nenhum pedido encontrado
        </p>
      )}

      {pedidos && pedidos.length > 0 && (
        <ul className="lista">
          {pedidos.map((p) => (
            <li key={p.id} className="pedido pedido-dia" data-cy="pedido-historico">
              <div className="pedido-info">
                <p className="pedido-cliente">
                  {p.cliente} <span className="pedido-id">#{p.id}</span>
                </p>
                <p className="pedido-itens">
                  {p.itens.map((i) => `${num.format(i.quantidade)} ${i.unidade} de ${i.nome}`).join(", ")}
                </p>
                <p className="pedido-obs">{p.endereco ?? "Endereço não informado"}</p>
              </div>
              <div className="pedido-meta">
                <span
                  className={`selo selo-${p.status === "AGUARDANDO_CONFIRMACAO" ? "aguardando_confirmacao" : p.status.toLowerCase()}`}
                >
                  {STATUS[p.status]}
                </span>
                <span className="pedido-total">{brl.format(p.valor)}</span>
                <span className="pedido-hora">{quando.format(new Date(p.criado_em))}</span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
