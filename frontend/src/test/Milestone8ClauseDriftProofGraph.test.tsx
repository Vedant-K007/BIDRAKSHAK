import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ClauseDrift } from '@/pages/ClauseDrift';
import { ProofGraph } from '@/pages/ProofGraph';
import * as endpoints from '@/services/endpoints';

const MOCK_ANALYSIS = {
  id: 'a-1',
  user_id: 'u-1',
  business_profile_id: null,
  name: 'Cloud Server Tender',
  tender_reference: 'GEM/2026/M8/01',
  procuring_department: 'NIC',
  notes: null,
  status: 'COMPLETED' as const,
  model_state: 'SYNTHETIC_FIXTURE_MODE',
  is_synthetic_fixture: true,
  created_at: '2026-12-28T00:00:00Z',
  updated_at: '2026-12-28T00:00:00Z',
};

describe('Milestone 8 — ClauseDrift & ProofGraph UI', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(endpoints.analysesApi, 'list').mockResolvedValue({
      items: [MOCK_ANALYSIS],
      total: 1,
      skip: 0,
      limit: 50,
    });
  });

  it('renders ClauseDrift version timeline, side-by-side diffs, and re-evaluates stale decisions', async () => {
    vi.spyOn(endpoints.analysesApi, 'listDocuments').mockResolvedValue([]);
    vi.spyOn(endpoints.clausedriftApi, 'listVersions').mockResolvedValue([
      {
        id: 'v-1',
        analysis_id: 'a-1',
        document_id: 'doc-1',
        version_identifier: 'v1.0',
        version_type: 'ORIGINAL_TENDER',
        source_filename: 'original.pdf',
        document_hash: 'abc',
        page_count: 5,
        processing_status: 'COMPLETED',
        previous_version_id: null,
        precedence_status: 'ESTABLISHED',
        supersession_note: null,
        clause_count: 2,
        created_at: '2026-12-28T00:00:00Z',
      },
      {
        id: 'v-2',
        analysis_id: 'a-1',
        document_id: 'doc-2',
        version_identifier: 'v1.1-CORR1',
        version_type: 'CORRIGENDUM',
        source_filename: 'corr1.pdf',
        document_hash: 'def',
        page_count: 2,
        processing_status: 'COMPLETED',
        previous_version_id: 'v-1',
        precedence_status: 'ESTABLISHED',
        supersession_note: 'Supersedes v1.0',
        clause_count: 2,
        created_at: '2026-12-28T01:00:00Z',
      },
    ]);
    vi.spyOn(endpoints.clausedriftApi, 'listDiffs').mockResolvedValue([
      {
        id: 'diff-1',
        analysis_id: 'a-1',
        base_version_id: 'v-1',
        target_version_id: 'v-2',
        previous_clause_id: 'c-1',
        new_clause_id: 'c-2',
        change_classification: 'MODIFIED',
        previous_text: 'Minimum annual turnover of INR 1.50 Crore.',
        new_text: 'Minimum annual turnover of INR 3.00 Crore.',
        previous_source_page: 3,
        new_source_page: 1,
        change_summary: 'Clause 2.1 modified between p.3 and p.1.',
        changed_values: {},
        impacted_category: 'TURNOVER',
        affected_requirement_id: 'r-1',
        affected_decision_id: 'd-1',
        stale_decision_flagged: true,
        precedence_status: 'CLEAR',
        review_status: 'PENDING',
        reviewer_note: null,
        created_at: '2026-12-28T01:00:00Z',
      },
    ]);
    vi.spyOn(endpoints.clausedriftApi, 'listAffectedRequirements').mockResolvedValue([
      {
        diff_id: 'diff-1',
        requirement_id: 'r-1',
        requirement_name: 'Minimum Annual Turnover',
        category: 'FINANCIAL_ELIGIBILITY',
        change_classification: 'MODIFIED',
        stale_decision_flagged: true,
        previous_decision: 'ACCEPT',
        current_decision: 'ACCEPT',
        review_status: 'PENDING',
      },
    ]);
    const reevalSpy = vi.spyOn(endpoints.clausedriftApi, 'reevaluateDiff').mockResolvedValue({
      id: 'diff-1',
      analysis_id: 'a-1',
      base_version_id: 'v-1',
      target_version_id: 'v-2',
      previous_clause_id: 'c-1',
      new_clause_id: 'c-2',
      change_classification: 'MODIFIED',
      previous_text: 'Minimum annual turnover of INR 1.50 Crore.',
      new_text: 'Minimum annual turnover of INR 3.00 Crore.',
      previous_source_page: 3,
      new_source_page: 1,
      change_summary: 'Clause 2.1 modified between p.3 and p.1.',
      changed_values: {},
      impacted_category: 'TURNOVER',
      affected_requirement_id: 'r-1',
      affected_decision_id: 'd-2',
      stale_decision_flagged: false,
      precedence_status: 'CLEAR',
      review_status: 'RE_EVALUATED',
      reviewer_note: null,
      created_at: '2026-12-28T01:00:00Z',
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const view = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ClauseDrift />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(await view.findByText('Minimum annual turnover of INR 1.50 Crore.')).toBeInTheDocument();
    expect(await view.findByText('Minimum annual turnover of INR 3.00 Crore.')).toBeInTheDocument();
    expect(await view.findByText('Stale Decision')).toBeInTheDocument();

    fireEvent.click(view.getByRole('button', { name: 'Re-evaluate' }));
    await waitFor(() => {
      expect(reevalSpy).toHaveBeenCalledWith('diff-1');
    });
  });

  it('renders ProofGraph nodes and opens Evidence Inspection Panel on selection', async () => {
    vi.spyOn(endpoints.proofgraphApi, 'getGraph').mockResolvedValue({
      analysis_id: 'a-1',
      nodes: [
        {
          id: 'n-1',
          analysis_id: 'a-1',
          node_type: 'REQUIREMENT',
          record_id: 'r-1',
          label: 'Minimum Annual Turnover',
          source_document_id: 'doc-1',
          source_document_name: 'original.pdf',
          page_number: 3,
          status: 'EXTRACTED',
          metadata_json: { category: 'FINANCIAL_ELIGIBILITY' },
          created_at: '2026-12-28T00:00:00Z',
        },
        {
          id: 'n-2',
          analysis_id: 'a-1',
          node_type: 'COMPLIANCE_DECISION',
          record_id: 'd-1',
          label: 'Decision: SEND_FOR_REVIEW',
          source_document_id: null,
          source_document_name: null,
          page_number: null,
          status: 'SEND_FOR_REVIEW',
          metadata_json: { reason: 'Amended by corrigendum' },
          created_at: '2026-12-28T00:00:00Z',
        },
      ],
      edges: [
        {
          id: 'e-1',
          analysis_id: 'a-1',
          source_node_id: 'n-1',
          target_node_id: 'n-2',
          relationship_type: 'PRODUCED_DECISION',
          supporting_reference: 'CLAUSEDRIFT_REEVALUATED',
          created_at: '2026-12-28T00:00:00Z',
        },
      ],
      node_count: 2,
      edge_count: 1,
      node_counts_by_type: { REQUIREMENT: 1, COMPLIANCE_DECISION: 1 },
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const view = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ProofGraph />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    fireEvent.click(await view.findByRole('button', { name: 'Switch to List View' }));
    const row = await view.findByText('Minimum Annual Turnover');
    fireEvent.click(row);

    expect(await view.findByRole('link', { name: /original\.pdf \(p\.3\)/i })).toBeInTheDocument();
    expect(await view.findByText('PRODUCED_DECISION')).toBeInTheDocument();
  });
});
