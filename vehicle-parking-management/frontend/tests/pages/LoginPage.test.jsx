import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { AuthContext } from '../../src/context/AuthContext';
import LoginPage from '../../src/pages/LoginPage';

function renderLogin(authOverrides = {}) {
  const value = {
    user: null,
    loading: false,
    isAuthenticated: false,
    login: vi.fn(),
    logout: vi.fn(),
    ...authOverrides,
  };
  return {
    ...render(
      <AuthContext.Provider value={value}>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </AuthContext.Provider>
    ),
    loginMock: value.login,
  };
}

describe('LoginPage', () => {
  it('shows validation errors on empty submission', () => {
    renderLogin();
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));
    expect(screen.getByText(/username must be at least 3 characters/i)).toBeInTheDocument();
    expect(screen.getByText(/password must be at least 8 characters/i)).toBeInTheDocument();
  });

  it('submits valid credentials and calls login', async () => {
    const loginMock = vi.fn().mockResolvedValue({ username: 'admin' });
    renderLogin({ login: loginMock });

    fireEvent.change(screen.getByLabelText(/username/i), {
      target: { value: 'admin' },
    });
    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'Admin@123456' },
    });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));

    await waitFor(() => {
      expect(loginMock).toHaveBeenCalledWith('admin', 'Admin@123456');
    });
  });

  it('displays API error when login fails', async () => {
    const loginMock = vi
      .fn()
      .mockRejectedValue(new Error('Invalid username or password.'));
    renderLogin({ login: loginMock });

    fireEvent.change(screen.getByLabelText(/username/i), {
      target: { value: 'admin' },
    });
    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'WrongPass123' },
    });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));

    expect(
      await screen.findByText(/invalid username or password/i)
    ).toBeInTheDocument();
  });
});
