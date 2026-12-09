import React from 'react';
import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { AppShell } from './AppShell';

describe('AppShell', () => {
  it('renders the custom application navigation without Plone content controls', () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ items: [] }),
      }),
    );
    render(<AppShell />);

    expect(
      screen.getByRole('heading', { name: 'Espaço da empresa' }),
    ).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Nova marca' })).toBeTruthy();
    expect(
      screen.getByRole('button', { name: 'Convidar pessoa' }),
    ).toBeTruthy();
    expect(screen.queryByText('Adicionar item')).toBeNull();
    expect(screen.queryByText('Editar')).toBeNull();
  });
});
