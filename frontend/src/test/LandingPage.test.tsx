import { describe, expect, it } from 'vitest';
import { fireEvent, render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { LandingPage } from '@/pages/LandingPage';

describe('Public Landing Page (BidSpline-inspired)', () => {
  it('renders hero, interactive product preview, and Zero Silent Errors section', () => {
    const view = render(
      <MemoryRouter initialEntries={['/home']}>
        <LandingPage />
      </MemoryRouter>,
    );

    expect(view.getByText(/Know what could get/i)).toBeInTheDocument();
    expect(view.getByText(/Every requirement\. Every document\. Every decision\./i)).toBeInTheDocument();
    expect(view.getByText(/BR-DEMO-2026-0142/i)).toBeInTheDocument();

    // Click EMD requirement in interactive preview
    fireEvent.click(view.getByText('Earnest Money Deposit (EMD)'));
    expect(
      view.getByText(/Mandatory EMD payment receipt or exemption certificate is missing/i),
    ).toBeInTheDocument();

    // Zero Silent Errors interactive transition
    fireEvent.click(view.getByRole('button', { name: /3\. Verified Receipt/i }));
    expect(
      view.getByText(/Verified NEFT receipt for ₹2,00,000 on p\.1 satisfies Clause 5\.1/i),
    ).toBeInTheDocument();
  });
});

