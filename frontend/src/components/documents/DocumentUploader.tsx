import React, { useRef, useState } from 'react';
import { FileUp, Loader2 } from 'lucide-react';
import { documentsApi } from '@/services/endpoints';
import { extractApiError } from '@/services/apiClient';
import type { DocumentRole } from '@/types/api';
import { ErrorAlert } from '@/components/common/StateFeedback';

const DOC_CATEGORIES: { value: DocumentRole; label: string }[] = [
  { value: 'TENDER', label: 'Original Tender Document' },
  { value: 'CORRIGENDUM', label: 'Corrigendum / Amendment' },
  { value: 'COMPANY_REGISTRATION', label: 'Company Registration' },
  { value: 'GST_CERTIFICATE', label: 'GST & Tax Certificates' },
  { value: 'FINANCIAL_STATEMENT', label: 'Financial Statements / Turnover' },
  { value: 'EXPERIENCE_CERTIFICATE', label: 'Experience Certificates / Work Orders' },
  { value: 'EMD_DOCUMENT', label: 'EMD / Exemption Proof' },
  { value: 'SUPPORTING', label: 'Technical / Other Supporting Document' },
];

export function DocumentUploader({
  analysisId,
  onUploaded,
}: {
  analysisId: string;
  onUploaded: () => void;
}) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [role, setRole] = useState<DocumentRole>('TENDER');
  const [isDragging, setIsDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progressPct, setProgressPct] = useState(0);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const handleFiles = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    const file = files[0];
    setErrorMsg(null);
    setSuccessMsg(null);

    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setErrorMsg('Only PDF files (.pdf) are supported.');
      return;
    }

    setUploading(true);
    setProgressPct(0);
    try {
      const doc = await documentsApi.upload(analysisId, role, file, setProgressPct);
      setSuccessMsg(`Uploaded '${doc.original_filename}' (${doc.page_count ?? 0} pages). Processing queued.`);
      onUploaded();
    } catch (err) {
      setErrorMsg(extractApiError(err));
    } finally {
      setUploading(false);
      if (inputRef.current) inputRef.current.value = '';
    }
  };

  const onDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    void handleFiles(e.dataTransfer.files);
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <label htmlFor="doc-category" className="text-xs font-semibold uppercase tracking-wide text-[#64748B]">
          Document Category
        </label>
        <select
          id="doc-category"
          value={role}
          onChange={(e) => setRole(e.target.value as DocumentRole)}
          className="rounded-md border border-[#E2E8F0] bg-white px-3 py-1.5 text-sm text-[#172B4D]"
        >
          {DOC_CATEGORIES.map((c) => (
            <option key={c.value} value={c.value}>
              {c.label}
            </option>
          ))}
        </select>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={onDrop}
        className={`rounded-lg border-2 border-dashed p-6 text-center transition-colors ${
          isDragging ? 'border-[#2563EB] bg-blue-50/60' : 'border-[#E2E8F0] bg-slate-50/60'
        }`}
      >
        <FileUp className="mx-auto h-7 w-7 text-[#2563EB]" />
        <p className="mt-2 text-sm font-medium text-[#172B4D]">
          Drag and drop a PDF here, or{' '}
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            disabled={uploading}
            className="text-[#2563EB] underline hover:text-blue-700"
          >
            browse files
          </button>
        </p>
        <p className="mt-1 text-xs text-[#64748B]">PDF only · Max 25 MB · Unencrypted documents</p>
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,application/pdf"
          className="hidden"
          aria-label="Upload PDF file"
          onChange={(e) => void handleFiles(e.target.files)}
        />
      </div>

      {uploading && (
        <div className="space-y-1">
          <div className="flex items-center justify-between text-xs text-[#64748B]">
            <span className="inline-flex items-center gap-1.5">
              <Loader2 className="h-3.5 w-3.5 animate-spin text-[#2563EB]" /> Uploading PDF...
            </span>
            <span>{progressPct}%</span>
          </div>
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
            <div
              className="h-full bg-[#2563EB] transition-all"
              style={{ width: `${progressPct}%` }}
            />
          </div>
        </div>
      )}

      {errorMsg && <ErrorAlert message={errorMsg} />}
      {successMsg && (
        <div className="rounded-md border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-800">
          {successMsg}
        </div>
      )}
    </div>
  );
}

