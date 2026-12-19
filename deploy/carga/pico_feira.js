/**
 * Teste de carga k6 — DA-DISP-I1-02 / SCRUM-48 / RK-04 (CT-49)
 *
 * Cenário oficial: 50 pedidos em 10 minutos (30% áudio, 70% texto),
 * 0 mensagens descartadas e 95% dos resumos em até 10 s.
 *
 * Execução oficial (homologação):
 *   k6 run deploy/carga/pico_feira.js
 *
 * Variáveis opcionais:
 *   BASE_URL=http://127.0.0.1:8001   (URL da API em homologação)
 *   WEBHOOK_TOKEN=...                (se WEBHOOK_TOKEN estiver definido no ambiente)
 *   RATE_POR_MIN=5                   (padrão: 5 pedidos/min -> 50 em 10 min)
 *   DURACAO=10m                      (padrão: 10m; use ex. 30s para ensaio rápido)
 */

import { check } from "k6";
import http from "k6/http";
import { Counter } from "k6/metrics";

const BASE_URL = (__ENV.BASE_URL || "http://127.0.0.1:8001").replace(/\/$/, "");
const WEBHOOK_TOKEN = __ENV.WEBHOOK_TOKEN || "";
const RATE_POR_MIN = Number(__ENV.RATE_POR_MIN || 5);
const DURACAO = __ENV.DURACAO || "10m";

const mensagensDescartadas = new Counter("mensagens_descartadas");

export const options = {
  scenarios: {
    pico_pre_feira: {
      executor: "constant-arrival-rate",
      rate: RATE_POR_MIN,
      timeUnit: "1m",
      duration: DURACAO,
      preAllocatedVUs: 10,
      maxVUs: 50,
    },
  },
  thresholds: {
    // DA-DISP-I1-02: 0 mensagens descartadas e 95% respondidas em até 10 s
    http_req_failed: ["rate==0"],
    checks: ["rate==1"],
    mensagens_descartadas: ["count==0"],
    http_req_duration: ["p(95)<10000"],
  },
};

function montarEvento(seq) {
  const telefone = `55839${String(10000000 + seq).slice(-8)}`;
  const ehAudio = seq % 10 < 3; // 30% áudio, 70% texto
  const message = ehAudio
    ? { audioMessage: { mimetype: "audio/ogg; codecs=opus", ptt: true, seconds: 15 } }
    : { conversation: "quero 2 kg de tomate e 1 caixa de banana" };

  return {
    event: "messages.upsert",
    data: {
      key: {
        remoteJid: `${telefone}@s.whatsapp.net`,
        fromMe: false,
        id: `K6-CT49-${__VU}-${__ITER}-${Date.now()}`,
      },
      pushName: `Cliente ${seq}`,
      message,
    },
  };
}

export default function () {
  const seq = __VU * 1000 + __ITER;
  const payload = JSON.stringify(montarEvento(seq));
  const headers = { "Content-Type": "application/json" };
  if (WEBHOOK_TOKEN) {
    headers["X-Webhook-Token"] = WEBHOOK_TOKEN;
  }

  const res = http.post(`${BASE_URL}/webhook/whatsapp`, payload, {
    headers,
    timeout: "15s",
  });

  const aceita = check(res, {
    "status 200": (r) => r.status === 200,
    "mensagem recebida": (r) => {
      try {
        return r.json("received") === true;
      } catch {
        return false;
      }
    },
  });

  if (!aceita) {
    mensagensDescartadas.add(1);
  }
}

export function handleSummary(data) {
  const total = data.metrics.http_reqs?.values?.count || 0;
  const falhas = data.metrics.http_req_failed?.values?.passes || 0;
  const p95 = data.metrics.http_req_duration?.values?.["p(95)"] || 0;
  const passou = falhas === 0 && p95 < 10000;

  const linhas = [
    "=== Resumo CT-49 / DA-DISP-I1-02 (Pico pré-feira) ===",
    `Total de pedidos enviados: ${total}`,
    `Mensagens descartadas/falhas: ${falhas}`,
    `Latência p95: ${p95.toFixed(1)} ms (limite: 10000 ms)`,
    `Resultado: ${passou ? "APROVADO" : "REPROVADO"}`,
    "",
  ];
  return { stdout: linhas.join("\n") };
}
