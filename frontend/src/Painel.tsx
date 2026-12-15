import { useState } from "react";
import AlertaCanais from "./AlertaCanais";
import Historico from "./Historico";
import { Marca } from "./Marca";
import PedidosAtivos from "./PedidosAtivos";
import PedidosDoDia from "./PedidosDoDia";
import Produtos from "./Produtos";
import Separacao from "./Separacao";

type Props = {
  token: string;
  login: string;
  onSair: () => void;
  onExpirada: () => void;
};

type Aba = "produtos" | "pedidos" | "historico" | "separacao";

export default function Painel({ token, login, onSair, onExpirada }: Props) {
  const [aba, setAba] = useState<Aba>("produtos");

  return (
    <div className="painel">
      <header className="topo">
        <div className="topo-conteudo">
          <Marca />
          <div className="topo-usuario">
            <span className="avatar" aria-hidden="true">
              {login.slice(0, 1).toUpperCase()}
            </span>
            <span data-cy="boas-vindas" className="topo-nome">
              Olá, {login}
            </span>
            <button type="button" className="botao botao-fantasma" onClick={onSair}>
              Sair
            </button>
          </div>
        </div>
      </header>
      <main className="conteudo">
        <AlertaCanais token={token} onExpirada={onExpirada} />
        <PedidosAtivos token={token} onExpirada={onExpirada} />
        <nav className="segmentado" aria-label="Seções do painel">
          <button type="button" aria-pressed={aba === "produtos"} onClick={() => setAba("produtos")}>
            Produtos
          </button>
          <button type="button" aria-pressed={aba === "pedidos"} onClick={() => setAba("pedidos")}>
            Pedidos do dia
          </button>
          <button type="button" aria-pressed={aba === "historico"} onClick={() => setAba("historico")}>
            Histórico
          </button>
          <button type="button" aria-pressed={aba === "separacao"} onClick={() => setAba("separacao")}>
            Separação
          </button>
        </nav>
        {aba === "produtos" && <Produtos token={token} onExpirada={onExpirada} />}
        {aba === "pedidos" && <PedidosDoDia token={token} onExpirada={onExpirada} />}
        {aba === "historico" && <Historico token={token} onExpirada={onExpirada} />}
        {aba === "separacao" && <Separacao token={token} onExpirada={onExpirada} />}
      </main>
    </div>
  );
}
