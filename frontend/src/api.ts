export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function requisitar(url: string, init: RequestInit = {}, token?: string): Promise<Response> {
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body) headers.set("Content-Type", "application/json");
  let r: Response;
  try {
    r = await fetch(url, { ...init, headers });
  } catch {
    throw new ApiError(0, "Sem conexão com o servidor. Verifique a internet e tente de novo.");
  }
  if (!r.ok) {
    const corpo = await r.json().catch(() => ({}));
    const detalhe = typeof corpo.detail === "string" ? corpo.detail : "Algo deu errado. Tente de novo.";
    throw new ApiError(r.status, detalhe);
  }
  return r;
}

async function pedir<T>(url: string, init: RequestInit = {}, token?: string): Promise<T> {
  const r = await requisitar(url, init, token);
  return (await r.json().catch(() => ({}))) as T;
}

export async function login(loginName: string, senha: string): Promise<string> {
  const r = await pedir<{ access_token: string }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ login: loginName, senha }),
  });
  return r.access_token;
}

export function me(token: string) {
  return pedir<{ login: string }>("/auth/me", {}, token);
}

/** Momento (ms) em que o JWT expira, ou null se ilegível. */
export function expiracao(token: string): number | null {
  try {
    const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
    return typeof payload.exp === "number" ? payload.exp * 1000 : null;
  } catch {
    return null;
  }
}

export type Canal = { canal: string; conectado: boolean; alerta: boolean; mensagem: string | null };

export function situacaoCanais(token: string) {
  return pedir<Canal[]>("/monitor/canais", {}, token);
}

export type Produto = { id: number; nome: string; unidade: string; preco: number; ativo: boolean };

export type StatusPedido =
  | "AGUARDANDO_CONFIRMACAO"
  | "CONFIRMADO"
  | "CARREGADO_NO_TURNO"
  | "SAIU_PARA_ENTREGA"
  | "CANCELADO"
  | "ENTREGUE"
  | "EXPIRADO";

export type TurnoEntrega = "MANHA" | "TARDE";

export type ItemPedido = {
  nome: string;
  quantidade: number;
  unidade: string;
  preco_unitario: number | null;
};

export type Pedido = {
  id: number;
  status: StatusPedido;
  turno?: TurnoEntrega | null;
  cliente: string;
  observacao: string | null;
  criado_em: string | null;
  // US-15: último aviso de status ao cliente; FALHOU = reenvios esgotados
  notificacao?: "PENDENTE" | "ENVIADA" | "FALHOU" | null;
  itens: ItemPedido[];
};

export function listarPedidos(token: string) {
  return pedir<Pedido[]>("/pedidos", {}, token);
}

export function marcarSaiuParaEntrega(token: string, id: number) {
  const body = JSON.stringify({ status: "SAIU_PARA_ENTREGA" });
  return pedir<{ id: number; status: StatusPedido }>(`/pedidos/${id}/status`, { method: "PATCH", body }, token);
}

export function listarProdutos(token: string) {
  return pedir<Produto[]>("/produtos", {}, token);
}

export function criarProduto(token: string, dados: { nome: string; unidade: string; preco: number }) {
  return pedir<Produto>("/produtos", { method: "POST", body: JSON.stringify(dados) }, token);
}

export type PedidoDoDia = {
  id: number;
  cliente: string;
  telefone: string;
  endereco: string | null;
  // US-17: resultado da geocodificação do endereço
  endereco_status?: "PRONTO_PARA_ROTA" | "A_CORRIGIR" | "PENDENTE";
  itens: { nome: string; quantidade: number; unidade: string }[];
  valor: number;
  status: StatusPedido;
  turno?: TurnoEntrega | null;
  criado_em: string;
};

export function listarPedidosDoDia(token: string) {
  return pedir<PedidoDoDia[]>("/pedidos/dia", {}, token);
}

export function carregarPedidosNoTurno(token: string, pedidoIds: number[], turno: TurnoEntrega) {
  return pedir<PedidoDoDia[]>(
    "/pedidos/turno",
    { method: "POST", body: JSON.stringify({ pedido_ids: pedidoIds, turno }) },
    token,
  );
}

export type FiltrosHistorico = { de: string; ate: string; cliente: string; status: string };

export function historicoPedidos(token: string, filtros: FiltrosHistorico) {
  const query = new URLSearchParams(Object.entries(filtros).filter(([, v]) => v)).toString();
  return pedir<PedidoDoDia[]>(`/pedidos/historico${query ? `?${query}` : ""}`, {}, token);
}

export type LinhaSeparacao = { produto: string; unidade: string; total: number };

export function relatorioSeparacao(token: string) {
  return pedir<LinhaSeparacao[]>("/pedidos/separacao", {}, token);
}

export async function baixarRelatorioPdf(token: string) {
  return (await requisitar("/pedidos/separacao/pdf", {}, token)).blob();
}

export function enviarRelatorioWhatsapp(token: string) {
  return pedir<{ enviados: number }>("/pedidos/separacao/whatsapp", { method: "POST" }, token);
}

export function atualizarProduto(token: string, id: number, dados: { preco?: number; ativo?: boolean }) {
  return pedir<Produto>(`/produtos/${id}`, { method: "PATCH", body: JSON.stringify(dados) }, token);
}
