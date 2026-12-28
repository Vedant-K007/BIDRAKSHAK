import React from 'react';
import { AlertCircle, Info, Loader2 } from 'lucide-react';

export function LoadingState({ message = 'Loading...' }: { message?: string }) {
  return (
    <div className="flex items-center justify-center gap-2 rounded-lg border border-[#E2E8F0] bg-white p-8 text-sm text-[#64748B]">
      <Loader2 className="h-4 w-4 animate-spin text-[#2563EB]" />
      <span>{message}</span>
    </div>
  );
}

export function ErrorAlert({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div
      role="alert"
      className="flex items-start justify-between gap-3 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800"
    >
      <div className="flex items-start gap-2.5">
        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-600" />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="shrink-0 rounded border border-red-300 bg-white px-2.5 py-1 text-xs font-medium text-red-700 hover:bg-red-100"
        >
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="rounded-lg border border-dashed border-[#E2E8F0] bg-white p-10 text-center">
      <h3 className="text-base font-semibold text-[#172B4D]">{title}</h3>
      <p className="mx-auto mt-1.5 max-w-md text-sm text-[#64748B]">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ModuleFoundationBanner({
  moduleName,
  milestone,
  plannedEndpoint,
}: {
  moduleName: string;
  milestone: string;
  plannedEndpoint: string;
}) {
  return (
    <div className="flex items-start gap-3 rounded-lg border border-cyan-200 bg-cyan-50/70 p-4 text-sm text-[#172B4D]">
      <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#0891B2]" />
      <div>
        <p className="font-semibold">
          {moduleName} — UI Foundation ({milestone})
        </p>
        <p className="mt-0.5 text-xs text-[#64748B]">
          This workspace structure is ready for integration. Backend processing endpoint{' '}
          <code className="rounded bg-white px-1 py-0.5 text-[#172B4D]">{plannedEndpoint}</code>{' '}
          is scheduled for {milestone}. No fabricated AI results are displayed.
        </p>
      </div>
    </div>
  );
}

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string;
  description: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col gap-3 border-b border-[#E2E8F0] pb-4 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <h1 className="text-xl font-semibold text-[#172B4D]">{title}</h1>
        <p className="mt-0.5 text-sm text-[#64748B]">{description}</p>
      </div>
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </div>
  );
}

