import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReliabilityDashboard } from '@/pages/ReliabilityDashboard';
import * as endpoints from '@/services/endpoints';

describe('ReliabilityDashboard (Milestone 7)', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('renders reliability metrics, findings, provenance, and supports resolve/override', async () => {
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

    vi.spyOn(endpoints.reliabilityApi, 'getDashboard').mockResolvedValue({
      analysis_id: 'a-1',
      total_decisions_validated: 3,
      accept_count: 1,
      send_for_review_count: 1,
      abstain_count: 1,
      unsupported_accept_blocked: 1,
      invalid_source_references: 0,
      contradictions_detected: 0,
      stale_decisions_identified: 0,
      unresolved_critical_findings: 1,
      total_open_findings: 1,
    });

    vi.spyOn(endpoints.reliabilityApi, 'listFindings').mockResolvedValue([
      {
        id: 'f-1',
        analysis_id: 'a-1',
        requirement_id: 'r-1',
        decision_id: 'd-1',
        reason_code: 'UNSUPPORTED_ACCEPTANCE',
        severity: 'CRITICAL',
        explanation: 'Proposed ACCEPT lacked supporting evidence.',
        affected_documents: ['tender.pdf'],
        page_references: ['tender:p.1'],
        recommended_action: 'Upload valid supporting certificate.',
        resolution_status: 'OPEN',
        resolved_by_user_id: null,
        resolved_at: null,
        resolution_note: null,
        created_at: '2026-12-28T00:00:00Z',
      },
    ]);

    vi.spyOn(endpoints.reliabilityApi, 'listProvenance').mockResolvedValue([
      {
        id: 'p-1',
        analysis_id: 'a-1',
        decision_id: 'd-1',
        requirement_id: 'r-1',
        requirement_name: 'EMD Deposit Proof',
        tender_clause: 'EMD of INR 1,00,000 required',
        tender_source_page: 1,
        supporting_document: null,
        supporting_page: null,
        proposed_decision: 'ACCEPT',
        validated_decision: 'ABSTAIN',
        was_downgraded: true,
        downgrade_reason: 'Proposed ACCEPT had missing supporting evidence.',
        validation_checks: ['supporting_evidence_present'],
        failed_checks: ['supporting_evidence_present'],
        reason_codes: ['UNSUPPORTED_ACCEPTANCE'],
        rule_version: '1.0.0',
        human_override_decision: null,
        human_override_reason: null,
        human_override_at: null,
        created_at: '2026-12-28T00:00:00Z',
      },
    ]);

    const resolveSpy = vi.spyOn(endpoints.reliabilityApi, 'resolveFinding').mockResolvedValue({
      id: 'f-1',
      analysis_id: 'a-1',
      requirement_id: 'r-1',
      decision_id: 'd-1',
      reason_code: 'UNSUPPORTED_ACCEPTANCE',
      severity: 'CRITICAL',
      explanation: 'Proposed ACCEPT lacked supporting evidence.',
      affected_documents: ['tender.pdf'],
      page_references: ['tender:p.1'],
      recommended_action: 'Upload valid supporting certificate.',
      resolution_status: 'RESOLVED',
      resolved_by_user_id: 'u-1',
      resolved_at: '2026-12-28T01:00:00Z',
      resolution_note: 'Uploaded EMD receipt',
      created_at: '2026-12-28T00:00:00Z',
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const view = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ReliabilityDashboard />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(await view.findByText('UNSUPPORTED_ACCEPTANCE')).toBeInTheDocument();
    expect(await view.findByText('EMD Deposit Proof')).toBeInTheDocument();
    expect(await view.findByText(/Proposed ACCEPT had missing supporting evidence/i)).toBeInTheDocument();

    fireEvent.click(view.getByRole('button', { name: 'Resolve' }));
    fireEvent.change(view.getByPlaceholderText('Enter resolution note'), {
      target: { value: 'Uploaded EMD receipt' },
    });
    fireEvent.click(view.getByRole('button', { name: 'Save' }));

    await waitFor(() => {
      expect(resolveSpy).toHaveBeenCalledWith('f-1', {
        resolution_note: 'Uploaded EMD receipt',
      });
    });
  });
});

