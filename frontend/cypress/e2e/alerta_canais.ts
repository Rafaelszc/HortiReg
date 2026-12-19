import { Given, Then } from "@badeball/cypress-cucumber-preprocessor";

Given("que a sessão do WhatsApp está fora com o alerta {string}", (mensagem: string) => {
  cy.intercept("GET", "/monitor/canais", [{ canal: "whatsapp", conectado: false, alerta: true, mensagem }]);
});

Then("vejo o alerta de canal {string}", (mensagem: string) => {
  cy.get("[data-cy=alerta-canal]").should("have.text", mensagem);
});
