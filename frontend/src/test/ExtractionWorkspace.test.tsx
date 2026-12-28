import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AnalysisWorkspace } from '@/pages/AnalysisWorkspace';
import * as endpoints from '@/services/endpoints';

describe('AnalysisWorkspace Extraction UI (Milestone 5)', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('displays extracted requirements and synthetic fixture disclosure', async () => {
    vi.spyOn(endpoints.analysesApi, 'get').mockResolvedValue({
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
    });
    vi.spyOn(endpoints.analysesApi, 'listDocuments').mockResolvedValue([]);
    vi.spyOn(endpoints.jobsApi, 'listForAnalysis').mockResolvedValue([]);
    vi.spyOn(endpoints.extractionApi, 'stats').mockResolvedValue({
      analysis_id: 'a-1',
      is_synthetic_fixture: true,
      total_pages: 2,
      pages_succeeded: 2,
      pages_failed: 0,
      total_requirements: 1,
      counts_by_status: { EXTRACTED: 1 },
      counts_by_category: { EMD_SECURITY: 1 },
    });
    vi.spyOn(endpoints.extractionApi, 'listRequirements').mockResolvedValue([
      {
        id: 'r-1',
        analysis_id: 'a-1',
        requirement_key: 'EMD_SECURITY.emd_amount',
        category: 'EMD_SECURITY',
        requirement_name: 'Emd Amount',
        extracted_value: 'INR 2,50,000',
        normalized_value: { raw_text: 'INR 2,50,000', amount_inr: 250000 },
        source_document_id: 'd-1',
        raw_inference_id: 'raw-1',
        source_page: 1,
        source_text: 'EMD Amount: INR 2,50,000',
        extraction_status: 'EXTRACTED',
        evidence_type: 'EXPLICIT',
        model_version: 'SYNTHETIC_FIXTURE_NOT_PATRAM',
        validation_status: 'SCHEMA_VALIDATED',
        review_flag: false,
        user_correction_note: null,
        created_at: '2026-12-28T00:00:00Z',
        updated_at: '2026-12-28T00:00:00Z',
      },
    ]);
    vi.spyOn(endpoints.extractionApi, 'listRawOutputs').mockResolvedValue([]);

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const view = render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={['/analyses/a-1']}>
          <Routes>
            <Route path="/analyses/:analysisId" element={<AnalysisWorkspace />} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(await view.findByText(/SYNTHETIC FIXTURE MODE:/i)).toBeInTheDocument();
    expect(await view.findByText('Emd Amount')).toBeInTheDocument();
    expect(await view.findAllByText('INR 2,50,000')).toHaveLength(2);
  });
});

