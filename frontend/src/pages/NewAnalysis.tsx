import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useQueryClient } from '@tanstack/react-query';
import { Loader2 } from 'lucide-react';
import { analysesApi } from '@/services/endpoints';
import { extractApiError } from '@/services/apiClient';
import { ErrorAlert, PageHeader } from '@/components/common/StateFeedback';

const createAnalysisSchema = z.object({
  name: z.string().min(2, 'Analysis name must be at least 2 characters').max(255),
  tender_reference: z.string().max(150).optional(),
  procuring_department: z.string().max(255).optional(),
  notes: z.string().max(2000).optional(),
});

type CreateAnalysisValues = z.infer<typeof createAnalysisSchema>;

export function NewAnalysis() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [apiError, setApiError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<CreateAnalysisValues>({
    resolver: zodResolver(createAnalysisSchema),
  });

  const onSubmit = async (values: CreateAnalysisValues) => {
    setApiError(null);
    try {
      const created = await analysesApi.create({
        name: values.name.trim(),
        tender_reference: values.tender_reference?.trim() || null,
        procuring_department: values.procuring_department?.trim() || null,
        notes: values.notes?.trim() || null,
      });
      await queryClient.invalidateQueries({ queryKey: ['analyses'] });
      navigate(`/analyses/${created.id}`);
    } catch (err) {
      setApiError(extractApiError(err));
    }
  };

  return (
    <div className="mx-auto max-w-2xl">
      <PageHeader
        title="New Tender Analysis"
        description="Create a tender compliance workspace. PDF ingestion and Patram 1.5 processing will attach in Milestone 4–5."
      />

      {apiError && (
        <div className="mb-4">
          <ErrorAlert message={apiError} />
        </div>
      )}

      <form
        onSubmit={handleSubmit(onSubmit)}
        className="space-y-5 rounded-lg border border-[#E2E8F0] bg-white p-6"
        noValidate
      >
        <div>
          <label htmlFor="name" className="mb-1 block text-sm font-medium text-[#172B4D]">
            Analysis Name / Tender Title <span className="text-red-600">*</span>
          </label>
          <input
            id="name"
            type="text"
            {...register('name')}
            className="w-full rounded-md border border-[#E2E8F0] px-3 py-2 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none focus:ring-1 focus:ring-[#2563EB]"
            placeholder="e.g. Supply & Installation of 50 Desktop Workstations"
          />
          {errors.name && <p className="mt-1 text-xs text-red-600">{errors.name.message}</p>}
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label
              htmlFor="tender_reference"
              className="mb-1 block text-sm font-medium text-[#172B4D]"
            >
              Tender Reference Number
            </label>
            <input
              id="tender_reference"
              type="text"
              {...register('tender_reference')}
              className="w-full rounded-md border border-[#E2E8F0] px-3 py-2 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none focus:ring-1 focus:ring-[#2563EB]"
              placeholder="e.g. GEM/2026/B/00421"
            />
          </div>

          <div>
            <label
              htmlFor="procuring_department"
              className="mb-1 block text-sm font-medium text-[#172B4D]"
            >
              Department / Organization
            </label>
            <input
              id="procuring_department"
              type="text"
              {...register('procuring_department')}
              className="w-full rounded-md border border-[#E2E8F0] px-3 py-2 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none focus:ring-1 focus:ring-[#2563EB]"
              placeholder="e.g. Directorate of Technical Education"
            />
          </div>
        </div>

        <div>
          <label htmlFor="notes" className="mb-1 block text-sm font-medium text-[#172B4D]">
            Description / Notes
          </label>
          <textarea
            id="notes"
            rows={4}
            {...register('notes')}
            className="w-full rounded-md border border-[#E2E8F0] px-3 py-2 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none focus:ring-1 focus:ring-[#2563EB]"
            placeholder="Optional procurement scope or internal review notes..."
          />
        </div>

        <div className="flex items-center justify-end gap-3 border-t border-[#E2E8F0] pt-4">
          <button
            type="button"
            onClick={() => navigate('/analyses')}
            className="rounded-md border border-[#E2E8F0] bg-white px-4 py-2 text-sm font-medium text-[#172B4D] hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={isSubmitting}
            className="inline-flex items-center gap-2 rounded-md bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
          >
            {isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
            <span>{isSubmitting ? 'Creating...' : 'Create Analysis'}</span>
          </button>
        </div>
      </form>
    </div>
  );
}

