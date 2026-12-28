import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Download, FileSpreadsheet, FileText, RefreshCw } from 'lucide-react';
import { analysesApi, reportsApi } from '@/services/endpoints';
import type { GeneratedReportResponse } from '@/types/api';

export function Reports() {
  const queryClient = useQueryClient();
  const [selectedAnalysisId, setSelectedAnalysisId] = useState<string>('');
  const [reportFormat, setReportFormat] = useState<'PDF' | 'JSON' | 'MARKDOWN'>('PDF');
  const [selectedReportId, setSelectedReportId] = useState<string | null>(null);

  const analysesQuery = useQuery({
    queryKey: ['analyses', 'reports'],
    queryFn: () => analysesApi.list({ skip: 0, limit: 50 }),
  });

  useEffect(() => {
    if (!selectedAnalysisId && analysesQuery.data?.items?.length) {
      setSelectedAnalysisId(analysesQuery.data.items[0].id);
    }
  }, [analysesQuery.data, selectedAnalysisId]);

  const reportsQuery = useQuery({
    queryKey: ['reports', selectedAnalysisId],
    queryFn: () => reportsApi.list(selectedAnalysisId),
    enabled: Boolean(selectedAnalysisId),
  });

  const generateMutation = useMutation({
    mutationFn: () =>
      reportsApi.generate(selectedAnalysisId, { report_format: reportFormat }),
    onSuccess: (rep) => {
      setSelectedReportId(rep.id);
      queryClient.invalidateQueries({ queryKey: ['reports', selectedAnalysisId] });
    },
  });

  const reports = reportsQuery.data ?? [];
  const activeReport =
    reports.find((r) => r.id === selectedReportId) ?? reports[0] ?? null;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-700">
            <FileText className="h-4 w-4" />
            Versioned Compliance Reports & Exports
          </div>
          <h1 className="mt-1 text-xl font-bold text-[#172B4D]">Reports & CSV Exports</h1>
          <p className="mt-1 text-sm text-slate-500">
            Generate immutable, snapshot-backed Tender Readiness Reports (PDF, JSON, Markdown) and
            formula-safe CSV exports.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Select analysis"
            value={selectedAnalysisId}
            onChange={(e) => {
              setSelectedAnalysisId(e.target.value);
              setSelectedReportId(null);
            }}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
          >
            {analysesQuery.data?.items?.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name} ({a.status})
              </option>
            ))}
          </select>

          <select
            aria-label="Report format"
            value={reportFormat}
            onChange={(e) => setReportFormat(e.target.value as 'PDF' | 'JSON' | 'MARKDOWN')}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
          >
            <option value="PDF">PDF</option>
            <option value="JSON">JSON</option>
            <option value="MARKDOWN">MARKDOWN</option>
          </select>

          <button
            type="button"
            disabled={!selectedAnalysisId || generateMutation.isPending}
            onClick={() => generateMutation.mutate()}
            className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${generateMutation.isPending ? 'animate-spin' : ''}`} />
            Generate Report
          </button>
        </div>
      </div>

      {selectedAnalysisId && (
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <span className="text-xs font-semibold text-slate-600">Formula-Safe CSV Exports:</span>
          <button
            type="button"
            onClick={() => reportsApi.exportCsvBlob(selectedAnalysisId, 'compliance')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-700" />
            Compliance Matrix CSV
          </button>
          <button
            type="button"
            onClick={() => reportsApi.exportCsvBlob(selectedAnalysisId, 'findings')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <FileSpreadsheet className="h-3.5 w-3.5 text-orange-700" />
            Knockout Findings CSV
          </button>
          <button
            type="button"
            onClick={() => reportsApi.exportCsvBlob(selectedAnalysisId, 'pre-bid-queries')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <FileSpreadsheet className="h-3.5 w-3.5 text-blue-700" />
            Pre-Bid Queries CSV
          </button>
        </div>
      )}

      {selectedAnalysisId && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-1">
            <h2 className="text-sm font-semibold text-[#172B4D]">
              Generated Report Versions ({reports.length})
            </h2>
            {reports.length === 0 ? (
              <p className="mt-3 text-xs text-slate-500">
                No reports generated yet. Click Generate Report above.
              </p>
            ) : (
              <div className="mt-3 space-y-2.5">
                {reports.map((r: GeneratedReportResponse) => (
                  <div
                    key={r.id}
                    onClick={() => setSelectedReportId(r.id)}
                    className={`cursor-pointer rounded-lg border p-3 text-xs ${
                      activeReport?.id === r.id
                        ? 'border-blue-500 bg-blue-50/40'
                        : 'border-slate-200 hover:bg-slate-50'
                    }`}
                  >
                    <div className="flex items-center justify-between font-semibold text-[#172B4D]">
                      <span>
                        v{r.report_version} · {r.report_format}
                      </span>
                      <span className="text-emerald-700">{r.generation_status}</span>
                    </div>
                    <div className="mt-1 text-[11px] text-slate-500">
                      {new Date(r.created_at).toLocaleString()}
                    </div>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        const ext =
                          r.report_format === 'PDF'
                            ? 'pdf'
                            : r.report_format === 'JSON'
                            ? 'json'
                            : 'md';
                        reportsApi.downloadBlob(r.id, `bidrakshak_report_v${r.report_version}.${ext}`);
                      }}
                      className="mt-2 inline-flex items-center gap-1 rounded border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-50"
                    >
                      <Download className="h-3 w-3" />
                      Download {r.report_format}
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2">
            <h2 className="text-sm font-semibold text-[#172B4D]">
              Persisted Report Snapshot Preview
            </h2>
            {!activeReport ? (
              <p className="mt-3 text-xs text-slate-500">
                Select or generate a report to inspect its persisted snapshot.
              </p>
            ) : (
              <div className="mt-4 space-y-4 text-xs">
                <div className="rounded bg-slate-50 p-3">
                  <div className="font-semibold text-[#172B4D]">
                    Executive Summary (v{activeReport.report_version})
                  </div>
                  <pre className="mt-1 whitespace-pre-wrap break-words text-[11px] text-slate-700">
                    {JSON.stringify(activeReport.snapshot_json.executive_summary, null, 2)}
                  </pre>
                </div>
                <div className="rounded bg-slate-50 p-3">
                  <div className="font-semibold text-[#172B4D]">
                    Reliability & Processing Limitations
                  </div>
                  <pre className="mt-1 whitespace-pre-wrap break-words text-[11px] text-slate-700">
                    {JSON.stringify(activeReport.snapshot_json.reliability_and_limitations, null, 2)}
                  </pre>
                </div>
                <div className="rounded border border-amber-200 bg-amber-50 p-3 text-amber-900">
                  {String(activeReport.snapshot_json.disclaimer || '')}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
