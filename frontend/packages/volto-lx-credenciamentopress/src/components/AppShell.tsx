import React, { useEffect, useState } from 'react';
import './app.less';

type Item = {
  '@id'?: string;
  title?: string;
  id?: string;
  review_state?: string;
  codigo?: string;
  nome_snapshot?: string;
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
      body.message || body.error || 'Não foi possível concluir a ação.',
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

function FormAction({
  label,
  endpoint,
  payload,
  onDone,
}: {
  label: string;
  endpoint: string;
  payload: Record<string, unknown>;
  onDone: () => void;
}) {
  const [open, setOpen] = useState(false);
  const [message, setMessage] = useState('');
  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      await api(endpoint, {
        method: 'POST',
        body: JSON.stringify({ ...payload, ...Object.fromEntries(form) }),
      });
      setMessage('Ação concluída.');
      setOpen(false);
      onDone();
    } catch (error) {
      setMessage((error as Error).message);
    }
  };
  return (
    <div className="action-form">
      <button type="button" onClick={() => setOpen(!open)}>
        {label}
      </button>
      {open && (
        <form onSubmit={submit}>
          <label>
            Nome
            <input name="title" required />
          </label>
          <label>
            E-mail
            <input name="email" type="email" />
          </label>
          <button type="submit">Salvar</button>
        </form>
      )}
      {message && <p role="status">{message}</p>}
    </div>
  );
}

export function AppShell() {
  const [notice, setNotice] = useState('');
  const [section, setSection] = useState<'empresa' | 'organizador' | 'pessoa'>(
    'empresa',
  );
  const contentPath =
    section === 'organizador'
      ? '/edicoes'
      : section === 'pessoa'
        ? '/@search?portal_type=Credencial&metadata_fields=review_state,codigo,nome_snapshot'
        : '/empresas';
  const { items, error, refresh } = useItems(contentPath);

  useEffect(() => {
    document.body.classList.add('credential-app-active');
    return () => document.body.classList.remove('credential-app-active');
  }, []);

  const actionFor = (item: Item, action: string) =>
    api(`${item['@id']}/${action}`, { method: 'POST', body: '{}' })
      .then(refresh)
      .catch((reason: Error) => setNotice(reason.message));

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
        {section === 'empresa' && (
          <div className="action-row">
            <FormAction
              label="Nova marca"
              endpoint="/empresas/@add"
              payload={{ '@type': 'Marca' }}
              onDone={refresh}
            />
            <FormAction
              label="Convidar pessoa"
              endpoint="/empresas/@convidar"
              payload={{}}
              onDone={refresh}
            />
            <FormAction
              label="Nova solicitação"
              endpoint="/empresas/@solicitacoes"
              payload={{}}
              onDone={refresh}
            />
          </div>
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
            <ItemList items={items} />
          </article>
          {section === 'organizador' && (
            <article>
              <h2>Análise por edição</h2>
              <p>
                Abra uma edição para revisar solicitações e decidir cada
                credencial individualmente.
              </p>
              {items.map((item, index) => (
                <div className="decision-row" key={item['@id'] || index}>
                  <strong>{item.title}</strong>
                  {item['@id'] && (
                    <>
                      <button
                        onClick={() => actionFor(item, '@workflow/approve')}
                      >
                        Aprovar
                      </button>
                      <button
                        className="secondary"
                        onClick={() => actionFor(item, '@workflow/reject')}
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
              <p>
                Seus dados e sua credencial ficam visíveis somente para você e
                para a organização.
              </p>
              <button
                className="secondary"
                onClick={() =>
                  api('/@sair-empresa', {
                    method: 'POST',
                    body: '{}',
                  }).catch((reason: Error) => setNotice(reason.message))
                }
              >
                Sair da empresa
              </button>
            </article>
          )}
        </div>
      </section>
      <footer>Credenciamento de Imprensa · Acesso seguro</footer>
    </main>
  );
}
