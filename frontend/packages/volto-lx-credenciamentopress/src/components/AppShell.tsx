import React, { useCallback, useEffect, useState } from 'react';
import config from '@plone/volto/registry';
import './app.less';

type Item = {
  '@id'?: string;
  UID?: string;
  '@type'?: string;
  title?: string;
  id?: string;
  cnpj?: string;
  contato_nome?: string;
  contato_email?: string;
  contato_telefone?: string;
  review_state?: string;
  convite_estado?: string | { token?: string; title?: string | null };
  codigo?: string;
  nome_snapshot?: string;
  pessoa?: { '@id'?: string; UID?: string; title?: string };
  edicao?: { '@id'?: string; UID?: string; title?: string };
  items?: Item[];
  [key: string]: unknown;
};

function apiUrl(path: string) {
  if (/^https?:\/\//.test(path)) return path;
  const base = (config.settings.apiPath || '').replace(/\/$/, '');
  return `${base}${path.startsWith('/') ? '' : '/'}${path}`;
}

async function api(path: string, options?: RequestInit) {
  const response = await fetch(apiUrl(path), {
    credentials: 'include',
    cache: 'no-store',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    ...options,
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok)
    throw new Error(
      body.message ||
        body.error?.message ||
        body.error ||
        'Não foi possível concluir a ação.',
    );
  return body;
}

function useItems(path: string) {
  const [items, setItems] = useState<Item[]>([]);
  const [error, setError] = useState('');
  const [reload, setReload] = useState(0);
  useEffect(() => {
    let active = true;
    api(path)
      .then((data) => {
        if (active) setItems(data.items || data['@items'] || []);
      })
      .catch((reason: Error) => {
        if (active) setError(reason.message);
      });
    return () => {
      active = false;
    };
  }, [path, reload]);
  const refresh = useCallback(() => {
    setReload((value) => value + 1);
  }, []);
  return { items, error, refresh };
}

const EDITIONS_PATH = '/@search?portal_type=Edicao&metadata_fields=UID';

function isAccepted(item: Item) {
  const state = item.convite_estado;
  return (
    state === 'aceito' ||
    (typeof state === 'object' && state?.token === 'aceito')
  );
}

function withFullObjects(path: string) {
  return `${path}${path.includes('?') ? '&' : '?'}fullobjects=1`;
}

function ItemList({ items }: { items: Item[] }) {
  if (!items.length) return <p>Nenhum registro encontrado.</p>;
  return (
    <ul className="credential-list">
      {items.map((item, index) => (
        <li key={item['@id'] || item.id || index}>
          <strong>
            {item.title || item.nome_snapshot || item.codigo || item.id}
          </strong>
          {item.review_state && <span>{item.review_state}</span>}
          {item.codigo && <span>Código: {item.codigo}</span>}
        </li>
      ))}
    </ul>
  );
}

function RepresentativeInvitationAcceptance({ token }: { token: string }) {
  const [message, setMessage] = useState('');
  const [saving, setSaving] = useState(false);
  const accept = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const values = Object.fromEntries(
      new FormData(event.currentTarget).entries(),
    );
    setSaving(true);
    try {
      await api('/@aceitar-convite-representante', {
        method: 'POST',
        body: JSON.stringify({ token, password: values.password || undefined }),
      });
      setMessage('Convite aceito. Você já pode acessar o espaço da empresa.');
      window.history.replaceState({}, '', '/credenciamento');
    } catch (reason) {
      setMessage((reason as Error).message);
    } finally {
      setSaving(false);
    }
  };
  return (
    <main className="credential-app">
      <section className="credential-content">
        <p className="eyebrow">Convite de representante</p>
        <h1>Acessar espaço da empresa</h1>
        <p>
          Se você já tem uma conta, entre nela antes de aceitar. Para uma conta
          nova, defina uma senha de pelo menos oito caracteres.
        </p>
        <form className="action-form" onSubmit={accept}>
          <label>
            Senha (necessária para nova conta)
            <input name="password" type="password" minLength={8} />
          </label>
          <button type="submit" disabled={saving}>
            {saving ? 'Aceitando…' : 'Aceitar convite'}
          </button>
        </form>
        {message && <p role="status">{message}</p>}
      </section>
    </main>
  );
}

export function AppShell() {
  const [notice, setNotice] = useState('');
  const [section, setSection] = useState<'empresa' | 'organizador' | 'pessoa'>(
    'empresa',
  );
  const [companyContent, setCompanyContent] = useState<Item[]>([]);
  const [companyDetails, setCompanyDetails] = useState<Item | null>(null);
  const [companyRepresentatives, setCompanyRepresentatives] = useState<{
    representantes: { userid: string; email: string; title: string }[];
    convites: { email: string; estado: string }[];
  }>({ representantes: [], convites: [] });
  const [editions, setEditions] = useState<Item[]>([]);
  const [reviewItems, setReviewItems] = useState<Item[]>([]);
  const [selectedCompany, setSelectedCompany] = useState<Item | null>(null);
  const [selectedEdition, setSelectedEdition] = useState('');
  const [myPerson, setMyPerson] = useState<Item | null>(null);
  const [selectedTab, setSelectedTab] = useState<
    'marcas' | 'pessoas' | 'solicitacoes' | 'representantes'
  >('marcas');
  const [loadingCompany, setLoadingCompany] = useState(false);
  const [saving, setSaving] = useState(false);
  const loadCompanyContent = useCallback(async (company: Item) => {
    if (!company['@id']) return;
    setLoadingCompany(true);
    try {
      const data = await api(withFullObjects(company['@id']));
      setCompanyDetails(data);
      setCompanyContent(data.items || data['@items'] || []);
    } catch (reason) {
      setNotice((reason as Error).message);
    } finally {
      setLoadingCompany(false);
    }
  }, []);
  const contentPath =
    section === 'organizador'
      ? EDITIONS_PATH
      : section === 'pessoa'
        ? '/@search?portal_type=Credencial&metadata_fields=review_state,codigo,nome_snapshot'
        : '/@search?portal_type=Empresa';
  const { items, error, refresh } = useItems(contentPath);

  useEffect(() => {
    document.body.classList.add('credential-app-active');
    return () => document.body.classList.remove('credential-app-active');
  }, []);

  useEffect(() => {
    if (section === 'empresa' && items.length) {
      const company = items[0];
      setSelectedCompany(company);
      if (company['@id']) {
        setCompanyDetails(null);
        loadCompanyContent(company);
        api(`${company['@id']}/@representantes`)
          .then(setCompanyRepresentatives)
          .catch((reason: Error) => setNotice(reason.message));
      }
    }
  }, [items, section, loadCompanyContent]);

  useEffect(() => {
    if (section === 'empresa' || section === 'organizador') {
      const loadEditions = () =>
        api(EDITIONS_PATH)
          .then((data) => {
            const found = data.items || data['@items'] || [];
            setEditions(found);
            setSelectedEdition((current) =>
              found.some(
                (edition) => (edition.UID || edition['@id']) === current,
              )
                ? current
                : found[0]?.UID || found[0]?.['@id'] || '',
            );
          })
          .catch(() => setEditions([]));

      const refreshOnReturn = () => {
        if (document.visibilityState === 'visible') {
          loadEditions();
          refresh();
        }
      };

      loadEditions();
      window.addEventListener('focus', refreshOnReturn);
      document.addEventListener('visibilitychange', refreshOnReturn);
      window.addEventListener('pageshow', refreshOnReturn);
      return () => {
        window.removeEventListener('focus', refreshOnReturn);
        document.removeEventListener('visibilitychange', refreshOnReturn);
        window.removeEventListener('pageshow', refreshOnReturn);
      };
    }
    if (section === 'pessoa') {
      api('/@minha-pessoa')
        .then((person) => setMyPerson(person['@id'] ? person : null))
        .catch((reason: Error) => setNotice(reason.message));
    }
  }, [section, refresh]);

  useEffect(() => {
    const edition = editions.find(
      (item) => (item.UID || item['@id']) === selectedEdition,
    );
    if (section !== 'organizador' || !edition?.['@id']) {
      setReviewItems([]);
      return;
    }
    api(`${edition['@id']}/@credenciais`)
      .then((data) => setReviewItems(data.items || []))
      .catch((reason: Error) => setNotice(reason.message));
  }, [editions, section, selectedEdition]);

  const updateMyProfile = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!myPerson?.['@id']) return;
    const values = Object.fromEntries(
      new FormData(event.currentTarget).entries(),
    );
    try {
      await api(myPerson['@id'], {
        method: 'PATCH',
        body: JSON.stringify({ title: values.title, funcao: values.funcao }),
      });
      setNotice('Perfil atualizado.');
      setMyPerson({
        ...myPerson,
        title: String(values.title),
        funcao: String(values.funcao),
      });
    } catch (reason) {
      setNotice((reason as Error).message);
    }
  };

  const submitCompanyAction = async (
    event: React.FormEvent<HTMLFormElement>,
  ) => {
    event.preventDefault();
    if (!selectedCompany?.['@id']) return;
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form).entries());
    const submitter = (form.dataset.action || '') as
      | 'Marca'
      | 'Pessoa'
      | 'Solicitacao';
    setSaving(true);
    setNotice('');
    try {
      if (submitter === 'Marca') {
        await api(selectedCompany['@id'], {
          method: 'POST',
          body: JSON.stringify({
            '@type': 'Marca',
            title: values.title,
            tipo: values.tipo,
          }),
        });
      } else if (submitter === 'Solicitacao') {
        if (!values.edicao) throw new Error('Selecione uma edição.');
        await api(`${selectedCompany['@id']}/@solicitacoes`, {
          method: 'POST',
          body: JSON.stringify({ edicao: values.edicao }),
        });
      } else {
        if (!values.marca || !values.edicao)
          throw new Error('Selecione uma marca e uma edição.');
        const edition = editions.find(
          (item) => (item.UID || item['@id']) === values.edicao,
        );
        if (!edition?.['@id']) throw new Error('Selecione uma edição.');
        const person = await api(selectedCompany['@id'], {
          method: 'POST',
          body: JSON.stringify({
            '@type': 'Pessoa',
            title: values.title,
            email: values.email,
            funcao: values.funcao,
            marca: { '@id': values.marca },
          }),
        });
        await api(`${person['@id']}/@convidar`, {
          method: 'POST',
          body: JSON.stringify({
            email: values.email,
            edicao: edition['@id'],
          }),
        });
      }
      form.reset();
      setNotice(
        submitter === 'Pessoa' ? 'Convite enviado.' : 'Registro criado.',
      );
      refresh();
      if (selectedCompany['@id']) {
        const data = await api(withFullObjects(selectedCompany['@id']));
        setCompanyDetails(data);
        setCompanyContent(data.items || data['@items'] || []);
      }
    } catch (reason) {
      setNotice((reason as Error).message);
    } finally {
      setSaving(false);
    }
  };

  const submitRepresentativeInvite = async (
    event: React.FormEvent<HTMLFormElement>,
  ) => {
    event.preventDefault();
    if (!selectedCompany?.['@id']) return;
    const values = Object.fromEntries(
      new FormData(event.currentTarget).entries(),
    );
    setSaving(true);
    try {
      await api(`${selectedCompany['@id']}/@convidar-representante`, {
        method: 'POST',
        body: JSON.stringify({
          email: values.email,
          base_url: window.location.origin,
        }),
      });
      setNotice('Convite de representante enviado.');
      const result = await api(`${selectedCompany['@id']}/@representantes`);
      setCompanyRepresentatives(result);
      event.currentTarget.reset();
    } catch (reason) {
      setNotice((reason as Error).message);
    } finally {
      setSaving(false);
    }
  };

  const removeRepresentative = async (userid: string) => {
    if (!selectedCompany?.['@id']) return;
    try {
      await api(`${selectedCompany['@id']}/@remover-representante`, {
        method: 'POST',
        body: JSON.stringify({ userid }),
      });
      const result = await api(`${selectedCompany['@id']}/@representantes`);
      setCompanyRepresentatives(result);
      setNotice('Representante removido.');
    } catch (reason) {
      setNotice((reason as Error).message);
    }
  };

  const addPersonToRequest = async (
    event: React.FormEvent<HTMLFormElement>,
  ) => {
    event.preventDefault();
    const values = Object.fromEntries(
      new FormData(event.currentTarget).entries(),
    );
    const request = companyContent.find(
      (item) => item['@id'] === values.solicitacao,
    );
    if (!request?.['@id'] || !values.pessoa) return;
    setSaving(true);
    try {
      await api(`${request['@id']}/@adicionar-pessoa`, {
        method: 'POST',
        body: JSON.stringify({ pessoa: values.pessoa }),
      });
      setNotice('Pessoa incluída na solicitação como pendente.');
      if (selectedCompany?.['@id']) {
        const data = await api(withFullObjects(selectedCompany['@id']));
        setCompanyDetails(data);
        setCompanyContent(data.items || data['@items'] || []);
      }
    } catch (reason) {
      setNotice((reason as Error).message);
    } finally {
      setSaving(false);
    }
  };

  const actionFor = (item: Item, action: string) =>
    api(`${item['@id']}/@workflow/${action}`, {
      method: 'POST',
      body: '{}',
    })
      .then(() => {
        refresh();
        return api(EDITIONS_PATH);
      })
      .then((data) => {
        const found = data.items || data['@items'] || [];
        setEditions(found);
        if (section === 'organizador' && selectedEdition) {
          const edition = found.find(
            (edition) => (edition.UID || edition['@id']) === selectedEdition,
          );
          if (edition?.['@id']) {
            return api(`${edition['@id']}/@credenciais`).then((data) =>
              setReviewItems(data.items || []),
            );
          }
        }
        return undefined;
      })
      .catch((reason: Error) => setNotice(reason.message));

  const createEdition = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form).entries());
    setSaving(true);
    try {
      await api('/edicoes', {
        method: 'POST',
        body: JSON.stringify({
          '@type': 'Edicao',
          title: values.title,
          data_abertura: values.data_abertura,
          data_fechamento: values.data_fechamento,
        }),
      });
      form.reset();
      setNotice('Edição criada em rascunho.');
      refresh();
      const data = await api(EDITIONS_PATH);
      setEditions(data.items || data['@items'] || []);
    } catch (reason) {
      setNotice((reason as Error).message);
    } finally {
      setSaving(false);
    }
  };

  const representativeToken =
    typeof window !== 'undefined'
      ? new URLSearchParams(window.location.search).get('aceitar-representante')
      : null;
  if (representativeToken) {
    return <RepresentativeInvitationAcceptance token={representativeToken} />;
  }

  return (
    <main className="credential-app">
      <header>
        <a href="/credenciamento">
          <span className="brand-mark">CP</span>
          <span>Credenciamento de Imprensa</span>
        </a>
        <nav aria-label="Áreas do credenciamento">
          <button onClick={() => setSection('empresa')}>Empresa</button>
          <button onClick={() => setSection('organizador')}>Organizador</button>
          <button onClick={() => setSection('pessoa')}>Minha credencial</button>
        </nav>
      </header>
      <section className="credential-content">
        <p className="eyebrow">Portal de credenciamento</p>
        <h1>
          {section === 'empresa'
            ? 'Espaço da empresa'
            : section === 'organizador'
              ? 'Área do organizador'
              : 'Minha área'}
        </h1>
        <p>Gerencie solicitações e acompanhe o credenciamento desta edição.</p>
        {error && <p role="alert">{error}</p>}
        {notice && <p role="alert">{notice}</p>}
        {section === 'empresa' && selectedCompany && (
          <>
            <article
              className="company-details"
              aria-labelledby="company-details-title"
            >
              <h2 id="company-details-title">Dados da empresa</h2>
              <dl className="company-data-grid">
                <div>
                  <dt>Nome</dt>
                  <dd>
                    {companyDetails?.title || selectedCompany.title || '—'}
                  </dd>
                </div>
                <div>
                  <dt>CNPJ</dt>
                  <dd>{companyDetails?.cnpj || '—'}</dd>
                </div>
                <div>
                  <dt>Contato</dt>
                  <dd>{companyDetails?.contato_nome || '—'}</dd>
                </div>
                <div>
                  <dt>E-mail</dt>
                  <dd>{companyDetails?.contato_email || '—'}</dd>
                </div>
                <div>
                  <dt>Telefone</dt>
                  <dd>{companyDetails?.contato_telefone || '—'}</dd>
                </div>
              </dl>
            </article>
            <div
              className="action-row"
              role="tablist"
              aria-label="Seções da empresa"
            >
              <button
                role="tab"
                aria-selected={selectedTab === 'marcas'}
                onClick={() => setSelectedTab('marcas')}
              >
                Marcas
              </button>
              <button
                role="tab"
                aria-selected={selectedTab === 'pessoas'}
                onClick={() => {
                  setSelectedTab('pessoas');
                  if (selectedCompany) loadCompanyContent(selectedCompany);
                }}
              >
                Pessoas
              </button>
              <button
                role="tab"
                aria-selected={selectedTab === 'solicitacoes'}
                onClick={() => setSelectedTab('solicitacoes')}
              >
                Solicitações
              </button>
              <button
                role="tab"
                aria-selected={selectedTab === 'representantes'}
                onClick={() => setSelectedTab('representantes')}
              >
                Representantes
              </button>
            </div>
            {selectedTab === 'representantes' ? (
              <div className="dashboard-grid">
                <article>
                  <h2>Representantes da empresa</h2>
                  <ItemList
                    items={companyRepresentatives.representantes.map(
                      (item) => ({
                        title: item.title || item.email,
                        id: item.userid,
                      }),
                    )}
                  />
                  {companyRepresentatives.representantes.map((item) => (
                    <div className="decision-row" key={item.userid}>
                      <span>{item.email}</span>
                      <button
                        className="secondary"
                        onClick={() => removeRepresentative(item.userid)}
                      >
                        Remover
                      </button>
                    </div>
                  ))}
                  <h3>Convites pendentes</h3>
                  <ItemList
                    items={companyRepresentatives.convites.map((item) => ({
                      title: item.email,
                      id: item.email,
                    }))}
                  />
                </article>
                <article>
                  <h2>Convidar representante</h2>
                  <form
                    className="action-form"
                    onSubmit={submitRepresentativeInvite}
                  >
                    <label>
                      E-mail
                      <input name="email" type="email" required />
                    </label>
                    <button type="submit" disabled={saving}>
                      {saving ? 'Enviando…' : 'Enviar convite'}
                    </button>
                  </form>
                </article>
              </div>
            ) : (
              <div className="dashboard-grid">
                <article>
                  <h2>
                    {selectedTab === 'marcas'
                      ? 'Marcas'
                      : selectedTab === 'pessoas'
                        ? 'Pessoas'
                        : 'Solicitações'}
                  </h2>
                  {loadingCompany ? (
                    <p>Carregando…</p>
                  ) : (
                    <ItemList
                      items={companyContent.filter((item) =>
                        selectedTab === 'marcas'
                          ? item['@type'] === 'Marca'
                          : selectedTab === 'pessoas'
                            ? item['@type'] === 'Pessoa'
                            : item['@type'] === 'Solicitacao',
                      )}
                    />
                  )}
                </article>
                <article>
                  <h2>
                    {selectedTab === 'marcas'
                      ? 'Cadastrar marca'
                      : selectedTab === 'pessoas'
                        ? 'Convidar pessoa'
                        : 'Criar solicitação'}
                  </h2>
                  <form
                    className="action-form"
                    data-action={
                      selectedTab === 'marcas'
                        ? 'Marca'
                        : selectedTab === 'pessoas'
                          ? 'Pessoa'
                          : 'Solicitacao'
                    }
                    onSubmit={submitCompanyAction}
                  >
                    {selectedTab === 'marcas' && (
                      <>
                        <label>
                          Nome da marca
                          <input name="title" required />
                        </label>
                        <label>
                          Tipo de veículo
                          <select name="tipo" required defaultValue="">
                            <option value="" disabled>
                              Selecione
                            </option>
                            {[
                              'agencia',
                              'site',
                              'tv',
                              'radio',
                              'jornal',
                              'revista',
                              'outro',
                            ].map((type) => (
                              <option key={type} value={type}>
                                {type}
                              </option>
                            ))}
                          </select>
                        </label>
                      </>
                    )}
                    {selectedTab === 'pessoas' && (
                      <>
                        <label>
                          Nome completo
                          <input name="title" required />
                        </label>
                        <label>
                          E-mail
                          <input name="email" type="email" required />
                        </label>
                        <label>
                          Função
                          <input name="funcao" required />
                        </label>
                        <label>
                          Marca
                          <select
                            name="marca"
                            required
                            defaultValue=""
                            disabled={loadingCompany}
                          >
                            <option value="" disabled>
                              {loadingCompany
                                ? 'Carregando marcas…'
                                : 'Selecione uma marca'}
                            </option>
                            {companyContent
                              .filter((item) => item['@type'] === 'Marca')
                              .map((item) => (
                                <option
                                  key={item.UID || item['@id']}
                                  value={item['@id']}
                                >
                                  {item.title}
                                </option>
                              ))}
                          </select>
                        </label>
                        {!loadingCompany &&
                          !companyContent.some(
                            (item) => item['@type'] === 'Marca',
                          ) && (
                            <p role="status">
                              Nenhuma marca cadastrada. Cadastre uma na aba
                              Marcas para vinculá-la à pessoa.
                            </p>
                          )}
                        <label>
                          Edição
                          <select name="edicao" required defaultValue="">
                            <option value="" disabled>
                              Selecione
                            </option>
                            {editions.map((item) => (
                              <option
                                key={item.UID || item['@id']}
                                value={item.UID || item['@id']}
                              >
                                {item.title}
                              </option>
                            ))}
                          </select>
                        </label>
                      </>
                    )}
                    {selectedTab === 'solicitacoes' && (
                      <label>
                        Edição
                        <select name="edicao" required defaultValue="">
                          <option value="" disabled>
                            Selecione
                          </option>
                          {editions.map((item) => (
                            <option
                              key={item.UID || item['@id']}
                              value={item.UID || item['@id']}
                            >
                              {item.title}
                            </option>
                          ))}
                        </select>
                      </label>
                    )}
                    <button type="submit" disabled={saving}>
                      {saving ? 'Salvando…' : 'Salvar'}
                    </button>
                  </form>
                  {selectedTab === 'solicitacoes' && (
                    <>
                      <h3>Adicionar pessoa a uma solicitação</h3>
                      <form
                        className="action-form"
                        onSubmit={addPersonToRequest}
                      >
                        <label>
                          Solicitação
                          <select name="solicitacao" required defaultValue="">
                            <option value="" disabled>
                              Selecione
                            </option>
                            {companyContent
                              .filter((item) => item['@type'] === 'Solicitacao')
                              .map((item) => (
                                <option
                                  key={item.UID || item['@id']}
                                  value={item['@id']}
                                >
                                  {item.title}
                                </option>
                              ))}
                          </select>
                        </label>
                        <label>
                          Pessoa
                          <select name="pessoa" required defaultValue="">
                            <option value="" disabled>
                              Selecione
                            </option>
                            {companyContent
                              .filter(
                                (item) =>
                                  item['@type'] === 'Pessoa' &&
                                  isAccepted(item),
                              )
                              .map((item) => (
                                <option
                                  key={item.UID || item['@id']}
                                  value={item.UID || ''}
                                >
                                  {item.title}
                                </option>
                              ))}
                          </select>
                        </label>
                        <button type="submit" disabled={saving}>
                          Adicionar pessoa
                        </button>
                      </form>
                    </>
                  )}
                </article>
              </div>
            )}
          </>
        )}
        <div className="dashboard-grid">
          <article>
            <h2>
              {section === 'pessoa'
                ? 'Credenciais'
                : section === 'organizador'
                  ? 'Edições'
                  : 'Empresas e pessoas'}
            </h2>
            {section === 'pessoa' ? (
              <ul className="credential-list">
                {(myPerson?.credenciais || items).map((item, index) => (
                  <li key={item.UID || item['@id'] || index}>
                    <strong>
                      {item.nome_snapshot || item.title || item.pessoa?.title}
                    </strong>
                    <span>{item.review_state || 'pendente'}</span>
                    {item.codigo && <span>Código: {item.codigo}</span>}
                    {item.pessoa?.['@id'] && (
                      <button
                        className="secondary"
                        onClick={() =>
                          api(`${item.pessoa?.['@id']}/@sair-empresa`, {
                            method: 'POST',
                            body: '{}',
                          })
                            .then(refresh)
                            .catch((reason: Error) => setNotice(reason.message))
                        }
                      >
                        Sair da empresa
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            ) : (
              <ItemList items={items} />
            )}
          </article>
          {section === 'organizador' && (
            <article>
              <h2>Edições e período de inscrição</h2>
              <form className="action-form" onSubmit={createEdition}>
                <label>
                  Nome da edição
                  <input name="title" required />
                </label>
                <label>
                  Data de abertura
                  <input name="data_abertura" type="date" required />
                </label>
                <label>
                  Data de fechamento
                  <input name="data_fechamento" type="date" required />
                </label>
                <button type="submit" disabled={saving}>
                  {saving ? 'Salvando…' : 'Criar edição'}
                </button>
              </form>
              {editions.map((edition, index) => (
                <div
                  className="decision-row"
                  key={edition.UID || edition['@id'] || index}
                >
                  <strong>{edition.title}</strong>
                  <span>{edition.review_state || 'rascunho'}</span>
                  {edition['@id'] && (
                    <>
                      <button onClick={() => actionFor(edition, 'abrir')}>
                        Abrir
                      </button>
                      <button
                        className="secondary"
                        onClick={() => actionFor(edition, 'encerrar')}
                      >
                        Encerrar
                      </button>
                    </>
                  )}
                </div>
              ))}
              <h2>Análise de credenciais pendentes</h2>
              <label>
                Edição
                <select
                  value={selectedEdition}
                  onChange={(event) => setSelectedEdition(event.target.value)}
                >
                  <option value="">Selecione uma edição</option>
                  {editions.map((edition) => (
                    <option
                      key={edition.UID || edition['@id']}
                      value={edition.UID || edition['@id']}
                    >
                      {edition.title}
                    </option>
                  ))}
                </select>
              </label>
              <p>Credenciais pendentes que você tem permissão para analisar.</p>
              {reviewItems.map((item, index) => (
                <div className="decision-row" key={item['@id'] || index}>
                  <strong>
                    {item.nome_snapshot || item.title || item.pessoa?.title}
                  </strong>
                  <span>{item.review_state}</span>
                  {item['@id'] && item.review_state === 'pendente' && (
                    <>
                      <button onClick={() => actionFor(item, 'aprovar')}>
                        Aprovar
                      </button>
                      <button
                        className="secondary"
                        onClick={() => actionFor(item, 'rejeitar')}
                      >
                        Rejeitar
                      </button>
                    </>
                  )}
                </div>
              ))}
            </article>
          )}
          {section === 'pessoa' && (
            <article>
              <h2>Perfil</h2>
              {myPerson ? (
                <>
                  <form className="action-form" onSubmit={updateMyProfile}>
                    <label>
                      Nome
                      <input
                        name="title"
                        required
                        defaultValue={myPerson.title || ''}
                      />
                    </label>
                    <label>
                      Função
                      <input
                        name="funcao"
                        required
                        defaultValue={String(myPerson.funcao || '')}
                      />
                    </label>
                    <button type="submit">Salvar perfil</button>
                  </form>
                  <button
                    className="secondary"
                    onClick={() =>
                      api(`${myPerson['@id']}/@sair-empresa`, {
                        method: 'POST',
                        body: '{}',
                      })
                        .then(refresh)
                        .catch((reason: Error) => setNotice(reason.message))
                    }
                  >
                    Sair da empresa
                  </button>
                </>
              ) : (
                <p>Nenhum perfil de pessoa foi encontrado para esta conta.</p>
              )}
            </article>
          )}
        </div>
      </section>
      <footer>Credenciamento de Imprensa · Acesso seguro</footer>
    </main>
  );
}
