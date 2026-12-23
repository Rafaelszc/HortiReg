import { useCallback, useEffect, useState } from "react";
import {
  ApiError,
  carregarPedidosNoTurno,
  listarPedidosDoDia,
  type PedidoDoDia,
  type TurnoEntrega,
} from "./api";

type Props = { token: string; onExpirada: () => void };

const brl = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const num = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 3 });
const hora = new Intl.DateTimeFormat("pt-BR", { hour: "2-digit", minute: "2-digit" });

const STATUS: Record<string, string> = {
  AGUARDANDO_CONFIRMACAO: "Aguardando",
  CONFIRMADO: "Confirmado",
  CARREGADO_NO_TURNO: "Carregado no turno",
  SAIU_PARA_ENTREGA: "Saiu para entrega",
  CANCELADO: "Cancelado",
  ENTREGUE: "Entregue",
  EXPIRADO: "Expirado",
};

const TURNO_LABEL: Record<TurnoEntrega, string> = {
  MANHA: "Manhã",
  TARDE: "Tarde",
};

function podeSelecionar(p: PedidoDoDia): boolean {
  return p.status === "CONFIRMADO" && p.endereco_status === "PRONTO_PARA_ROTA";
}

export default function PedidosDoDia({ token, onExpirada }: Props) {
  const [pedidos, setPedidos] = useState<PedidoDoDia[] | null>(null);
  const [erro, setErro] = useState("");
  const [aviso, setAviso] = useState("");
  const [selecionados, setSelecionados] = useState<number[]>([]);
  const [turno, setTurno] = useState<TurnoEntrega>("MANHA");
  const [salvando, setSalvando] = useState(false);

  const carregar = useCallback(() => {
    return listarPedidosDoDia(token)
      .then((lista) => {
        setPedidos(lista);
        setSelecionados((atuais) => atuais.filter((id) => lista.some((p) => p.id === id && podeSelecionar(p))));
      })
      .catch((e: unknown) => {
        if (e instanceof ApiError && e.status === 401) onExpirada();
        else setErro((e as Error).message);
      });
  }, [token, onExpirada]);

  useEffect(() => {
    void carregar();
  }, [carregar]);

  function alternar(id: number) {
    setSelecionados((atuais) => (atuais.includes(id) ? atuais.filter((x) => x !== id) : [...atuais, id]));
  }

  async function carregarNoTurno() {
    if (selecionados.length === 0) return;
    setSalvando(true);
    setErro("");
    setAviso("");
    try {
      const atualizados = await carregarPedidosNoTurno(token, selecionados, turno);
      setSelecionados([]);
      setAviso(
        `${atualizados.length} ${atualizados.length === 1 ? "pedido carregado" : "pedidos carregados"} no turno da ${TURNO_LABEL[turno].toLowerCase()}.`,
      );
      await carregar();
    } catch (e: unknown) {
      if (e instanceof ApiError && e.status === 401) onExpirada();
      else setErro((e as Error).message);
    } finally {
      setSalvando(false);
    }
  }

  const total = pedidos?.reduce((s, p) => s + p.valor, 0) ?? 0;
  const temConfirmados = pedidos?.some((p) => p.status === "CONFIRMADO") ?? false;

  return (
    <section aria-labelledby="titulo-pedidos">
      <div className="cabecalho">
        <h1 id="titulo-pedidos">Pedidos do dia</h1>
        {pedidos && pedidos.length > 0 && (
          <p className="subtitulo" data-cy="resumo-dia">
            {pedidos.length} {pedidos.length === 1 ? "pedido confirmado" : "pedidos confirmados"} · {brl.format(total)}
          </p>
        )}
      </div>

      {erro && (
        <div className="nota nota-erro" role="alert" data-cy="erro-turno">
          <p>{erro}</p>
        </div>
      )}

      {aviso && (
        <div className="nota" role="status" data-cy="aviso-turno">
          <p>{aviso}</p>
        </div>
      )}

      {temConfirmados && (
        <div className="barra-turno" data-cy="barra-turno">
          <label htmlFor="select-turno">Turno de entrega</label>
          <select
            id="select-turno"
            data-cy="select-turno"
            value={turno}
            onChange={(e) => setTurno(e.target.value as TurnoEntrega)}
            disabled={salvando}
          >
            <option value="MANHA">Manhã</option>
            <option value="TARDE">Tarde</option>
          </select>
          <button
            type="button"
            className="botao botao-primario"
            data-cy="carregar-turno"
            disabled={selecionados.length === 0 || salvando}
            onClick={() => void carregarNoTurno()}
          >
            {salvando
              ? "Carregando…"
              : selecionados.length > 0
                ? `Carregar no turno (${selecionados.length})`
                : "Carregar no turno"}
          </button>
        </div>
      )}

      {pedidos === null && !erro && <p className="dica">Carregando…</p>}

      {pedidos?.length === 0 && (
        <p className="estado" data-cy="sem-pedidos">
          Nenhum pedido confirmado hoje
        </p>
      )}

      {pedidos && pedidos.length > 0 && (
        <ul className="lista">
          {pedidos.map((p) => {
            const selecionavel = podeSelecionar(p);
            const precisaCorrigir =
              p.status === "CONFIRMADO" &&
              (p.endereco_status === "A_CORRIGIR" || p.endereco_status === "PENDENTE");
            const rotuloStatus =
              p.status === "CARREGADO_NO_TURNO" && p.turno
                ? `${STATUS[p.status]} · ${TURNO_LABEL[p.turno]}`
                : (STATUS[p.status] ?? p.status);
            return (
              <li key={p.id} className="pedido pedido-dia" data-cy="pedido-dia">
                <div className="pedido-info">
                  <div className="pedido-selecao">
                    {p.status === "CONFIRMADO" && (
                      <input
                        type="checkbox"
                        data-cy="selecionar-pedido"
                        aria-label={`Selecionar pedido #${p.id} para o turno`}
                        checked={selecionados.includes(p.id)}
                        disabled={!selecionavel || salvando}
                        onChange={() => alternar(p.id)}
                      />
                    )}
                    <p className="pedido-cliente" data-cy="pedido-cliente">
                      {p.cliente} <span className="pedido-id">#{p.id}</span>
                    </p>
                  </div>
                  <p className="pedido-itens" data-cy="pedido-itens">
                    {p.itens.map((i) => `${num.format(i.quantidade)} ${i.unidade} de ${i.nome}`).join(", ")}
                  </p>
                  <p className="pedido-obs" data-cy="pedido-endereco">
                    {p.endereco ?? "Endereço não informado"}
                  </p>
                  {precisaCorrigir && (
                    <span className="selo selo-cancelado" data-cy="pedido-endereco-status">
                      Endereço a corrigir
                    </span>
                  )}
                </div>
                <div className="pedido-meta">
                  <span
                    className={`selo selo-${p.status === "AGUARDANDO_CONFIRMACAO" ? "aguardando" : p.status.toLowerCase()}`}
                    data-cy="pedido-status"
                  >
                    {rotuloStatus}
                  </span>
                  <span className="pedido-total" data-cy="pedido-valor">
                    {brl.format(p.valor)}
                  </span>
                  <span className="pedido-hora">{hora.format(new Date(p.criado_em))}</span>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
