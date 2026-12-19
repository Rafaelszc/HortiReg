import { Given, Then, When } from "@badeball/cypress-cucumber-preprocessor";

Given("um histórico com um pedido de {string}", (cliente: string) => {
  cy.intercept("GET", "/pedidos/historico*", (req) => {
    req.reply(
      req.query.cliente
        ? []
        : [
            {
              id: 1,
              cliente,
              telefone: "5583999990000",
              endereco: null,
              itens: [{ nome: "tomate", quantidade: 2, unidade: "kg" }],
              valor: 13,
              status: "CONFIRMADO",
              criado_em: new Date().toISOString(),
            },
          ],
    );
  });
});

When("abro o histórico", () => {
  cy.contains("nav button", "Histórico").click();
});

When("filtro o histórico pelo cliente {string}", (cliente: string) => {
  cy.get("#h-cliente").type(cliente);
  cy.contains("button", "Filtrar").click();
});

Then("vejo {string} no histórico", (aviso: string) => {
  cy.get("[data-cy=historico-vazio]").should("have.text", aviso);
});

When("limpo os filtros", () => {
  cy.contains("button", "Limpar filtros").click();
});

Then("vejo o pedido de {string} no histórico", (cliente: string) => {
  cy.get("[data-cy=pedido-historico]").should("have.length", 1).and("contain", cliente);
});
