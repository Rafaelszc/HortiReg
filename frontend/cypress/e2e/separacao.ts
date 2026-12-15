import { Given, Then, When } from "@badeball/cypress-cucumber-preprocessor";

Given(
  "que o relatório do dia tem {int} {string} de {string} e {int} {string} de {string}",
  (q1: number, u1: string, p1: string, q2: number, u2: string, p2: string) => {
    cy.intercept("GET", "/pedidos/separacao", [
      { produto: p1, unidade: u1, total: q1 },
      { produto: p2, unidade: u2, total: q2 },
    ]).as("separacao");
  },
);

When("abro a aba {string}", (aba: string) => {
  cy.contains("nav button", aba).click();
});

Then("vejo as linhas de separação {string} e {string}", (primeira: string, segunda: string) => {
  cy.get("[data-cy=linha-separacao]").should("have.length", 2);
  [primeira, segunda].forEach((esperado, i) => {
    cy.get("[data-cy=linha-separacao]")
      .eq(i)
      .find("td")
      .then((tds) => expect([...tds].map((td) => td.textContent).join(" ")).to.eq(esperado));
  });
});

Given("que o envio por WhatsApp falha com {string}", (detail: string) => {
  cy.intercept("POST", "/pedidos/separacao/whatsapp", { statusCode: 502, body: { detail } });
});

When("envio o relatório no meu WhatsApp", () => {
  cy.contains("button", "Enviar no meu WhatsApp").click();
});

Then("vejo o erro de exportação {string}", (mensagem: string) => {
  cy.get("[data-cy=erro-exportacao]").should("have.text", mensagem);
});
