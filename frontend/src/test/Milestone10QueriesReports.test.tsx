import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { PreBidQueries } from '@/pages/PreBidQueries';
import { Reports } from '@/pages/Reports';
import * as endpoints from '@/services/endpoints';

const MOCK_ANALYSIS = {
  id: 'a-1',
  user_id: 'u-1',
  business_profile_id: null,
  name: 'Smart Classroom Tender',
  tender_reference: 'GEM/2026/M10/01',
  procuring_department: 'NIC',
  notes: null,
  status: 'COMPLETED' as const,
  model_state: 'SYNTHETIC_FIXTURE_MODE',
  is_synthetic_fixture: true,
  created_at: '2026-12-28T00:00:00Z',
  updated_at: '2026-12-28T00:00:00Z',
};

describe('Milestone 10 — PreBidQueries & Reports UI', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(endpoints.analysesApi, 'list').mockResolvedValue({
      items: [MOCK_ANALYSIS],
      total: 1,
      skip: 0,
      limit: 50,
    });
  });

  it('renders PreBidQueries and approves a query', async () => {
    vi.spyOn(endpoints.prebidApi, 'list').mockResolvedValue([
      {
        id: 'q-1',
        analysis_id: 'a-1',
        requirement_id: 'r-1',
        corrigendum_id: null,
        issue_category: 'AMBIGUOUS_EXPERIENCE',
        exact_clause: '3 similar projects required.',
        source_document: 'tender.pdf',
        source_page: 4,
        ambiguity_summary: 'Unclear if aggregation is permitted.',
        why_needed: 'Prevents rejection.',
        draft_question: '[DRAFT] May projects be aggregated?',
        edited_question: null,
        potential_impact: 'Affects experience decision.',
        official_query_deadline: null,
        review_status: 'DRAFT',
        affected_by_amendment: false,
        created_at: '2026-12-28T00:00:00Z',
        updated_at: '2026-12-28T00:00:00Z',
      },
    ]);
    const approveSpy = vi.spyOn(endpoints.prebidApi, 'approve').mockResolvedValue({
      id: 'q-1',
      analysis_id: 'a-1',
      requirement_id: 'r-1',
      corrigendum_id: null,
      issue_category: 'AMBIGUOUS_EXPERIENCE',
      exact_clause: '3 similar projects required.',
      source_document: 'tender.pdf',
      source_page: 4,
      ambiguity_summary: 'Unclear if aggregation is permitted.',
      why_needed: 'Prevents rejection.',
      draft_question: '[DRAFT] May projects be aggregated?',
      edited_question: null,
      potential_impact: 'Affects experience decision.',
      official_query_deadline: null,
      review_status: 'APPROVED',
      affected_by_amendment: false,
      created_at: '2026-12-28T00:00:00Z',
      updated_at: '2026-12-28T00:00:00Z',
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const view = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <PreBidQueries />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(await view.findByText(/tender\.pdf \(p\.4\)/i)).toBeInTheDocument();
    fireEvent.click(view.getByRole('button', { name: 'Approve' }));
    await waitFor(() => expect(approveSpy).toHaveBeenCalledWith('q-1'));
  });

  it('renders Reports list, snapshot preview, and triggers CSV export', async () => {
    vi.spyOn(endpoints.reportsApi, 'list').mockResolvedValue([
      {
        id: 'rep-1',
        analysis_id: 'a-1',
        created_by_user_id: 'u-1',
        report_type: 'TENDER_READINESS',
        report_format: 'PDF',
        report_version: 1,
        generation_status: 'COMPLETED',
        file_checksum: 'abc',
        snapshot_json: {
          executive_summary: { tender_title: 'Smart Classroom Tender' },
          reliability_and_limitations: { model_state: 'SYNTHETIC_FIXTURE_MODE' },
          disclaimer: 'Advisory only.',
        },
        error_detail: null,
        created_at: '2026-12-28T00:00:00Z',
      },
    ]);
    const csvSpy = vi.spyOn(endpoints.reportsApi, 'exportCsvBlob').mockResolvedValue();

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const view = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <Reports />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(await view.findByText(/v1 · PDF/i)).toBeInTheDocument();
    expect(await view.findByText(/Advisory only/i)).toBeInTheDocument();
    fireEvent.click(view.getByRole('button', { name: /Compliance Matrix CSV/i }));
    await waitFor(() => expect(csvSpy).toHaveBeenCalledWith('a-1', 'compliance'));
  });
});

