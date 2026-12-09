import React, { useEffect, useState } from 'react';
import './app.less';

type Item = {
  '@id'?: string;
  UID?: string;
  '@type'?: string;
  title?: string;
  id?: string;
  review_state?: string;
  convite_estado?: string;
  codigo?: string;
  nome_snapshot?: string;
  pessoa?: { '@id'?: string; UID?: string; title?: string };
  edicao?: { '@id'?: string; UID?: string; title?: string };
  items?: Item[];
  [key: string]: unknown;
};

async function api(path: string, options?: RequestInit) {
  const response = await fetch(path, {
    credentials: 'include',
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
  return { items, error, refresh: () => setReload((value) => value + 1) };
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

export function AppShell() {
  const [notice, setNotice] = useState('');
  const [section, setSection] = useState<'empresa' | 'organizador' | 'pessoa'>(
    'empresa',
  );
  const [companyContent, setCompanyContent] = useState<Item[]>([]);
  const [editions, setEditions] = useState<Item[]>([]);
  const [reviewItems, setReviewItems] = useState<Item[]>([]);
  const [selectedCompany, setSelectedCompany] = useState<Item | null>(null);
  const [selectedEdition, setSelectedEdition] = useState('');
  const [myPerson, setMyPerson] = useState<Item | null>(null);
  const [selectedTab, setSelectedTab] = useState<
    'marcas' | 'pessoas' | 'solicitacoes'
  >('marcas');
  const [loadingCompany, setLoadingCompany] = useState(false);
  const [saving, setSaving] = useState(false);
  const contentPath =
    section === 'organizador'
      ? '/@search?portal_type=Edicao'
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
        setLoadingCompany(true);
        api(company['@id'])
          .then((data) => setCompanyContent(data.items || data['@items'] || []))
          .catch((reason: Error) => setNotice(reason.message))
          .finally(() => setLoadingCompany(false));
      }
    }
  }, [items, section]);

  useEffect(() => {
    if (section === 'empresa' || section === 'organizador') {
      api('/@search?portal_type=Edicao')
        .then((data) => {
          const found = data.items || data['@items'] || [];
          setEditions(found);
          setSelectedEdition((current) => current || found[0]?.UID || '');
        })
        .catch(() => setEditions([]));
    }
    if (section === 'pessoa') {
      api('/@minha-pessoa')
        .then((person) => setMyPerson(person['@id'] ? person : null))
        .catch((reason: Error) => setNotice(reason.message));
    }
  }, [section]);

  useEffect(() => {
    const edition = editions.find((item) => item.UID === selectedEdition);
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
          body: JSON.stringify({ email: values.email, edicao: values.edicao }),
        });
      }
      form.reset();
      setNotice(
        submitter === 'Pessoa' ? 'Convite enviado.' : 'Registro criado.',
      );
      refresh();
      if (selectedCompany['@id']) {
        const data = await api(selectedCompany['@id']);
        setCompanyContent(data.items || data['@items'] || []);
      }
    } catch (reason) {
      setNotice((reason as Error).message);
    } finally {
      setSaving(false);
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
      const data = await api(selectedCompany?.['@id'] || '');
      setCompanyContent(data.items || data['@items'] || []);
    } catch (reason) {
      setNotice((reason as Error).message);
    } finally {
      setSaving(false);
    }
  };

  const actionFor = (item: Item, action: string) =>
    api(`${item['@id']}/@workflow`, {
      method: 'POST',
      body: JSON.stringify({ action }),
    })
      .then(refresh)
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
      const data = await api('/@search?portal_type=Edicao');
      setEditions(data.items || data['@items'] || []);
    } catch (reason) {
      setNotice((reason as Error).message);
    } finally {
      setSaving(false);
    }
  };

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
                onClick={() => setSelectedTab('pessoas')}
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
            </div>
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
                        <select name="marca" required defaultValue="">
                          <option value="" disabled>
                            Selecione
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
                    <form className="action-form" onSubmit={addPersonToRequest}>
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
                                item.convite_estado === 'aceito',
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
