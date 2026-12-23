import { describe, expect, it, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { LandingPage } from '@/pages/LandingPage';
import { LoginPage } from '@/pages/LoginPage';
import { RegisterPage } from '@/pages/RegisterPage';

vi.mock('@/services/api', () => ({
  api: {
    post: vi.fn(),
    get: vi.fn(),
  },
  ApiError: class extends Error {},
}));

describe('CareerIQ UI components & form validation', () => {
  it('renders LandingPage hero and sample testimonial transparency label', () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>
    );
    expect(screen.getByText(/career momentum/i)).toBeInTheDocument();
    expect(screen.getByText(/Sample Testimonials/i)).toBeInTheDocument();
  });

  it('validates LoginPage email and required password', async () => {
    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    );
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));
    await waitFor(() => {
      expect(screen.getByText(/enter a valid email/i)).toBeInTheDocument();
      expect(screen.getByText(/password is required/i)).toBeInTheDocument();
    });
  });

  it('validates RegisterPage password rules and student/experienced selector', async () => {
    render(
      <MemoryRouter>
        <RegisterPage />
      </MemoryRouter>
    );
    fireEvent.click(screen.getByRole('button', { name: /experienced pro/i }));
    fireEvent.change(screen.getByLabelText(/full name/i), { target: { value: 'Jordan Taylor' } });
    fireEvent.change(screen.getByLabelText(/email address/i), { target: { value: 'jordan@example.com' } });
    fireEvent.change(screen.getByLabelText(/password/i), { target: { value: 'onlyletters' } });
    fireEvent.click(screen.getByRole('button', { name: /create account/i }));
    await waitFor(() => {
      expect(screen.getByText(/include at least one number/i)).toBeInTheDocument();
    });
  });
});
