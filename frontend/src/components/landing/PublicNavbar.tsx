import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, ChevronDown, Menu, X } from 'lucide-react';
import { BrandLogo } from '@/components/common/BrandLogo';
import { cn } from '@/utils/cn';

const FEATURE_GROUPS = [
  {
    title: 'Tender Intelligence',
    items: [
      { label: 'Requirement Extraction', to: '/analyses' },
      { label: 'Compliance Analysis', to: '/compliance' },
      { label: 'Knockout Screening', to: '/knockout' },
    ],
  },
  {
    title: 'Evidence Intelligence',
    items: [
      { label: 'ProofGraph', to: '/proofgraph' },
      { label: 'Contradiction Radar', to: '/contradictions' },
      { label: 'Similar-Work Solver', to: '/similar-work' },
    ],
  },
  {
    title: 'Amendment Intelligence',
    items: [
      { label: 'ClauseDrift', to: '/clausedrift' },
      { label: 'Pre-Bid Queries', to: '/prebid' },
    ],
  },
];

export function PublicNavbar() {
  const [scrolled, setScrolled] = useState(false);
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 36);
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  return (
    <header
      className={cn(
        'fixed inset-x-0 top-0 z-50 transition-all duration-200',
        scrolled
          ? 'border-b border-[#E2E8F0] bg-white/95 py-2.5 text-[#0F172A] shadow-sm backdrop-blur'
          : 'bg-transparent py-4 text-white',
      )}
    >
      <div className="mx-auto flex max-w-[1280px] items-center justify-between px-4 sm:px-6 lg:px-8">
        <Link to="/home" aria-label="BidRakshak AI Home">
          <BrandLogo variant={scrolled ? 'dark' : 'light'} />
        </Link>

        <nav className="hidden items-center gap-7 text-sm font-medium md:flex">
          <div
            className="relative"
            onMouseEnter={() => setDropdownOpen(true)}
            onMouseLeave={() => setDropdownOpen(false)}
          >
            <button
              type="button"
              onClick={() => setDropdownOpen((v) => !v)}
              className={cn(
                'inline-flex items-center gap-1 transition-colors',
                scrolled ? 'hover:text-[#185ADB]' : 'text-white/90 hover:text-white',
              )}
            >
              Platform
              <ChevronDown className="h-3.5 w-3.5" />
            </button>
            {dropdownOpen && (
              <div className="absolute left-0 top-full pt-3">
                <div className="grid w-[520px] grid-cols-3 gap-4 rounded-xl border border-[#E2E8F0] bg-white p-5 text-[#0F172A] shadow-xl">
                  {FEATURE_GROUPS.map((grp) => (
                    <div key={grp.title}>
                      <div className="text-[11px] font-semibold uppercase tracking-wider text-[#64748B]">
                        {grp.title}
                      </div>
                      <ul className="mt-2 space-y-1.5">
                        {grp.items.map((item) => (
                          <li key={item.label}>
                            <Link
                              to={item.to}
                              onClick={() => setDropdownOpen(false)}
                              className="block rounded px-1.5 py-1 text-xs font-medium text-[#0F172A] hover:bg-[#EFF6FF] hover:text-[#185ADB]"
                            >
                              {item.label}
                            </Link>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          <a
            href="#features"
            className={scrolled ? 'hover:text-[#185ADB]' : 'text-white/90 hover:text-white'}
          >
            Features
          </a>
          <a
            href="#how-it-works"
            className={scrolled ? 'hover:text-[#185ADB]' : 'text-white/90 hover:text-white'}
          >
            How It Works
          </a>
          <a
            href="#solutions"
            className={scrolled ? 'hover:text-[#185ADB]' : 'text-white/90 hover:text-white'}
          >
            Solutions
          </a>
          <a
            href="#faq"
            className={scrolled ? 'hover:text-[#185ADB]' : 'text-white/90 hover:text-white'}
          >
            FAQ
          </a>
        </nav>

        <div className="hidden items-center gap-3 md:flex">
          <Link
            to="/login"
            className={cn(
              'rounded-lg px-3.5 py-2 text-sm font-medium transition-colors',
              scrolled
                ? 'text-[#0F172A] hover:bg-[#F1F5F9]'
                : 'text-white/90 hover:bg-white/10 hover:text-white',
            )}
          >
            Sign In
          </Link>
          <Link
            to="/register"
            className={cn(
              'inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition-all',
              scrolled
                ? 'bg-[#185ADB] text-white hover:bg-[#2563EB]'
                : 'bg-white text-[#071B3A] hover:bg-blue-50',
            )}
          >
            Start Analysis
            <ArrowUpRight className="h-4 w-4" />
          </Link>
        </div>

        <button
          type="button"
          onClick={() => setMobileOpen((v) => !v)}
          aria-label="Toggle navigation"
          className="rounded-lg p-2 md:hidden"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {mobileOpen && (
        <div className="border-t border-[#E2E8F0] bg-white px-4 py-4 text-[#0F172A] shadow-lg md:hidden">
          <div className="space-y-2 text-sm font-medium">
            <a href="#features" onClick={() => setMobileOpen(false)} className="block py-1.5">
              Features
            </a>
            <a href="#how-it-works" onClick={() => setMobileOpen(false)} className="block py-1.5">
              How It Works
            </a>
            <a href="#solutions" onClick={() => setMobileOpen(false)} className="block py-1.5">
              Solutions
            </a>
            <a href="#faq" onClick={() => setMobileOpen(false)} className="block py-1.5">
              FAQ
            </a>
            <div className="flex gap-2 pt-2">
              <Link
                to="/login"
                className="flex-1 rounded-lg border border-[#E2E8F0] px-3 py-2 text-center"
              >
                Sign In
              </Link>
              <Link
                to="/register"
                className="flex-1 rounded-lg bg-[#185ADB] px-3 py-2 text-center text-white"
              >
                Start Analysis
              </Link>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}

