const apiPath = () => Cypress.env('API_PATH') || 'http://127.0.0.1:55001/plone';

const adminAuth = () => ({
  user: Cypress.env('ADMIN_USER') || 'admin',
  pass: Cypress.env('ADMIN_PASSWORD') || 'secret',
});

const loginPath = () => {
  const base = apiPath().replace(/\/\+\+api\+\+$/, '');
  return `${base}/++api++/@login`;
};

/**
 * Autentica usando o endpoint de login do Plone e grava o token no cookie
 * consumido pelo Volto. O sufixo `++api++` é necessário no servidor de
 * aceitação local para que o serviço de login responda.
 */
export const loginAs = (user = adminAuth().user, password = adminAuth().pass) =>
  cy
    .request({
      method: 'POST',
      url: loginPath(),
      headers: { Accept: 'application/json' },
      body: { login: user, password },
    })
    .then((response) => cy.setCookie('auth_token', response.body.token));

let sequence = 0;

const uniqueId = (prefix) => `${prefix}-${Date.now()}-${sequence++}`;

const pathOf = (url) =>
  url.startsWith(apiPath()) ? url.slice(apiPath().length) : url;

const isoDate = (offsetDays = 0) => {
  const date = new Date();
  date.setDate(date.getDate() + offsetDays);
  return date.toISOString().slice(0, 10);
};
export { isoDate };

export const api = (method, path, body) =>
  cy.request({
    method,
    url: `${apiPath()}${path}`,
    auth: adminAuth(),
    headers: { Accept: 'application/json' },
    body,
  });

export const getContent = (url) =>
  api('GET', pathOf(url)).then((response) => response.body);

export const getCompanyContent = (company) =>
  api('GET', `${pathOf(company['@id'])}?fullobjects=1`).then(
    (response) => response.body.items || response.body['@items'] || [],
  );

export function createEdition({ title = 'Edição E2E', open = true } = {}) {
  return api('POST', '/edicoes', {
    '@type': 'Edicao',
    id: uniqueId('edicao-e2e'),
    title,
    data_abertura: isoDate(-1),
    data_fechamento: isoDate(30),
  }).then((response) => {
    if (!open) return response.body;
    return api(
      'POST',
      `${pathOf(response.body['@id'])}/@workflow/abrir`,
      {},
    ).then(() => response.body);
  });
}

export function createCompany({
  title = 'Empresa E2E',
  cnpj = '00.000.000/0001-00',
} = {}) {
  return api('POST', '/empresas', {
    '@type': 'Empresa',
    id: uniqueId('empresa-e2e'),
    title,
    cnpj,
    contato_nome: 'Contato E2E',
    contato_email: 'contato-e2e@example.com',
  }).then((response) => response.body);
}

export function createBrand(
  company,
  { title = 'Marca E2E', tipo = 'site' } = {},
) {
  return api('POST', pathOf(company['@id']), {
    '@type': 'Marca',
    id: uniqueId('marca-e2e'),
    title,
    tipo,
  }).then((response) => response.body);
}

export function createUser({
  username,
  email = username,
  password = 'senha-e2e-123',
  fullname = 'Pessoa E2E',
  roles = ['Member'],
}) {
  return api('POST', '/@users', {
    '@type': 'User',
    username,
    email,
    password,
    fullname,
    roles,
  }).then((response) => response.body);
}

export function createPerson(
  company,
  brand,
  {
    title = 'Pessoa E2E',
    email,
    funcao = 'Repórter',
    userid = email,
    accepted = true,
  } = {},
) {
  return api('POST', pathOf(company['@id']), {
    '@type': 'Pessoa',
    id: uniqueId('pessoa-e2e'),
    title,
    email,
    funcao,
    marca: { '@id': brand['@id'] },
    userid,
    convite_estado: accepted ? 'aceito' : 'pendente',
  }).then((response) => response.body);
}

export function shareWith(obj, username, roles) {
  const entries = [
    {
      id: username,
      roles: Object.fromEntries(roles.map((role) => [role, true])),
      type: 'user',
    },
  ];
  return api('POST', `${pathOf(obj['@id'])}/@sharing`, { entries });
}

export function createSolicitation(company, edition) {
  return api('POST', `${pathOf(company['@id'])}/@solicitacoes`, {
    edicao: edition.UID,
  }).then((response) => response.body);
}

export function addPersonToSolicitation(solicitation, person) {
  return api('POST', `${pathOf(solicitation['@id'])}/@adicionar-pessoa`, {
    pessoa: person.UID,
  }).then((response) => response.body);
}

export function approveCredential(credential) {
  return api('POST', `${pathOf(credential['@id'])}/@workflow/aprovar`, {}).then(
    () => getContent(credential['@id']),
  );
}

export function editionCredentials(edition) {
  return api('GET', `${pathOf(edition['@id'])}/@credenciais`).then(
    (response) => response.body.items || [],
  );
}

/**
 * Cria a base do fluxo feliz: edição aberta, empresa, marca, pessoa aceita,
 * solicitação e credencial pendente. A conta da pessoa já possui leitura da
 * empresa para que consiga consultar a própria credencial depois da aprovação.
 */
export function seedHappyPath({
  editionTitle = 'Edição E2E',
  companyTitle = 'Empresa E2E',
  brandTitle = 'Marca E2E',
  personName = 'Pessoa E2E',
  personEmail = 'pessoa-e2e@example.com',
  personPassword = 'senha-e2e-123',
} = {}) {
  const state = {
    editionTitle,
    companyTitle,
    brandTitle,
    personName,
    personEmail,
    personPassword,
  };

  return createEdition({ title: editionTitle })
    .then((edition) => {
      state.edition = edition;
      return createCompany({ title: companyTitle });
    })
    .then((company) => {
      state.company = company;
      return createBrand(company, { title: brandTitle });
    })
    .then((brand) => {
      state.brand = brand;
      return createUser({
        username: personEmail,
        email: personEmail,
        password: personPassword,
        fullname: personName,
      });
    })
    .then(() =>
      createPerson(state.company, state.brand, {
        title: personName,
        email: personEmail,
        userid: personEmail,
      }),
    )
    .then((person) => {
      state.person = person;
      return shareWith(state.company, personEmail, ['Reader']);
    })
    .then(() => shareWith(state.person, personEmail, ['Editor']))
    .then(() => createSolicitation(state.company, state.edition))
    .then((solicitation) => {
      state.solicitation = solicitation;
      return addPersonToSolicitation(solicitation, state.person);
    })
    .then((credential) => {
      state.credential = credential;
      return state;
    });
}
