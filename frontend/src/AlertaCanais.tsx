import { useEffect, useState } from "react";
import { ApiError, situacaoCanais, type Canal } from "./api";

type Props = { token: string; onExpirada: () => void };

const INTERVALO_MS = 30_000;

/** Aviso de queda da sessão do WhatsApp ou do Telegram (DA-DISP-I3-02). */
export default function AlertaCanais({ token, onExpirada }: Props) {
  const [canais, setCanais] = useState<Canal[]>([]);

  useEffect(() => {
    const consultar = () =>
      situacaoCanais(token)
        .then(setCanais)
        // Falha de rede não apaga o último alerta; as outras telas já mostram o erro
        .catch((e: unknown) => {
          if (e instanceof ApiError && e.status === 401) onExpirada();
        });
    void consultar();
    const id = window.setInterval(consultar, INTERVALO_MS);
    return () => window.clearInterval(id);
  }, [token, onExpirada]);

  return (
    <>
      {canais
        .filter((c) => !c.conectado)
        .map((c) => (
          <div
            key={c.canal}
            className={`nota ${c.alerta ? "nota-erro" : "nota-alerta"}`}
            role={c.alerta ? "alert" : "status"}
            data-cy="alerta-canal"
          >
            <p>{c.mensagem}</p>
          </div>
        ))}
    </>
  );
}
