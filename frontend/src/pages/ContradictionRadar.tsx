import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Radar, RefreshCw } from 'lucide-react';
import { analysesApi, contradictionsApi } from '@/services/endpoints';
import type { ContradictionResponse } from '@/types/api';

const SEVERITY_BADGES: Record<string, string> = {
  CRITICAL: 'bg-red-100 text-red-800 border-red-200',
  HIGH: 'bg-orange-100 text-orange-800 border-orange-200',
  MEDIUM: 'bg-amber-100 text-amber-800 border-amber-200',
  LOW: 'bg-slate-100 text-slate-700 border-slate-200',
};

export function ContradictionRadar() {
  const queryClient = useQueryClient();
  const [selectedAnalysisId, setSelectedAnalysisId] = useState<string>('');
  const [reviewingId, setReviewingId] = useState<string | null>(null);
  const [reviewNote, setReviewNote] = useState<string>('');

  const analysesQuery = useQuery({
    queryKey: ['analyses', 'contradictions'],
    queryFn: () => analysesApi.list({ skip: 0, limit: 50 }),
  });

  useEffect(() => {
    if (!selectedAnalysisId && analysesQuery.data?.items?.length) {
      setSelectedAnalysisId(analysesQuery.data.items[0].id);
    }
  }, [analysesQuery.data, selectedAnalysisId]);

  const listQuery = useQuery({
    queryKey: ['contradictions', selectedAnalysisId],
    queryFn: () => contradictionsApi.list(selectedAnalysisId),
    enabled: Boolean(selectedAnalysisId),
  });

  const detectMutation = useMutation({
    mutationFn: () => contradictionsApi.detect(selectedAnalysisId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['contradictions', selectedAnalysisId] });
    },
  });

  const reviewMutation = useMutation({
    mutationFn: ({ id, note }: { id: string; note: string }) =>
      contradictionsApi.review(id, {
        review_note: note,
        resolution_status: 'RESOLVED',
        reevaluation_requested: true,
      }),
    onSuccess: () => {
      setReviewingId(null);
      setReviewNote('');
      queryClient.invalidateQueries({ queryKey: ['contradictions', selectedAnalysisId] });
    },
  });

  const items = listQuery.data ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-700">
            <Radar className="h-4 w-4" />
            Cross-Document Discrepancy Detection
          </div>
          <h1 className="mt-1 text-xl font-bold text-[#172B4D]">Contradiction Radar</h1>
          <p className="mt-1 text-sm text-slate-500">
            Detects genuine conflicts in business identity, registration numbers, turnover, dates,
            and project details while ignoring harmless formatting variations.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Select analysis"
            value={selectedAnalysisId}
            onChange={(e) => setSelectedAnalysisId(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
          >
            {analysesQuery.data?.items?.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name} ({a.status})
              </option>
            ))}
          </select>

          <button
            type="button"
            disabled={!selectedAnalysisId || detectMutation.isPending}
            onClick={() => detectMutation.mutate()}
            className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${detectMutation.isPending ? 'animate-spin' : ''}`} />
            Detect Contradictions
          </button>
        </div>
      </div>

      {selectedAnalysisId && (
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-semibold text-[#172B4D]">
            Detected Contradictions ({items.length})
          </h2>
          {items.length === 0 ? (
            <p className="mt-3 text-xs text-slate-500">
              No contradictions detected. Click Detect Contradictions to scan uploaded documents.
            </p>
          ) : (
            <div className="mt-4 space-y-4">
              {items.map((c: ContradictionResponse) => (
                <div key={c.id} className="rounded-lg border border-slate-200 p-4 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span
                        className={`inline-flex rounded-full border px-2 py-0.5 font-medium ${
                          SEVERITY_BADGES[c.severity] ?? SEVERITY_BADGES.MEDIUM
                        }`}
                      >
                        {c.severity}
                      </span>
                      <span className="font-mono font-semibold text-[#172B4D]">
                        {c.field_category} · {c.field_key}
                      </span>
                    </div>
                    <span className="font-medium text-slate-600">
                      Status: {c.resolution_status}
                    </span>
                  </div>

                  <p className="mt-2 text-slate-700">{c.explanation}</p>

                  <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
                    <div className="rounded border border-slate-200 bg-slate-50 p-3">
                      <div className="font-semibold text-slate-500">
                        Source A: {c.doc_a_name || 'Document A'} (p.{c.page_a})
                      </div>
                      <p className="mt-1 font-medium text-[#172B4D]">{c.value_a}</p>
                    </div>
                    <div className="rounded border border-slate-200 bg-slate-50 p-3">
                      <div className="font-semibold text-slate-500">
                        Source B: {c.doc_b_name || 'Document B'} (p.{c.page_b})
                      </div>
                      <p className="mt-1 font-medium text-[#172B4D]">{c.value_b}</p>
                    </div>
                  </div>

                  {c.resolution_status === 'OPEN' && (
                    <div className="mt-3">
                      {reviewingId === c.id ? (
                        <div className="flex flex-wrap items-center gap-2">
                          <input
                            type="text"
                            value={reviewNote}
                            onChange={(e) => setReviewNote(e.target.value)}
                            placeholder="Explain resolution"
                            className="flex-1 rounded border border-slate-300 px-2.5 py-1 text-xs"
                          />
                          <button
                            type="button"
                            disabled={reviewNote.trim().length < 2 || reviewMutation.isPending}
                            onClick={() =>
                              reviewMutation.mutate({ id: c.id, note: reviewNote.trim() })
                            }
                            className="rounded bg-[#2563EB] px-3 py-1 font-medium text-white"
                          >
                            Resolve & Re-validate
                          </button>
                          <button
                            type="button"
                            onClick={() => setReviewingId(null)}
                            className="rounded border border-slate-300 px-2.5 py-1"
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <button
                          type="button"
                          onClick={() => setReviewingId(c.id)}
                          className="rounded border border-slate-300 px-3 py-1 font-medium text-slate-700 hover:bg-slate-50"
                        >
                          Review & Resolve
                        </button>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
