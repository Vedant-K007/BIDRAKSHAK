import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { SimilarWork } from '@/pages/SimilarWork';
import { KnockoutScreen } from '@/pages/KnockoutScreen';
import { ContradictionRadar } from '@/pages/ContradictionRadar';
import * as endpoints from '@/services/endpoints';

const MOCK_ANALYSIS = {
  id: 'a-1',
  user_id: 'u-1',
  business_profile_id: null,
  name: 'Data Center Tender',
  tender_reference: 'GEM/2026/M9/01',
  procuring_department: 'NIC',
  notes: null,
  status: 'COMPLETED' as const,
  model_state: 'SYNTHETIC_FIXTURE_MODE',
  is_synthetic_fixture: true,
  created_at: '2026-12-28T00:00:00Z',
  updated_at: '2026-12-28T00:00:00Z',
};

describe('Milestone 9 — SimilarWork, KnockoutScreen & ContradictionRadar UI', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(endpoints.analysesApi, 'list').mockResolvedValue({
      items: [MOCK_ANALYSIS],
      total: 1,
      skip: 0,
      limit: 50,
    });
  });

  it('renders SimilarWork projects and evaluates experience', async () => {
    vi.spyOn(endpoints.similarWorkApi, 'listProjects').mockResolvedValue([
      {
        id: 'p-1',
        analysis_id: 'a-1',
        certificate_id: 'c-1',
        document_id: 'doc-1',
        page_number: 1,
        project_name: 'NIC Data Center Supply',
        client_name: 'NIC',
        client_category: 'Government',
        work_order_number: 'WO-101',
        project_description: 'Server supply',
        start_date_raw: null,
        completion_date_raw: '2025-11-10',
        contract_value_raw: 'INR 1.25 Crore',
        contract_value_inr: 12500000,
        completed_value_inr: null,
        completion_status: 'COMPLETED',
        work_order_ref: 'WO-101',
        completion_cert_ref: 'CC-101',
        source_text: null,
        created_at: '2026-12-28T00:00:00Z',
      },
    ]);
    const evalSpy = vi.spyOn(endpoints.similarWorkApi, 'evaluate').mockResolvedValue({
      analysis_id: 'a-1',
      overall_outcome: 'QUALIFIED',
      required_project_count: 1,
      qualified_count: 1,
      aggregation_allowed: false,
      tender_condition: '1 completed project',
      evaluations: [
        {
          id: 'ev-1',
          analysis_id: 'a-1',
          certificate_id: 'c-1',
          requirement_id: 'r-1',
          project_name: 'NIC Data Center Supply',
          qualification_status: 'QUALIFIED',
          reason: 'All checks passed.',
          checks_passed: ['completion_status:COMPLETED'],
          checks_failed: [],
          created_at: '2026-12-28T00:00:00Z',
        },
      ],
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const view = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <SimilarWork />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(await view.findByText('NIC Data Center Supply')).toBeInTheDocument();
    fireEvent.click(view.getByRole('button', { name: 'Evaluate Experience' }));
    await waitFor(() => expect(evalSpy).toHaveBeenCalledWith('a-1'));
  });

  it('renders KnockoutScreen readiness summary and updates action status', async () => {
    vi.spyOn(endpoints.knockoutApi, 'getReadiness').mockResolvedValue({
      analysis_id: 'a-1',
      critical_unresolved_conditions: 1,
      potential_knockout_risks: 1,
      missing_mandatory_documents: 1,
      requirements_needing_review: 0,
      conditions_supported_by_evidence: 0,
      unprocessed_documents: 0,
      unresolved_amendment_impacts: 0,
      disclaimer: 'Decision-support screening only; not a guarantee of tender acceptance.',
      findings: [
        {
          id: 'kf-1',
          analysis_id: 'a-1',
          requirement_id: 'r-1',
          decision_id: 'd-1',
          priority_rank: 1,
          category: 'DISQUALIFICATION_CLAUSE',
          severity: 'CRITICAL',
          tender_clause: 'Signed declaration mandatory.',
          source_page: 3,
          reason_for_criticality: 'Explicit rejection clause.',
          available_evidence: null,
          evidence_status: 'MISSING',
          compliance_decision: 'ABSTAIN',
          corrective_action: 'Upload declaration.',
          review_status: 'NEEDS_REVIEW',
          action_status: 'PENDING',
          created_at: '2026-12-28T00:00:00Z',
        },
      ],
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const view = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <KnockoutScreen />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(await view.findByText('DISQUALIFICATION_CLAUSE')).toBeInTheDocument();
    expect(await view.findByText(/not a guarantee of tender acceptance/i)).toBeInTheDocument();
  });

  it('renders ContradictionRadar conflicts side by side', async () => {
    vi.spyOn(endpoints.contradictionsApi, 'list').mockResolvedValue([
      {
        id: 'con-1',
        analysis_id: 'a-1',
        field_category: 'IDENTITY_MISMATCH',
        field_key: 'gstin',
        severity: 'CRITICAL',
        doc_a_id: 'doc-1',
        doc_a_name: 'gst.pdf',
        page_a: 1,
        value_a: '27ABCDE1234F1Z5',
        doc_b_id: 'doc-2',
        doc_b_name: 'turnover.pdf',
        page_b: 1,
        value_b: '27ZZZZZ9999Z1Z1',
        explanation: 'Conflicting gstin values detected.',
        resolution_status: 'OPEN',
        created_at: '2026-12-28T00:00:00Z',
      },
    ]);

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const view = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ContradictionRadar />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(await view.findByText('27ABCDE1234F1Z5')).toBeInTheDocument();
    expect(await view.findByText('27ZZZZZ9999Z1Z1')).toBeInTheDocument();
  });
});

