import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ComplianceMatrix } from '@/pages/ComplianceMatrix';
import * as endpoints from '@/services/endpoints';

describe('ComplianceMatrix (Milestone 6)', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('renders compliance summary and real matrix rows', async () => {
    vi.spyOn(endpoints.analysesApi, 'list').mockResolvedValue({
      items: [
        {
          id: 'a-1',
          user_id: 'u-1',
          business_profile_id: null,
          name: 'Workstation Tender',
          tender_reference: 'GEM/2026/B/00421',
          procuring_department: 'DTE',
          notes: null,
          status: 'COMPLETED',
          model_state: 'SYNTHETIC_FIXTURE_MODE',
          is_synthetic_fixture: true,
          created_at: '2026-12-28T00:00:00Z',
          updated_at: '2026-12-28T00:00:00Z',
        },
      ],
      total: 1,
      skip: 0,
      limit: 50,
    });
    vi.spyOn(endpoints.complianceApi, 'summary').mockResolvedValue({
      analysis_id: 'a-1',
      is_synthetic_fixture: true,
      total_requirements: 2,
      accepted_count: 1,
      review_count: 1,
      abstained_count: 0,
      missing_evidence_count: 0,
      potential_disqualifications: 1,
      unresolved_contradictions: 0,
      disclaimer: 'Decision-support assessment only.',
    });
    vi.spyOn(endpoints.complianceApi, 'listMatrix').mockResolvedValue([
      {
        id: 'd-1',
        analysis_id: 'a-1',
        requirement_id: 'r-1',
        requirement_key: 'FINANCIAL_ELIGIBILITY.minimum_annual_turnover',
        requirement_name: 'Minimum Annual Turnover',
        category: 'FINANCIAL_ELIGIBILITY',
        tender_condition: 'INR 1.50 Crore',
        tender_source_document_id: 'doc-1',
        tender_source_page: 1,
        tender_source_text: 'Minimum Annual Turnover: INR 1.50 Crore',
        supporting_evidence_id: 'ev-1',
        supporting_document_id: 'doc-2',
        supporting_document_name: 'turnover.pdf',
        supporting_page: 1,
        extracted_evidence: 'Average Annual Turnover: INR 1.80 Crore',
        verification_result: 'FINANCIAL_ELIGIBILITY_PASSED',
        decision: 'ACCEPT',
        reason: 'Bidder turnover INR 1.80 Crore satisfies required INR 1.50 Crore.',
        recommended_action: null,
        validation_checks: ['turnover_threshold:PASSED'],
        unresolved_issues: [],
        is_synthetic_fixture: true,
        user_review_note: null,
        is_current: true,
        created_at: '2026-12-28T00:00:00Z',
      },
    ]);

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const view = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ComplianceMatrix />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(await view.findByText('Minimum Annual Turnover')).toBeInTheDocument();
    expect(await view.findByText(/turnover\.pdf \(p\.1\)/i)).toBeInTheDocument();
    expect(await view.findByText(/Decision-support assessment only/i)).toBeInTheDocument();
  });
});

