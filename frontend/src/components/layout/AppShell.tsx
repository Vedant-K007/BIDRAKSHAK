import React, { useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  AlertTriangle,
  Bell,
  Briefcase,
  ChevronLeft,
  ChevronRight,
  Cpu,
  FilePlus2,
  FileSpreadsheet,
  FileText,
  FolderKanban,
  GitCompare,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquareMore,
  Network,
  Radar,
  RefreshCw,
  Settings,
  ShieldCheck,
  User as UserIcon,
  X,
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { systemApi } from '@/services/endpoints';
import { BrandLogo } from '@/components/common/BrandLogo';
import { StatusBadge } from '@/components/common/StatusBadge';
import { cn } from '@/utils/cn';

interface NavItem {
  label: string;
  to: string;
  icon: React.ComponentType<{ className?: string }>;
}

interface NavGroup {
  group: string;
  items: NavItem[];
}

const NAV_GROUPS: NavGroup[] = [
  {
    group: 'WORKSPACE',
    items: [
      { label: 'Dashboard', to: '/', icon: LayoutDashboard },
      { label: 'New Tender Analysis', to: '/analyses/new', icon: FilePlus2 },
      { label: 'My Analyses', to: '/analyses', icon: FolderKanban },
    ],
  },
  {
    group: 'INTELLIGENCE',
    items: [
      { label: 'Reliability Center', to: '/reliability', icon: ShieldCheck },
      { label: 'Compliance Matrix', to: '/compliance', icon: FileSpreadsheet },
      { label: 'Knockout Screening', to: '/knockout', icon: AlertTriangle },
      { label: 'ProofGraph', to: '/proofgraph', icon: Network },
      { label: 'ClauseDrift', to: '/clausedrift', icon: GitCompare },
      { label: 'Similar-Work Solver', to: '/similar-work', icon: Briefcase },
      { label: 'Contradiction Radar', to: '/contradictions', icon: Radar },
    ],
  },
  {
    group: 'ACTIONS',
    items: [
      { label: 'Pre-Bid Queries', to: '/prebid', icon: MessageSquareMore },
      { label: 'Reports', to: '/reports', icon: FileText },
    ],
  },
  {
    group: 'SYSTEM',
    items: [{ label: 'Settings', to: '/settings', icon: Settings }],
  },
];

const ROUTE_TITLES: Record<string, string> = {
  '/': 'Procurement Intelligence Center',
  '/analyses/new': 'New Tender Analysis',
  '/analyses': 'My Analyses',
  '/reliability': 'Reliability Center',
  '/compliance': 'Compliance Matrix',
  '/knockout': 'Knockout Screening',
  '/proofgraph': 'ProofGraph',
  '/clausedrift': 'ClauseDrift',
  '/similar-work': 'Similar-Work Solver',
  '/contradictions': 'Contradiction Radar',
  '/prebid': 'Pre-Bid Queries',
  '/reports': 'Reports',
  '/settings': 'Settings',
};

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [diagOpen, setDiagOpen] = useState(false);

  const modelStatusQuery = useQuery({
    queryKey: ['system', 'model-status'],
    queryFn: systemApi.modelStatus,
    staleTime: 60_000,
    retry: 1,
  });

  const currentLabel =
    ROUTE_TITLES[location.pathname] ||
    (location.pathname.startsWith('/analyses/') ? 'Analysis Workspace' : 'BidRakshak AI');

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const sidebarContent = (isMobile = false) => (
    <div className="flex h-full flex-col bg-[#0A1730] text-white">
      <div className="flex items-center justify-between border-b border-white/10 px-4 py-4">
        <Link to="/" onClick={() => setMobileOpen(false)}>
          <BrandLogo variant="light" compact={collapsed && !isMobile} />
        </Link>
        {isMobile ? (
          <button
            type="button"
            className="rounded p-1 text-slate-300 hover:bg-white/10"
            onClick={() => setMobileOpen(false)}
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        ) : (
          <button
            type="button"
            className="hidden rounded p-1 text-slate-400 hover:bg-white/10 hover:text-white lg:block"
            onClick={() => setCollapsed((c) => !c)}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        )}
      </div>

      <nav className="flex-1 space-y-4 overflow-y-auto px-2.5 py-4" aria-label="Main navigation">
        {NAV_GROUPS.map((grp) => (
          <div key={grp.group}>
            {(!collapsed || isMobile) && (
              <div className="mb-1.5 px-3 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                {grp.group}
              </div>
            )}
            <div className="space-y-0.5">
              {grp.items.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === '/' || item.to === '/analyses'}
                    title={collapsed && !isMobile ? item.label : undefined}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) =>
                      cn(
                        'flex items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-medium transition-colors',
                        collapsed && !isMobile && 'justify-center px-2',
                        isActive
                          ? 'bg-[#2563EB] text-white shadow-sm'
                          : 'text-slate-300 hover:bg-white/10 hover:text-white',
                      )
                    }
                  >
                    <Icon className="h-4 w-4 shrink-0" />
                    {(!collapsed || isMobile) && <span className="truncate">{item.label}</span>}
                  </NavLink>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* Bottom Patram & Account Section */}
      <div className="border-t border-white/10 p-3 text-xs text-slate-300 space-y-2.5">
        {(!collapsed || isMobile) && (
          <button
            type="button"
            onClick={() => setDiagOpen(true)}
            className="w-full rounded-lg border border-white/10 bg-white/5 p-2.5 text-left hover:bg-white/10 transition"
          >
            <div className="flex items-center justify-between">
              <span className="font-medium text-white">Patram 1.5 Engine</span>
              <Cpu className="h-3.5 w-3.5 text-[#06B6D4]" />
            </div>
            <div className="mt-1.5">
              {modelStatusQuery.data ? (
                <StatusBadge label={modelStatusQuery.data.state} />
              ) : (
                <span className="text-slate-400">Checking status...</span>
              )}
            </div>
          </button>
        )}

        <div className="flex items-center justify-between gap-2 pt-1">
          {(!collapsed || isMobile) && (
            <div className="min-w-0">
              <div className="truncate font-medium text-white">{user?.full_name || 'Account'}</div>
              <div className="truncate text-[11px] text-slate-400">{user?.email}</div>
            </div>
          )}
          <button
            type="button"
            onClick={() => void handleLogout()}
            title="Sign out"
            aria-label="Sign out"
            className="rounded-md p-1.5 text-slate-400 hover:bg-white/10 hover:text-white"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#F4F7FC] text-[#172B4D]">
      {/* Desktop Sidebar */}
      <aside
        className={cn(
          'hidden shrink-0 transition-all duration-200 lg:sticky lg:top-0 lg:block lg:h-screen lg:overflow-y-auto',
          collapsed ? 'w-[72px]' : 'w-64',
        )}
      >
        {sidebarContent(false)}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-64">{sidebarContent(true)}</div>
          <div
            className="flex-1 bg-slate-900/50"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-[#E5EAF2] bg-white px-4 lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="rounded-md p-1.5 text-[#718096] hover:bg-slate-100 lg:hidden"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-sm">
              <Link to="/" className="text-[#718096] hover:text-[#172B4D]">
                BidRakshak AI
              </Link>
              <ChevronRight className="h-4 w-4 text-[#718096]" />
              <span className="font-semibold text-[#172B4D]">{currentLabel}</span>
            </nav>
          </div>

          <div className="flex items-center gap-3">
            {modelStatusQuery.data && (
              <button
                type="button"
                onClick={() => setDiagOpen(true)}
                className="hidden items-center gap-1.5 rounded-lg border border-[#E5EAF2] bg-[#F4F7FC] px-2.5 py-1 hover:bg-slate-100 sm:flex"
                title="Open Patram 1.5 diagnostics"
              >
                <span className="text-xs font-medium text-[#718096]">Patram:</span>
                <StatusBadge label={modelStatusQuery.data.state} />
              </button>
            )}

            {/* Notifications */}
            <div className="relative">
              <button
                type="button"
                onClick={() => {
                  setNotifOpen((v) => !v);
                  setProfileOpen(false);
                }}
                className="relative rounded-md p-1.5 text-[#718096] hover:bg-slate-100"
                aria-label="Notifications"
              >
                <Bell className="h-5 w-5" />
                {modelStatusQuery.data?.state === 'PATRAM_UNAVAILABLE' && (
                  <span className="absolute right-1 top-1 h-2 w-2 rounded-full bg-amber-500" />
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-xl border border-[#E5EAF2] bg-white p-3.5 shadow-lg">
                  <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-[#718096]">
                    System Notices
                  </div>
                  {modelStatusQuery.data?.blockers?.length ? (
                    <ul className="space-y-1.5 text-xs text-amber-800">
                      {modelStatusQuery.data.blockers.map((b, i) => (
                        <li key={i} className="rounded-lg bg-amber-50 p-2">
                          {b}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-xs text-[#718096]">No active system alerts.</p>
                  )}
                </div>
              )}
            </div>

            {/* User Profile Menu */}
            <div className="relative">
              <button
                type="button"
                onClick={() => {
                  setProfileOpen((v) => !v);
                  setNotifOpen(false);
                }}
                className="flex items-center gap-2 rounded-lg border border-[#E5EAF2] bg-white px-2.5 py-1.5 text-sm hover:bg-slate-50"
              >
                <UserIcon className="h-4 w-4 text-[#2563EB]" />
                <span className="hidden max-w-[140px] truncate font-medium sm:inline">
                  {user?.full_name || 'Account'}
                </span>
              </button>
              {profileOpen && (
                <div className="absolute right-0 mt-2 w-56 rounded-xl border border-[#E5EAF2] bg-white p-1.5 shadow-lg">
                  <div className="border-b border-[#E5EAF2] px-3 py-2">
                    <div className="truncate text-sm font-semibold text-[#172B4D]">
                      {user?.full_name}
                    </div>
                    <div className="truncate text-xs text-[#718096]">{user?.email}</div>
                  </div>
                  <Link
                    to="/settings"
                    onClick={() => setProfileOpen(false)}
                    className="mt-1 flex items-center gap-2 rounded-lg px-3 py-2 text-sm text-[#172B4D] hover:bg-slate-100"
                  >
                    <Settings className="h-4 w-4 text-[#718096]" />
                    Settings
                  </Link>
                  <button
                    type="button"
                    onClick={() => void handleLogout()}
                    className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm text-[#DC2626] hover:bg-red-50"
                  >
                    <LogOut className="h-4 w-4" />
                    Sign out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1380px] flex-1 p-4 lg:p-6">{children}</main>
      </div>

      {/* Patram 1.5 Diagnostic Modal */}
      {diagOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Patram 1.5 Diagnostics"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
        >
          <div className="w-full max-w-lg rounded-2xl border border-[#E5EAF2] bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Cpu className="h-5 w-5 text-[#2563EB]" />
                <h2 className="text-base font-semibold text-[#172B4D]">
                  Patram 1.5 Engine Diagnostics
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setDiagOpen(false)}
                className="rounded p-1 text-[#718096] hover:bg-slate-100"
                aria-label="Close diagnostics"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {modelStatusQuery.data ? (
              <div className="mt-4 space-y-3 text-xs">
                <div className="grid grid-cols-2 gap-2 rounded-xl border border-[#E5EAF2] bg-[#F4F7FC] p-3">
                  <div>
                    <span className="text-[#718096]">Model:</span>{' '}
                    <span className="font-mono font-semibold text-[#172B4D]">
                      {modelStatusQuery.data.model_id}
                    </span>
                  </div>
                  <div>
                    <span className="text-[#718096]">Backend:</span>{' '}
                    <span className="font-semibold">{modelStatusQuery.data.backend}</span>
                  </div>
                  <div>
                    <span className="text-[#718096]">CUDA Available:</span>{' '}
                    <span className="font-semibold">
                      {modelStatusQuery.data.cuda_available ? 'Yes' : 'No'}
                    </span>
                  </div>
                  <div>
                    <span className="text-[#718096]">HF Token:</span>{' '}
                    <span className="font-semibold">
                      {modelStatusQuery.data.hf_token_configured ? 'Configured' : 'Not configured'}
                    </span>
                  </div>
                </div>

                {modelStatusQuery.data.blockers.length > 0 && (
                  <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-amber-900">
                    <div className="font-semibold">Detected Blockers</div>
                    <ul className="mt-1 list-disc pl-4 space-y-1">
                      {modelStatusQuery.data.blockers.map((b, i) => (
                        <li key={i}>{b}</li>
                      ))}
                    </ul>
                    <p className="mt-2 text-[11px] text-amber-800">
                      Troubleshooting: Patram 1.5 (`bharatgenai/Patram1.5-7B`) reads page images
                      directly without a separate OCR step. Full BF16 weights require a 20 GB+ GPU
                      running with Transformers or vLLM and a valid `HF_TOKEN` from Hugging Face
                      (Tracks 2–4). BidRakshak AI never silently substitutes another model.
                    </p>
                  </div>
                )}

                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => void modelStatusQuery.refetch()}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-[#E5EAF2] px-3 py-1.5 text-xs font-medium text-[#172B4D] hover:bg-slate-50"
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                    Retry Health Check
                  </button>
                  <button
                    type="button"
                    onClick={() => setDiagOpen(false)}
                    className="rounded-lg bg-[#2563EB] px-3 py-1.5 text-xs font-medium text-white hover:bg-blue-700"
                  >
                    Close
                  </button>
                </div>
              </div>
            ) : (
              <p className="mt-4 text-xs text-[#718096]">Loading diagnostics...</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
