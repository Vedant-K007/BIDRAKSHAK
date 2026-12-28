import { useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  Download,
  FileText,
  Flag,
  Play,
  RefreshCw,
  Search,
  Sparkles,
  Trash2,
} from 'lucide-react';
import { analysesApi, documentsApi, extractionApi, jobsApi } from '@/services/endpoints';
import { extractApiError } from '@/services/apiClient';
import { ErrorAlert, LoadingState, PageHeader } from '@/components/common/StateFeedback';
import { StatusBadge } from '@/components/common/StatusBadge';
import { DocumentUploader } from '@/components/documents/DocumentUploader';
import type { DocumentResponse, ProcessingJobResponse, TenderRequirementResponse } from '@/types/api';

const ACTIVE_JOB_STATES = new Set([
  'UPLOADED',
  'VALIDATING',
  'EXTRACTING_METADATA',
  'PROCESSING_PAGES',
  'RENDERING_PAGES',
]);

export function AnalysisWorkspace() {
  const { analysisId = '' } = useParams();
  const queryClient = useQueryClient();
  const [selectedDocId, setSelectedDocId] = useState<string | null>(null);
  const [pageNumber, setPageNumber] = useState<number>(1);
  const [pageImageUrl, setPageImageUrl] = useState<string | null>(null);
  const [imageError, setImageError] = useState<string | null>(null);
  const [zoomPct, setZoomPct] = useState<number>(100);
  const [reqSearch, setReqSearch] = useState('');
  const [reqStatusFilter, setReqStatusFilter] = useState('');
  const [selectedReq, setSelectedReq] = useState<TenderRequirementResponse | null>(null);
  const [extractError, setExtractError] = useState<string | null>(null);

  const analysisQuery = useQuery({
    queryKey: ['analyses', 'detail', analysisId],
    queryFn: () => analysesApi.get(analysisId),
    enabled: Boolean(analysisId),
  });

  const docsQuery = useQuery({
    queryKey: ['analyses', 'documents', analysisId],
    queryFn: () => analysesApi.listDocuments(analysisId),
    enabled: Boolean(analysisId),
  });

  const jobsQuery = useQuery({
    queryKey: ['analyses', 'jobs', analysisId],
    queryFn: () => jobsApi.listForAnalysis(analysisId),
    enabled: Boolean(analysisId),
    refetchInterval: (query) => {
      const jobs = query.state.data || [];
      return jobs.some((j) => ACTIVE_JOB_STATES.has(j.status)) ? 1500 : false;
    },
  });

  const reqsQuery = useQuery({
    queryKey: ['analyses', 'requirements', analysisId],
    queryFn: () => extractionApi.listRequirements(analysisId),
    enabled: Boolean(analysisId),
  });

  const statsQuery = useQuery({
    queryKey: ['analyses', 'extraction-stats', analysisId],
    queryFn: () => extractionApi.stats(analysisId),
    enabled: Boolean(analysisId),
  });

  const rawQuery = useQuery({
    queryKey: ['analyses', 'raw-outputs', analysisId],
    queryFn: () => extractionApi.listRawOutputs(analysisId),
    enabled: Boolean(analysisId),
  });

  const docs = docsQuery.data || [];
  const jobs = jobsQuery.data || [];
  const requirements = reqsQuery.data || [];
  const activeDoc: DocumentResponse | undefined =
    docs.find((d) => d.id === selectedDocId) || docs[0];

  useEffect(() => {
    if (activeDoc && !selectedDocId) {
      setSelectedDocId(activeDoc.id);
    }
  }, [activeDoc, selectedDocId]);

  useEffect(() => {
    let revoked = false;
    let currentUrl: string | null = null;
    if (!activeDoc || activeDoc.processing_status !== 'COMPLETED') {
      setPageImageUrl(null);
      return;
    }
    setImageError(null);
    documentsApi
      .fetchPageImageBlobUrl(activeDoc.id, pageNumber)
      .then((url) => {
        if (revoked) {
          URL.revokeObjectURL(url);
          return;
        }
        currentUrl = url;
        setPageImageUrl(url);
      })
      .catch((err) => {
        if (!revoked) {
          setImageError(extractApiError(err));
          setPageImageUrl(null);
        }
      });
    return () => {
      revoked = true;
      if (currentUrl) URL.revokeObjectURL(currentUrl);
    };
  }, [activeDoc, pageNumber]);

  const refreshAll = async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ['analyses', 'detail', analysisId] }),
      queryClient.invalidateQueries({ queryKey: ['analyses', 'documents', analysisId] }),
      queryClient.invalidateQueries({ queryKey: ['analyses', 'jobs', analysisId] }),
      queryClient.invalidateQueries({ queryKey: ['analyses', 'requirements', analysisId] }),
      queryClient.invalidateQueries({ queryKey: ['analyses', 'extraction-stats', analysisId] }),
      queryClient.invalidateQueries({ queryKey: ['analyses', 'raw-outputs', analysisId] }),
    ]);
  };

  const extractMutation = useMutation({
    mutationFn: (useSynthetic: boolean) => extractionApi.start(analysisId, useSynthetic),
    onSuccess: async () => {
      setExtractError(null);
      await refreshAll();
    },
    onError: (err) => setExtractError(extractApiError(err)),
  });

  const retryFailedMutation = useMutation({
    mutationFn: (useSynthetic: boolean) => extractionApi.retryFailed(analysisId, useSynthetic),
    onSuccess: refreshAll,
  });

  const reviewMutation = useMutation({
    mutationFn: (reqId: string) =>
      extractionApi.reviewRequirement(reqId, {
        review_flag: true,
        user_correction_note: 'Flagged for manual verification in workspace.',
      }),
    onSuccess: refreshAll,
  });

  const retryJobMutation = useMutation({
    mutationFn: jobsApi.retry,
    onSuccess: refreshAll,
  });

  const deleteDocMutation = useMutation({
    mutationFn: documentsApi.remove,
    onSuccess: async () => {
      setSelectedDocId(null);
      setPageNumber(1);
      await refreshAll();
    },
  });

  const filteredReqs = useMemo(() => {
    return requirements.filter((r) => {
      if (reqStatusFilter && r.extraction_status !== reqStatusFilter) return false;
      if (
        reqSearch &&
        !`${r.requirement_name} ${r.extracted_value || ''} ${r.source_text || ''}`
          .toLowerCase()
          .includes(reqSearch.toLowerCase())
      ) {
        return false;
      }
      return true;
    });
  }, [requirements, reqSearch, reqStatusFilter]);

  if (analysisQuery.isLoading) {
    return <LoadingState message="Loading analysis workspace..." />;
  }

  if (analysisQuery.isError || !analysisQuery.data) {
    return (
      <ErrorAlert
        message={extractApiError(analysisQuery.error)}
        onRetry={() => void analysisQuery.refetch()}
      />
    );
  }

  const analysis = analysisQuery.data;
  const stats = statsQuery.data;
  const latestJobByDoc = new Map<string, ProcessingJobResponse>();
  for (const j of jobs) {
    if (j.document_id && !latestJobByDoc.has(j.document_id)) {
      latestJobByDoc.set(j.document_id, j);
    }
  }
  const totalPages = activeDoc?.page_count || 1;
  const hasTenderDoc = docs.some((d) => d.doc_role === 'TENDER');

  const keyVal = (k: string) =>
    requirements.find((r) => r.requirement_key === k)?.extracted_value || '—';

  const jumpToRequirement = (r: TenderRequirementResponse) => {
    setSelectedReq(r);
    if (r.source_document_id) setSelectedDocId(r.source_document_id);
    if (r.source_page && r.source_page >= 1) setPageNumber(r.source_page);
  };

  return (
    <div className="space-y-6">
      <div>
        <Link
          to="/analyses"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-[#64748B] hover:text-[#172B4D]"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back to My Analyses
        </Link>
      </div>

      <PageHeader
        title={analysis.name}
        description={`Reference: ${analysis.tender_reference || 'Not specified'} · Department: ${analysis.procuring_department || 'Not specified'}`}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge label={analysis.status} />
            <button
              type="button"
              disabled={!hasTenderDoc || extractMutation.isPending}
              onClick={() => extractMutation.mutate(false)}
              className="inline-flex items-center gap-1.5 rounded-md bg-[#2563EB] px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5" />
              Run Patram 1.5 Extraction
            </button>
            <button
              type="button"
              disabled={!hasTenderDoc || extractMutation.isPending}
              onClick={() => extractMutation.mutate(true)}
              className="inline-flex items-center gap-1.5 rounded-md border border-[#0891B2] bg-cyan-50 px-3 py-1.5 text-xs font-semibold text-[#0891B2] hover:bg-cyan-100 disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Run Synthetic Fixture (Dev)
            </button>
            <Link
              to={`/compliance?analysisId=${analysis.id}`}
              className="inline-flex items-center gap-1.5 rounded-md border border-[#E2E8F0] bg-white px-3 py-1.5 text-xs font-semibold text-[#172B4D] hover:bg-slate-50"
            >
              Compliance Matrix →
            </Link>
          </div>
        }
      />

      {analysis.is_synthetic_fixture && (
        <div className="rounded-md border border-cyan-200 bg-cyan-50 px-4 py-2.5 text-xs text-cyan-900">
          <strong>SYNTHETIC FIXTURE MODE:</strong> Current extracted requirements were produced using
          explicitly labelled synthetic fixtures (<code>SYNTHETIC_FIXTURE_NOT_PATRAM</code>), not live Patram 1.5 weights.
        </div>
      )}

      {extractError && <ErrorAlert message={extractError} />}

      {/* Tender Intelligence Summary */}
      {requirements.length > 0 && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
          <div className="rounded-lg border border-[#E2E8F0] bg-white p-3">
            <div className="text-[11px] uppercase text-[#64748B]">Submission Deadline</div>
            <div className="mt-1 text-xs font-semibold text-[#172B4D]">
              {keyVal('TENDER_INFO.submission_deadline')}
            </div>
          </div>
          <div className="rounded-lg border border-[#E2E8F0] bg-white p-3">
            <div className="text-[11px] uppercase text-[#64748B]">EMD Amount</div>
            <div className="mt-1 text-xs font-semibold text-[#172B4D]">
              {keyVal('EMD_SECURITY.emd_amount')}
            </div>
          </div>
          <div className="rounded-lg border border-[#E2E8F0] bg-white p-3">
            <div className="text-[11px] uppercase text-[#64748B]">Min Turnover</div>
            <div className="mt-1 text-xs font-semibold text-[#172B4D]">
              {keyVal('FINANCIAL_ELIGIBILITY.minimum_annual_turnover')}
            </div>
          </div>
          <div className="rounded-lg border border-[#E2E8F0] bg-white p-3">
            <div className="text-[11px] uppercase text-[#64748B]">Min Projects</div>
            <div className="mt-1 text-xs font-semibold text-[#172B4D]">
              {keyVal('EXPERIENCE_ELIGIBILITY.min_similar_projects')}
            </div>
          </div>
          <div className="rounded-lg border border-[#E2E8F0] bg-white p-3">
            <div className="text-[11px] uppercase text-[#64748B]">Pages Read</div>
            <div className="mt-1 text-xs font-semibold text-[#172B4D]">
              {stats ? `${stats.pages_succeeded}/${stats.total_pages}` : '—'}
            </div>
          </div>
          <div className="rounded-lg border border-[#E2E8F0] bg-white p-3">
            <div className="text-[11px] uppercase text-[#64748B]">Extracted</div>
            <div className="mt-1 text-xs font-semibold text-emerald-700">
              {stats?.counts_by_status?.EXTRACTED ?? 0} / {stats?.total_requirements ?? 0}
            </div>
          </div>
        </div>
      )}

      {/* Upload & Document List */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-lg border border-[#E2E8F0] bg-white p-5">
          <h2 className="mb-3 text-base font-semibold text-[#172B4D]">Upload PDF Document</h2>
          <DocumentUploader analysisId={analysis.id} onUploaded={() => void refreshAll()} />
        </div>

        <div className="rounded-lg border border-[#E2E8F0] bg-white p-5 lg:col-span-2">
          <h2 className="mb-3 flex items-center gap-2 text-base font-semibold text-[#172B4D]">
            <FileText className="h-4 w-4 text-[#2563EB]" />
            Uploaded Documents ({docs.length})
          </h2>

          {docs.length === 0 ? (
            <div className="rounded-md border border-dashed border-[#E2E8F0] bg-slate-50 p-6 text-center text-sm text-[#64748B]">
              No PDF documents uploaded yet. Upload a TENDER PDF to begin page rendering and Patram 1.5 extraction.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-[#E2E8F0] text-xs uppercase text-[#64748B]">
                  <tr>
                    <th className="pb-2 font-medium">File</th>
                    <th className="pb-2 font-medium">Category</th>
                    <th className="pb-2 font-medium">Pages</th>
                    <th className="pb-2 font-medium">Status</th>
                    <th className="pb-2 text-right font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E2E8F0]">
                  {docs.map((d) => {
                    const job = latestJobByDoc.get(d.id);
                    return (
                      <tr key={d.id} className={d.id === activeDoc?.id ? 'bg-blue-50/40' : 'hover:bg-slate-50'}>
                        <td className="py-2.5 font-medium text-[#172B4D]">
                          <button
                            type="button"
                            onClick={() => {
                              setSelectedDocId(d.id);
                              setPageNumber(1);
                            }}
                            className="text-left hover:text-[#2563EB] hover:underline"
                          >
                            {d.original_filename}
                          </button>
                        </td>
                        <td className="py-2.5 text-xs text-[#64748B]">{d.doc_role}</td>
                        <td className="py-2.5 text-xs text-[#64748B]">{d.page_count ?? '—'}</td>
                        <td className="py-2.5">
                          <StatusBadge label={job?.status || d.processing_status} />
                        </td>
                        <td className="py-2.5 text-right">
                          <div className="inline-flex items-center gap-1.5">
                            {job?.status === 'FAILED' && (
                              <button
                                type="button"
                                onClick={() => retryJobMutation.mutate(job.id)}
                                className="rounded border border-[#E2E8F0] px-2 py-1 text-xs text-[#2563EB]"
                                title="Retry processing"
                              >
                                <RefreshCw className="h-3.5 w-3.5" />
                              </button>
                            )}
                            <button
                              type="button"
                              onClick={() => void documentsApi.downloadOriginal(d.id, d.original_filename)}
                              className="rounded border border-[#E2E8F0] px-2 py-1 text-xs text-[#172B4D]"
                              title="Download PDF"
                            >
                              <Download className="h-3.5 w-3.5" />
                            </button>
                            <button
                              type="button"
                              onClick={() => deleteDocMutation.mutate(d.id)}
                              className="rounded border border-[#E2E8F0] px-2 py-1 text-xs text-red-700"
                              title="Delete"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Split-Screen Source Viewer & Requirement Explorer */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-lg border border-[#E2E8F0] bg-white p-5">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold text-[#172B4D]">
              Source Page Viewer {activeDoc ? `— ${activeDoc.original_filename}` : ''}
            </h2>
            {activeDoc && (
              <div className="flex items-center gap-2 text-xs">
                <button
                  type="button"
                  disabled={pageNumber <= 1}
                  onClick={() => setPageNumber((p) => Math.max(1, p - 1))}
                  className="rounded border border-[#E2E8F0] px-2 py-1 disabled:opacity-40"
                >
                  <ChevronLeft className="h-3.5 w-3.5" />
                </button>
                <span className="text-[#64748B]">
                  p.{pageNumber}/{totalPages}
                </span>
                <button
                  type="button"
                  disabled={pageNumber >= totalPages}
                  onClick={() => setPageNumber((p) => Math.min(totalPages, p + 1))}
                  className="rounded border border-[#E2E8F0] px-2 py-1 disabled:opacity-40"
                >
                  <ChevronRight className="h-3.5 w-3.5" />
                </button>
                <select
                  aria-label="Zoom"
                  value={zoomPct}
                  onChange={(e) => setZoomPct(Number(e.target.value))}
                  className="rounded border border-[#E2E8F0] bg-white px-1.5 py-1 text-xs"
                >
                  <option value={75}>75%</option>
                  <option value={100}>100%</option>
                  <option value={125}>125%</option>
                </select>
              </div>
            )}
          </div>

          {!activeDoc ? (
            <p className="text-sm text-[#64748B]">Upload a PDF to inspect rendered pages.</p>
          ) : imageError ? (
            <ErrorAlert message={imageError} />
          ) : pageImageUrl ? (
            <div className="overflow-auto rounded border border-[#E2E8F0] bg-slate-100 p-3 text-center">
              <img
                src={pageImageUrl}
                alt={`${activeDoc.original_filename} page ${pageNumber}`}
                style={{ width: `${zoomPct}%` }}
                className="mx-auto rounded shadow-sm"
              />
            </div>
          ) : (
            <LoadingState message="Rendering page..." />
          )}

          {selectedReq && (
            <div className="mt-3 rounded border border-blue-200 bg-blue-50 p-3 text-xs">
              <div className="font-semibold text-[#172B4D]">
                Selected: {selectedReq.requirement_name} (p.{selectedReq.source_page ?? '—'})
              </div>
              <div className="mt-1 text-[#172B4D]">
                &ldquo;{selectedReq.source_text || 'No verbatim quote'}&rdquo;
              </div>
            </div>
          )}
        </div>

        {/* Right: Requirement Explorer */}
        <div className="rounded-lg border border-[#E2E8F0] bg-white p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold text-[#172B4D]">
              Extracted Requirements ({filteredReqs.length})
            </h2>
            {stats && stats.pages_failed > 0 && (
              <button
                type="button"
                onClick={() => retryFailedMutation.mutate(analysis.is_synthetic_fixture)}
                className="inline-flex items-center gap-1 rounded border border-amber-300 bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-900"
              >
                <RefreshCw className="h-3 w-3" /> Retry Failed Pages ({stats.pages_failed})
              </button>
            )}
          </div>

          <div className="mb-3 flex gap-2">
            <div className="relative flex-1">
              <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-[#64748B]" />
              <input
                type="text"
                value={reqSearch}
                onChange={(e) => setReqSearch(e.target.value)}
                placeholder="Search requirements..."
                className="w-full rounded border border-[#E2E8F0] py-1.5 pl-8 pr-2 text-xs"
              />
            </div>
            <select
              aria-label="Filter requirement status"
              value={reqStatusFilter}
              onChange={(e) => setReqStatusFilter(e.target.value)}
              className="rounded border border-[#E2E8F0] bg-white px-2 py-1 text-xs"
            >
              <option value="">All Statuses</option>
              <option value="EXTRACTED">EXTRACTED</option>
              <option value="NEEDS_REVIEW">NEEDS_REVIEW</option>
              <option value="AMBIGUOUS">AMBIGUOUS</option>
              <option value="NOT_FOUND">NOT_FOUND</option>
            </select>
          </div>

          {filteredReqs.length === 0 ? (
            <p className="py-8 text-center text-xs text-[#64748B]">
              No extracted requirements yet. Click <strong>Run Patram 1.5 Extraction</strong> (or{' '}
              <strong>Run Synthetic Fixture</strong> for local dev without GPU).
            </p>
          ) : (
            <div className="max-h-[540px] space-y-2 overflow-y-auto pr-1">
              {filteredReqs.map((r) => (
                <div
                  key={r.id}
                  onClick={() => jumpToRequirement(r)}
                  className="cursor-pointer rounded-md border border-[#E2E8F0] p-3 hover:border-[#2563EB] hover:bg-slate-50"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="text-xs font-semibold text-[#172B4D]">
                        {r.requirement_name}
                      </div>
                      <div className="text-[11px] text-[#64748B]">
                        {r.category} · {r.source_page ? `Page ${r.source_page}` : 'No page'}
                      </div>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <StatusBadge label={r.extraction_status} />
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          reviewMutation.mutate(r.id);
                        }}
                        className="rounded border border-[#E2E8F0] p-1 text-[#64748B] hover:text-amber-700"
                        title="Flag for manual review"
                      >
                        <Flag className="h-3 w-3" />
                      </button>
                    </div>
                  </div>
                  {r.extracted_value && (
                    <div className="mt-1.5 text-xs text-[#172B4D]">{r.extracted_value}</div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Raw Patram Outputs */}
      {(rawQuery.data?.length || 0) > 0 && (
        <div className="rounded-lg border border-[#E2E8F0] bg-white p-5">
          <h2 className="mb-3 text-base font-semibold text-[#172B4D]">
            Preserved Raw Inference Outputs ({rawQuery.data?.length})
          </h2>
          <div className="space-y-2">
            {rawQuery.data?.map((rw) => (
              <details key={rw.id} className="rounded border border-[#E2E8F0] p-3 text-xs">
                <summary className="cursor-pointer font-medium text-[#172B4D]">
                  Model: {rw.model_id} · Status: {rw.status} · Latency: {rw.latency_ms ?? 0} ms
                </summary>
                {rw.error_message && (
                  <p className="mt-2 text-red-700">
                    {rw.error_type}: {rw.error_message}
                  </p>
                )}
                <pre className="mt-2 max-h-48 overflow-auto rounded bg-slate-900 p-2 text-[11px] text-slate-100">
                  {rw.raw_output || '(no raw output)'}
                </pre>
              </details>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
