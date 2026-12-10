import { useEffect, useState } from "react";
import { ApiError, relatorioSeparacao, type LinhaSeparacao } from "./api";

type Props = { token: string; onExpirada: () => void };

const num = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 3 });

export default function Separacao({ token, onExpirada }: Props) {
  const [linhas, setLinhas] = useState<LinhaSeparacao[] | null>(null);
  const [erro, setErro] = useState("");

  useEffect(() => {
    relatorioSeparacao(token)
      .then(setLinhas)
      .catch((e: unknown) => {
        if (e instanceof ApiError && e.status === 401) onExpirada();
        else setErro((e as Error).message);
      });
  }, [token, onExpirada]);

  return (
    <section aria-labelledby="titulo-separacao">
      <div className="cabecalho">
        <h1 id="titulo-separacao">Separação do dia</h1>
        <p className="subtitulo">Total dos pedidos confirmados hoje</p>
      </div>

      {erro && (
        <div className="nota nota-erro" role="alert">
          <p>{erro}</p>
        </div>
      )}

      {linhas === null && !erro && <p className="dica">Carregando…</p>}

      {linhas?.length === 0 && (
        <p className="estado" data-cy="sem-separacao">
          Nada a separar hoje
        </p>
      )}

      {linhas && linhas.length > 0 && (
        <table className="itens" data-cy="tabela-separacao">
          <thead>
            <tr>
              <th>Produto</th>
              <th className="num">Total</th>
            </tr>
          </thead>
          <tbody>
            {linhas.map((l) => (
              <tr key={`${l.produto}-${l.unidade}`} data-cy="linha-separacao">
                <td>{l.produto}</td>
                <td className="num">
                  {num.format(l.total)} {l.unidade}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
