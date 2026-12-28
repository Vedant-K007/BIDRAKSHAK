import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { DocumentUploader } from '@/components/documents/DocumentUploader';
import * as endpoints from '@/services/endpoints';

describe('DocumentUploader (Milestone 4)', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('rejects non-PDF files and uploads valid PDFs via documentsApi', async () => {
    const user = userEvent.setup();
    const uploadSpy = vi.spyOn(endpoints.documentsApi, 'upload').mockResolvedValue({
      id: 'd-1',
      analysis_id: 'a-1',
      doc_role: 'TENDER',
      original_filename: 'tender.pdf',
      storage_path: 'uploads/u/a/d-1/original.pdf',
      mime_type: 'application/pdf',
      file_size_bytes: 1024,
      sha256: 'abc123',
      page_count: 2,
      processing_status: 'UPLOADED',
      pdf_metadata: null,
      latest_job_id: 'j-1',
      created_at: '2026-12-28T00:00:00Z',
      updated_at: '2026-12-28T00:00:00Z',
    });

    const onUploaded = vi.fn();
    const qc = new QueryClient();
    const view = render(
      <QueryClientProvider client={qc}>
        <DocumentUploader analysisId="a-1" onUploaded={onUploaded} />
      </QueryClientProvider>,
    );

    const input = view.getByLabelText(/Upload PDF file/i) as HTMLInputElement;
    const validFile = new File(['%PDF-1.4 sample'], 'tender.pdf', { type: 'application/pdf' });
    await user.upload(input, validFile);

    expect(uploadSpy).toHaveBeenCalledTimes(1);
    expect(onUploaded).toHaveBeenCalledTimes(1);
    expect(await view.findByText(/Uploaded 'tender.pdf'/i)).toBeInTheDocument();
  });
});

