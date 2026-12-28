import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from '@/contexts/AuthContext';
import { AppRoutes } from '@/App';
import { tokenStorage } from '@/services/apiClient';
import * as endpoints from '@/services/endpoints';

function renderWithRouter(initialEntries: string[] = ['/']) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter initialEntries={initialEntries}>
          <AppRoutes />
        </MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  );
}

describe('BidRakshak AI Frontend (Milestone 3)', () => {
  beforeEach(() => {
    tokenStorage.clear();
    vi.restoreAllMocks();
  });

  it('redirects unauthenticated users from protected route to Login', async () => {
    const view = renderWithRouter(['/']);
    expect(await view.findByText(/Sign in to BidRakshak AI/i)).toBeInTheDocument();
  });

  it('renders Register page and validates fields', async () => {
    const user = userEvent.setup();
    const view = renderWithRouter(['/register']);
    expect(await view.findByText(/Create MSME Account/i)).toBeInTheDocument();

    await user.click(view.getByRole('button', { name: /Create account/i }));
    expect(await view.findByText(/Full name must be at least 2 characters/i)).toBeInTheDocument();
  });

  it('logs in via backend API and loads Dashboard with real analyses', async () => {
    const user = userEvent.setup();
    vi.spyOn(endpoints.authApi, 'login').mockResolvedValue({
      access_token: 'acc-123',
      refresh_token: 'ref-123',
      token_type: 'bearer',
      expires_in_minutes: 30,
    });
    vi.spyOn(endpoints.authApi, 'me').mockResolvedValue({
      id: 'u-1',
      email: 'msme@example.com',
      full_name: 'Asha Enterprises',
      is_active: true,
      created_at: '2026-12-28T00:00:00Z',
    });
    vi.spyOn(endpoints.analysesApi, 'list').mockResolvedValue({
      items: [
        {
          id: 'a-1',
          user_id: 'u-1',
          business_profile_id: null,
          name: 'GeM Workstation Tender',
          tender_reference: 'GEM/2026/B/00421',
          procuring_department: 'DTE',
          notes: null,
          status: 'DRAFT',
          model_state: 'PATRAM_UNAVAILABLE',
          is_synthetic_fixture: false,
          created_at: '2026-12-28T00:00:00Z',
          updated_at: '2026-12-28T00:00:00Z',
        },
      ],
      total: 1,
      skip: 0,
      limit: 50,
    });
    vi.spyOn(endpoints.dashboardApi, 'overview').mockResolvedValue({
      total_analyses: 1,
      active_processing: 0,
      completed_analyses: 0,
      critical_risks: 0,
      pending_reviews: 0,
      documents_processed: 0,
    });
    vi.spyOn(endpoints.dashboardApi, 'recentAnalyses').mockResolvedValue({
      items: [
        {
          id: 'a-1',
          name: 'GeM Workstation Tender',
          tender_reference: 'GEM/2026/B/00421',
          procuring_department: 'DTE',
          status: 'DRAFT',
          model_state: 'PATRAM_UNAVAILABLE',
          document_count: 0,
          requirement_count: 0,
          critical_risk_count: 0,
          accept_count: 0,
          review_count: 0,
          abstain_count: 0,
          created_at: '2026-12-28T00:00:00Z',
          updated_at: '2026-12-28T00:00:00Z',
        },
      ],
      total: 1,
    });
    vi.spyOn(endpoints.dashboardApi, 'actionItems').mockResolvedValue([]);
    vi.spyOn(endpoints.dashboardApi, 'activity').mockResolvedValue([]);
    vi.spyOn(endpoints.dashboardApi, 'readiness').mockResolvedValue({
      analysis_id: 'a-1',
      analysis_name: 'GeM Workstation Tender',
      total_requirements: 0,
      accept_count: 0,
      send_for_review_count: 0,
      abstain_count: 0,
      unresolved_mandatory_count: 0,
      missing_supporting_docs: 0,
      disclaimer: 'Readiness indicators summarize the current evidence assessment. They do not guarantee tender acceptance.',
    });
    vi.spyOn(endpoints.systemApi, 'modelStatus').mockResolvedValue({
      state: 'PATRAM_UNAVAILABLE',
      model_id: 'bharatgenai/Patram1.5-7B',
      backend: 'transformers',
      cuda_available: false,
      hf_token_configured: false,
      vllm_reachable: false,
      blockers: ['CUDA unavailable'],
    });

    const view = renderWithRouter(['/login']);
    await user.type(view.getByLabelText(/Email Address/i), 'msme@example.com');
    await user.type(view.getByLabelText(/^Password$/i), 'StrongPassword123');
    await user.click(view.getByRole('button', { name: /Sign in/i }));

    expect(await view.findByText(/Your Procurement Intelligence Center/i)).toBeInTheDocument();
    expect(await view.findByRole('link', { name: 'GeM Workstation Tender' })).toBeInTheDocument();
  });

  it('creates an analysis on NewAnalysis page and navigates to workspace', async () => {
    const user = userEvent.setup();
    tokenStorage.setTokens('acc-123', 'ref-123');

    vi.spyOn(endpoints.authApi, 'me').mockResolvedValue({
      id: 'u-1',
      email: 'msme@example.com',
      full_name: 'Asha Enterprises',
      is_active: true,
      created_at: '2026-12-28T00:00:00Z',
    });
    vi.spyOn(endpoints.systemApi, 'modelStatus').mockResolvedValue({
      state: 'PATRAM_UNAVAILABLE',
      model_id: 'bharatgenai/Patram1.5-7B',
      backend: 'transformers',
      cuda_available: false,
      hf_token_configured: false,
      vllm_reachable: false,
      blockers: [],
    });
    const createdAnalysis = {
      id: 'a-99',
      user_id: 'u-1',
      business_profile_id: null,
      name: 'Solar Pump Tender',
      tender_reference: 'SOLAR/2026/01',
      procuring_department: 'Energy Dept',
      notes: null,
      status: 'DRAFT' as const,
      model_state: 'PATRAM_UNAVAILABLE',
      is_synthetic_fixture: false,
      created_at: '2026-12-28T00:00:00Z',
      updated_at: '2026-12-28T00:00:00Z',
    };
    const createSpy = vi.spyOn(endpoints.analysesApi, 'create').mockResolvedValue(createdAnalysis);
    vi.spyOn(endpoints.analysesApi, 'get').mockResolvedValue(createdAnalysis);
    vi.spyOn(endpoints.analysesApi, 'listDocuments').mockResolvedValue([]);

    const view = renderWithRouter(['/analyses/new']);
    await user.type(await view.findByLabelText(/Analysis Name/i), 'Solar Pump Tender');
    await user.type(view.getByLabelText(/Tender Reference Number/i), 'SOLAR/2026/01');
    await user.click(view.getByRole('button', { name: /Create Analysis/i }));

    expect(createSpy).toHaveBeenCalledTimes(1);
    expect(await view.findByText('Solar Pump Tender')).toBeInTheDocument();
  });
});
