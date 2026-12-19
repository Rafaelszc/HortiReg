import { Given, Then, When } from "@badeball/cypress-cucumber-preprocessor";

const pedido = (cliente: string, status: string, notificacao: string | null = null) => ({
  id: 1,
  status,
  cliente,
  observacao: null,
  criado_em: new Date().toISOString(),
  notificacao,
  itens: [{ nome: "tomate", quantidade: 2, unidade: "kg", preco_unitario: 6.5 }],
});

Given("um pedido ativo de {string} com status {string}", (cliente: string, status: string) => {
  let atual = pedido(cliente, status);
  cy.intercept("GET", "/pedidos", (req) => req.reply([atual]));
  cy.intercept("PATCH", "/pedidos/1/status", (req) => {
    expect(req.body).to.deep.equal({ status: "SAIU_PARA_ENTREGA" });
    atual = pedido(cliente, "SAIU_PARA_ENTREGA", "ENVIADA");
    req.reply({ id: 1, status: atual.status });
  });
});

Given("um pedido ativo de {string} que saiu para entrega sem o cliente ser avisado", (cliente: string) => {
  cy.intercept("GET", "/pedidos", [pedido(cliente, "SAIU_PARA_ENTREGA", "FALHOU")]);
});

Given("que a mudança de status é recusada com {string}", (detail: string) => {
  cy.intercept("PATCH", "/pedidos/1/status", { statusCode: 409, body: { detail } });
});

// O Cypress aceita o window.confirm sozinho
When("marco o pedido como saiu para entrega", () => {
  cy.get("[data-cy=saiu-para-entrega]").click();
});

Then("vejo o pedido ativo com o status {string}", (status: string) => {
  cy.get("[data-cy=pedido-ativo] .selo").should("have.text", status);
});

Then("não há botão de saída para entrega", () => {
  cy.get("[data-cy=saiu-para-entrega]").should("not.exist");
});

Then("vejo o destaque de notificação {string}", (texto: string) => {
  cy.get("[data-cy=notificacao-pendente]").should("have.text", texto);
});

Then("vejo o erro {string} nos pedidos ativos", (mensagem: string) => {
  cy.get("[data-cy=erro-ativos]").should("have.text", mensagem);
});
