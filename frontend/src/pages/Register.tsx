import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Eye, EyeOff, Loader2, ShieldCheck } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { extractApiError } from '@/services/apiClient';
import { BrandLogo } from '@/components/common/BrandLogo';
import { ErrorAlert } from '@/components/common/StateFeedback';

const registerSchema = z.object({
  fullName: z.string().min(2, 'Full name must be at least 2 characters'),
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
});

type RegisterFormValues = z.infer<typeof registerSchema>;

export function Register() {
  const { register: registerAccount } = useAuth();
  const navigate = useNavigate();
  const [showPassword, setShowPassword] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
  });

  const onSubmit = async (values: RegisterFormValues) => {
    setApiError(null);
    try {
      await registerAccount(values.email, values.password, values.fullName);
      navigate('/', { replace: true });
    } catch (err) {
      setApiError(extractApiError(err));
    }
  };

  return (
    <div className="grid min-h-screen grid-cols-1 bg-[#F7F9FC] lg:grid-cols-12">
      <div
        className="relative hidden flex-col justify-between bg-[#071B3A] p-10 text-white lg:col-span-5 lg:flex"
        style={{
          backgroundImage: `linear-gradient(180deg, rgba(7,27,58,0.85) 0%, rgba(24,90,219,0.7) 100%), url('/hero-infrastructure.svg')`,
          backgroundSize: 'cover',
          backgroundPosition: 'center bottom',
        }}
      >
        <Link to="/home">
          <BrandLogo variant="light" />
        </Link>
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-blue-200">
            Evidence-First Procurement Intelligence
          </p>
          <h2 className="mt-3 text-3xl font-semibold leading-tight">
            Prepare compliant bids with page-level proof.
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-blue-100">
            Upload tenders, corrigendums, and supporting certificates to detect risks before the
            deadline.
          </p>
        </div>
        <Link to="/home" className="text-xs font-medium text-blue-200 hover:text-white">
          ← Back to Product Overview
        </Link>
      </div>

      <div className="flex items-center justify-center px-4 py-10 lg:col-span-7">
        <div className="w-full max-w-md rounded-2xl border border-[#E2E8F0] bg-white p-8 shadow-sm">
          <div className="mb-6 flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#0B2142] text-white">
              <ShieldCheck className="h-6 w-6 text-cyan-300" />
            </div>
            <div>
              <h1 className="text-lg font-semibold text-[#0F172A]">Create MSME Account</h1>
              <p className="text-xs text-[#64748B]">Start verifying tender compliance with BidRakshak AI</p>
            </div>
          </div>

        {apiError && (
          <div className="mb-4">
            <ErrorAlert message={apiError} />
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
          <div>
            <label htmlFor="fullName" className="mb-1 block text-sm font-medium text-[#172B4D]">
              Full Name / Authorized Signatory
            </label>
            <input
              id="fullName"
              type="text"
              {...register('fullName')}
              className="w-full rounded-md border border-[#E2E8F0] px-3 py-2 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none focus:ring-1 focus:ring-[#2563EB]"
              placeholder="Asha Enterprises"
            />
            {errors.fullName && (
              <p className="mt-1 text-xs text-red-600">{errors.fullName.message}</p>
            )}
          </div>

          <div>
            <label htmlFor="email" className="mb-1 block text-sm font-medium text-[#172B4D]">
              Email Address
            </label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              {...register('email')}
              className="w-full rounded-md border border-[#E2E8F0] px-3 py-2 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none focus:ring-1 focus:ring-[#2563EB]"
              placeholder="owner@msme-enterprise.in"
            />
            {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
          </div>

          <div>
            <label htmlFor="password" className="mb-1 block text-sm font-medium text-[#172B4D]">
              Password
            </label>
            <div className="relative">
              <input
                id="password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="new-password"
                {...register('password')}
                className="w-full rounded-md border border-[#E2E8F0] px-3 py-2 pr-10 text-sm text-[#172B4D] focus:border-[#2563EB] focus:outline-none focus:ring-1 focus:ring-[#2563EB]"
                placeholder="Minimum 8 characters"
              />
              <button
                type="button"
                onClick={() => setShowPassword((v) => !v)}
                className="absolute right-2.5 top-2.5 text-[#64748B] hover:text-[#172B4D]"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
            {errors.password && (
              <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>
            )}
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="flex w-full items-center justify-center gap-2 rounded-md bg-[#2563EB] px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
          >
            {isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
            <span>{isSubmitting ? 'Creating account...' : 'Create account'}</span>
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-[#64748B]">
          Already registered?{' '}
          <Link to="/login" className="font-medium text-[#185ADB] hover:underline">
            Sign in
          </Link>
        </p>
        </div>
      </div>
    </div>
  );
}

