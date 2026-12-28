import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Loader2 } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { profileApi, systemApi } from '@/services/endpoints';
import { extractApiError } from '@/services/apiClient';
import { ErrorAlert, PageHeader } from '@/components/common/StateFeedback';
import { StatusBadge } from '@/components/common/StatusBadge';
import type { BusinessProfileUpsert } from '@/types/api';

export function Settings() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);

  const profileQuery = useQuery({
    queryKey: ['users', 'profile'],
    queryFn: profileApi.get,
    retry: false,
  });

  const modelQuery = useQuery({
    queryKey: ['system', 'model-status'],
    queryFn: systemApi.modelStatus,
  });

  const readinessQuery = useQuery({
    queryKey: ['system', 'readiness'],
    queryFn: systemApi.readiness,
    retry: false,
  });

  const { register, handleSubmit, reset } = useForm<BusinessProfileUpsert>();

  useEffect(() => {
    if (profileQuery.data) {
      reset({
        business_name: profileQuery.data.business_name,
        registration_number: profileQuery.data.registration_number || '',
        business_address: profileQuery.data.business_address || '',
        contact_details: profileQuery.data.contact_details || '',
        business_category: profileQuery.data.business_category || '',
        udyam_registration_number: profileQuery.data.udyam_registration_number || '',
        msme_category: profileQuery.data.msme_category || '',
      });
    }
  }, [profileQuery.data, reset]);

  const saveMutation = useMutation({
    mutationFn: profileApi.upsert,
    onSuccess: async () => {
      setApiError(null);
      setSavedMsg('Business profile saved.');
      await queryClient.invalidateQueries({ queryKey: ['users', 'profile'] });
    },
    onError: (err) => {
      setSavedMsg(null);
      setApiError(extractApiError(err));
    },
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Settings & System Status"
        description="Manage your MSME business profile and inspect live backend & Patram 1.5 diagnostics."
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Business Profile Form */}
        <div className="rounded-lg border border-[#E2E8F0] bg-white p-6 lg:col-span-2">
          <h2 className="text-base font-semibold text-[#172B4D]">MSME Business Profile</h2>
          <p className="mt-0.5 text-xs text-[#64748B]">
            Note: MSME/Udyam registration does not automatically grant tender eligibility or EMD exemption.
          </p>

          {apiError && (
            <div className="mt-3">
              <ErrorAlert message={apiError} />
            </div>
          )}
          {savedMsg && (
            <div className="mt-3 rounded-md border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-800">
              {savedMsg}
            </div>
          )}

          <form
            onSubmit={handleSubmit((vals) => saveMutation.mutate(vals))}
            className="mt-4 space-y-4"
          >
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-[#172B4D]">
                  Business Name *
                </label>
                <input
                  type="text"
                  required
                  {...register('business_name', { required: true })}
                  className="w-full rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
                  placeholder="Sahyadri Systems Pvt. Ltd."
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-[#172B4D]">
                  Udyam Registration No.
                </label>
                <input
                  type="text"
                  {...register('udyam_registration_number')}
                  className="w-full rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
                  placeholder="UDYAM-MH-00-0000000"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-[#172B4D]">
                  GSTIN / Registration No.
                </label>
                <input
                  type="text"
                  {...register('registration_number')}
                  className="w-full rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-[#172B4D]">
                  MSME Category
                </label>
                <input
                  type="text"
                  {...register('msme_category')}
                  className="w-full rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
                  placeholder="Micro / Small / Medium"
                />
              </div>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-[#172B4D]">
                Registered Address
              </label>
              <textarea
                rows={2}
                {...register('business_address')}
                className="w-full rounded-md border border-[#E2E8F0] px-3 py-2 text-sm"
              />
            </div>

            <button
              type="submit"
              disabled={saveMutation.isPending}
              className="inline-flex items-center gap-2 rounded-md bg-[#2563EB] px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
            >
              {saveMutation.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
              Save Business Profile
            </button>
          </form>
        </div>

        {/* Account & System Info */}
        <div className="space-y-4">
          <div className="rounded-lg border border-[#E2E8F0] bg-white p-5">
            <h3 className="text-sm font-semibold text-[#172B4D]">Account</h3>
            <dl className="mt-2 space-y-1 text-xs text-[#64748B]">
              <div>
                <span className="font-medium text-[#172B4D]">Name:</span> {user?.full_name}
              </div>
              <div>
                <span className="font-medium text-[#172B4D]">Email:</span> {user?.email}
              </div>
            </dl>
          </div>

          <div className="rounded-lg border border-[#E2E8F0] bg-white p-5">
            <h3 className="text-sm font-semibold text-[#172B4D]">Patram 1.5 &amp; Database</h3>
            <div className="mt-2 space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-[#64748B]">Model Status</span>
                {modelQuery.data ? (
                  <StatusBadge label={modelQuery.data.state} />
                ) : (
                  <span className="text-[#64748B]">Checking...</span>
                )}
              </div>
              <div className="flex items-center justify-between">
                <span className="text-[#64748B]">Database</span>
                <span className="font-medium">
                  {readinessQuery.data?.database_connected ? 'Connected' : 'Unavailable'}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

