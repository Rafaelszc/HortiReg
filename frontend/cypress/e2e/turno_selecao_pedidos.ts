import { Given, Then, When } from "@badeball/cypress-cucumber-preprocessor";

Given("que há um pedido confirmado de {string} pronto para rota", (cliente: string) => {
  let carregado = false;
  cy.intercept("GET", "/pedidos/dia", (req) => {
    req.reply([
      {
        id: 1,
        cliente,
        telefone: "5583999990000",
        endereco: "Rua das Flores, 120, Catolé, Campina Grande",
        endereco_status: "PRONTO_PARA_ROTA",
        itens: [{ nome: "tomate", quantidade: 2, unidade: "kg" }],
        valor: 13,
        status: carregado ? "CARREGADO_NO_TURNO" : "CONFIRMADO",
        turno: carregado ? "MANHA" : null,
        criado_em: new Date().toISOString(),
      },
    ]);
  }).as("pedidosDoDia");

  cy.intercept("POST", "/pedidos/turno", (req) => {
    carregado = true;
    expect(req.body).to.deep.equal({ pedido_ids: [1], turno: "MANHA" });
    req.reply([
      {
        id: 1,
        cliente,
        telefone: "5583999990000",
        endereco: "Rua das Flores, 120, Catolé, Campina Grande",
        endereco_status: "PRONTO_PARA_ROTA",
        itens: [{ nome: "tomate", quantidade: 2, unidade: "kg" }],
        valor: 13,
        status: "CARREGADO_NO_TURNO",
        turno: "MANHA",
        criado_em: new Date().toISOString(),
      },
    ]);
  }).as("carregarTurno");
});

When("seleciono o pedido e carrego no turno {string}", (turno: string) => {
  cy.get("[data-cy=selecionar-pedido]").should("not.be.disabled").check();
  cy.get("[data-cy=select-turno]").select(turno);
  cy.get("[data-cy=carregar-turno]").click();
  cy.wait("@carregarTurno");
  cy.wait("@pedidosDoDia");
});

Then("o pedido aparece com status {string}", (status: string) => {
  cy.get("[data-cy=pedido-status]").should("have.text", status);
});

Then("a seleção do pedido fica desabilitada", () => {
  cy.get("[data-cy=selecionar-pedido]").should("be.disabled");
});
