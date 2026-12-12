import {
  approveCredential,
  createBrand,
  createCompany,
  createEdition,
  createPerson,
  editionCredentials,
  getCompanyContent,
  getContent,
  isoDate,
  loginAs,
  seedHappyPath,
} from '../support/credenciamento';

const openArea = (name) => {
  cy.findByRole('navigation', { name: 'Áreas do credenciamento' }).within(
    () => {
      cy.findByRole('button', { name }).click();
    },
  );
};

const setDate = (label, value) => {
  cy.findByLabelText(label).invoke('val', value).trigger('change');
};

describe('Fluxo feliz do credenciamento', () => {
  beforeEach(() => {
    cy.viewport(1280, 960);
    loginAs();
  });

  it('organizador cria e abre uma edição', () => {
    cy.visit('/credenciamento');
    openArea('Organizador');

    cy.findByLabelText('Nome da edição').type('Edição Cypress');
    setDate('Data de abertura', isoDate(-1));
    setDate('Data de fechamento', isoDate(30));
    cy.findByRole('button', { name: 'Criar edição' }).click();

    cy.contains('Edição criada em rascunho.');
    cy.contains('.decision-row', 'Edição Cypress')
      .should('contain', 'rascunho')
      .within(() => {
        cy.findByRole('button', { name: 'Abrir' }).click();
      });

    cy.contains('.decision-row', 'Edição Cypress').should('contain', 'aberta');
  });

  it('empresa cadastra uma marca', () => {
    createCompany({ title: 'Empresa Cypress' }).then(() => {
      cy.visit('/credenciamento');
      cy.get('.company-details').within(() => {
        cy.contains('h2', 'Dados da empresa');
        cy.contains('Empresa Cypress');
        cy.contains('00.000.000/0001-00');
        cy.contains('Contato E2E');
        cy.contains('contato-e2e@example.com');
      });

      cy.findByRole('tab', { name: 'Marcas' }).click();
      cy.findByLabelText('Nome da marca').type('Marca Cypress');
      cy.findByLabelText('Tipo de veículo').select('site');
      cy.findByRole('button', { name: 'Salvar' }).click();

      cy.contains('Registro criado.');
      cy.contains('.credential-list', 'Marca Cypress');
      cy.findByRole('tab', { name: 'Pessoas' }).click();
      cy.findByLabelText('Marca').should('contain', 'Marca Cypress');
    });
  });

  it('empresa cria solicitação e inclui uma pessoa aceita', () => {
    const fixture = {
      editionTitle: 'Edição Solicitação',
      companyTitle: 'Empresa Solicitação',
    };

    createEdition({ title: fixture.editionTitle })
      .then((edition) => {
        fixture.edition = edition;
        return createCompany({ title: fixture.companyTitle });
      })
      .then((company) => {
        fixture.company = company;
        return createBrand(company, { title: 'Marca Solicitação' });
      })
      .then((brand) =>
        createPerson(fixture.company, brand, {
          title: 'Pessoa Solicitação',
          email: 'solicitacao@example.com',
          userid: '',
        }),
      )
      .then((person) => {
        fixture.person = person;

        cy.visit('/credenciamento');
        cy.findByRole('tab', { name: 'Solicitações' }).click();
        cy.findByLabelText('Edição').select(fixture.edition.UID);
        cy.findByRole('button', { name: 'Salvar' }).click();
        cy.contains('Registro criado.');

        return getCompanyContent(fixture.company).then((items) => {
          const solicitacao = items.find(
            (item) => item['@type'] === 'Solicitacao',
          );
          expect(solicitacao, 'solicitação criada pela interface').to.not.equal(
            undefined,
          );

          cy.findByLabelText('Solicitação').select(solicitacao['@id']);
          cy.findByLabelText('Pessoa').select(fixture.person.UID);
          cy.findByRole('button', { name: 'Adicionar pessoa' }).click();
          cy.contains('Pessoa incluída na solicitação como pendente.');

          return editionCredentials(fixture.edition).then((credenciais) => {
            expect(credenciais).to.have.length(1);
            expect(credenciais[0].review_state).to.equal('pendente');
          });
        });
      });
  });

  it('organizador aprova a credencial pendente', () => {
    const fixture = {
      editionTitle: 'Edição Aprovação',
      companyTitle: 'Empresa Aprovação',
      personName: 'Pessoa Aprovação',
      personEmail: 'aprovacao@example.com',
    };

    seedHappyPath(fixture).then((state) => {
      cy.visit('/credenciamento');
      openArea('Organizador');
      cy.findByLabelText('Edição').select(state.edition.UID);

      cy.contains('.decision-row', state.personName)
        .should('contain', 'pendente')
        .within(() => {
          cy.findByRole('button', { name: 'Aprovar' }).click();
        });

      cy.contains('.decision-row', state.personName).should(
        'contain',
        'aprovada',
      );

      return getContent(state.credential['@id']).then((credential) => {
        expect(credential.review_state).to.equal('aprovada');
        expect(credential.codigo).to.match(/^\d{4}-\d{4}$/);
      });
    });
  });

  it('pessoa consulta e atualiza a credencial aprovada', () => {
    const fixture = {
      editionTitle: 'Edição Pessoa',
      companyTitle: 'Empresa Pessoa',
      personName: 'Pessoa Titular',
      personEmail: 'titular@example.com',
      personPassword: 'senha-e2e-123',
    };

    seedHappyPath(fixture)
      .then((state) =>
        approveCredential(state.credential).then((credential) => ({
          state,
          credential,
        })),
      )
      .then(({ state, credential }) => {
        expect(credential.codigo).to.match(/^\d{4}-\d{4}$/);

        cy.clearCookies();
        loginAs(state.personEmail, state.personPassword);
        cy.visit('/credenciamento');
        openArea('Minha credencial');

        cy.contains('.credential-list', state.personName);
        cy.contains('.credential-list', 'aprovada');
        cy.contains(`Código: ${credential.codigo}`);

        cy.findByLabelText('Nome').clear().type('Pessoa Editada');
        cy.findByLabelText('Função').clear().type('Editora');
        cy.findByRole('button', { name: 'Salvar perfil' }).click();
        cy.contains('Perfil atualizado.');
      });
  });
});
