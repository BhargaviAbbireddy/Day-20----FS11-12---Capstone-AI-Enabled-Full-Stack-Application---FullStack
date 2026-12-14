import React, { useState } from 'react';
import { api } from '../api';
import type { TokenResponse } from '../types';

interface LoginViewProps {
  onSuccess: (auth: TokenResponse) => void;
}

export const LoginView: React.FC<LoginViewProps> = ({ onSuccess }) => {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res =
        mode === 'login'
          ? await api.login(email, password)
          : await api.register(name, email, password);
      onSuccess(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  const quickFill = (demoEmail: string) => {
    setMode('login');
    setEmail(demoEmail);
    setPassword('DemoPass#2026');
    setError(null);
  };

  return (
    <main className="auth-shell">
      <section className="auth-card" aria-labelledby="auth-heading">
        <div className="auth-brand">
          <span className="brand-badge">AI</span>
          <div>
            <h1 id="auth-heading">SupportDesk AI</h1>
            <p className="muted">IT &amp; Facilities Ticket Triage &amp; Knowledge Assistant</p>
          </div>
        </div>

        <div className="tab-switch" role="tablist" aria-label="Authentication mode">
          <button
            type="button"
            role="tab"
            id="tab-login"
            aria-selected={mode === 'login'}
            aria-controls="auth-form-panel"
            className={mode === 'login' ? 'tab-btn active' : 'tab-btn'}
            onClick={() => {
              setMode('login');
              setError(null);
            }}
          >
            Sign In
          </button>
          <button
            type="button"
            role="tab"
            id="tab-register"
            aria-selected={mode === 'register'}
            aria-controls="auth-form-panel"
            className={mode === 'register' ? 'tab-btn active' : 'tab-btn'}
            onClick={() => {
              setMode('register');
              setError(null);
            }}
          >
            Register Employee
          </button>
        </div>

        <div
          id="auth-form-panel"
          role="tabpanel"
          aria-labelledby={mode === 'login' ? 'tab-login' : 'tab-register'}
        >
          <form onSubmit={handleSubmit} className="stack-form">
          {mode === 'register' && (
            <div className="field">
              <label htmlFor="auth-name">Full Name</label>
              <input
                id="auth-name"
                type="text"
                required
                minLength={2}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Priya Nair"
              />
            </div>
          )}

          <div className="field">
            <label htmlFor="auth-email">Work Email</label>
            <input
              id="auth-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="ananya@demo.local"
            />
          </div>

          <div className="field">
            <label htmlFor="auth-password">Password</label>
            <input
              id="auth-password"
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
            />
          </div>

          {error && (
            <div className="alert error" role="alert">
              {error}
            </div>
          )}

          <button type="submit" className="btn btn-primary full-width" disabled={loading}>
            {loading ? 'Signing in...' : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
          </form>
        </div>

        <div className="demo-box">
          <p className="demo-title">Synthetic Demo Personas (Local Training Data Only)</p>
          <div className="demo-actions">
            <button
              type="button"
              className="btn btn-outline"
              onClick={() => quickFill('ananya@demo.local')}
            >
              Fill Employee (Ananya)
            </button>
            <button
              type="button"
              className="btn btn-outline"
              onClick={() => quickFill('vikram@demo.local')}
            >
              Fill Agent (Vikram)
            </button>
          </div>
        </div>
      </section>
    </main>
  );
};
