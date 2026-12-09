import React from 'react';
import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { AppShell } from './AppShell';

describe('AppShell', () => {
  it('renders the company workspace without Plone content controls', async () => {
    const mockFetch = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          items: [
            {
              '@id': '/empresas/exemplo',
              UID: 'empresa-1',
              title: 'Empresa exemplo',
            },
          ],
        }),
      })
      .mockResolvedValue({
        ok: true,
        json: async () => ({
          items: [],
          representantes: [
            {
              userid: 'rep-1',
              email: 'rep@example.com',
              title: 'Representante',
            },
          ],
          convites: [],
        }),
      });
    vi.stubGlobal('fetch', mockFetch);
    render(<AppShell />);

    expect(
      screen.getByRole('heading', { name: 'Espaço da empresa' }),
    ).toBeTruthy();
    expect(
      await screen.findByRole('heading', { name: 'Cadastrar marca' }),
    ).toBeTruthy();
    expect(screen.getByRole('tab', { name: 'Pessoas' })).toBeTruthy();
    expect(screen.getByRole('tab', { name: 'Solicitações' })).toBeTruthy();
    expect(screen.getByRole('tab', { name: 'Representantes' })).toBeTruthy();
    expect(screen.queryByText('Adicionar item')).toBeNull();
    expect(screen.queryByText('Editar')).toBeNull();

    fireEvent.change(screen.getByLabelText('Nome da marca'), {
      target: { value: 'G1' },
    });
    fireEvent.change(screen.getByLabelText('Tipo de veículo'), {
      target: { value: 'site' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Salvar' }));

    await waitFor(() =>
      expect(mockFetch).toHaveBeenCalledWith(
        '/empresas/exemplo',
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({
            '@type': 'Marca',
            title: 'G1',
            tipo: 'site',
          }),
        }),
      ),
    );
    fireEvent.click(screen.getByRole('tab', { name: 'Representantes' }));
    expect(
      await screen.findByRole('heading', { name: 'Convidar representante' }),
    ).toBeTruthy();
    expect(screen.getByText('rep@example.com')).toBeTruthy();
  });

  it('loads an edition review and offers per-person decisions', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const path = String(input);
        const body = path.includes('@credenciais')
          ? {
              items: [
                {
                  '@id': '/empresas/e/solicitacao/c',
                  UID: 'credential-1',
                  nome_snapshot: 'Repórter',
                  review_state: 'pendente',
                },
              ],
            }
          : path.includes('portal_type=Edicao')
            ? {
                items: [
                  {
                    '@id': '/edicoes/evento',
                    UID: 'edition-1',
                    title: 'Edição anual',
                    review_state: 'aberta',
                  },
                ],
              }
            : { items: [] };
        return { ok: true, json: async () => body };
      }),
    );
    render(<AppShell />);
    fireEvent.click(screen.getByRole('button', { name: 'Organizador' }));

    expect(
      await screen.findByText(
        'Credenciais pendentes que você tem permissão para analisar.',
      ),
    ).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Criar edição' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Abrir' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Encerrar' })).toBeTruthy();
    expect(await screen.findByText('Repórter')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Aprovar' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Rejeitar' })).toBeTruthy();
  });

  it('loads the current person profile and provides the edit form', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const path = String(input);
        const body = path.includes('@minha-pessoa')
          ? {
              '@id': '/empresas/e/pessoa',
              title: 'Pessoa credenciada',
              funcao: 'Repórter',
              credenciais: [
                {
                  '@id': '/empresas/e/solicitacao/c',
                  nome_snapshot: 'Pessoa credenciada',
                  codigo: '2027-0001',
                  review_state: 'aprovada',
                },
              ],
            }
          : { items: [] };
        return { ok: true, json: async () => body };
      }),
    );
    render(<AppShell />);
    fireEvent.click(screen.getByRole('button', { name: 'Minha credencial' }));

    expect(await screen.findByDisplayValue('Pessoa credenciada')).toBeTruthy();
    expect(await screen.findByText('2027-0001', { exact: false })).toBeTruthy();
    expect(screen.getByDisplayValue('Repórter')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Salvar perfil' })).toBeTruthy();
    expect(
      screen.getByRole('button', { name: 'Sair da empresa' }),
    ).toBeTruthy();
  });
});
