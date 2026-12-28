import React from 'react';
import { Link } from 'react-router-dom';
import { cn } from '@/utils/cn';

interface IntelligenceMetricCardProps {
  title: string;
  value: number;
  subtitle: string;
  to: string;
  icon: React.ComponentType<{ className?: string }>;
  accentClass?: string;
}

export function IntelligenceMetricCard({
  title,
  value,
  subtitle,
  to,
  icon: Icon,
  accentClass = 'text-[#2563EB]',
}: IntelligenceMetricCardProps) {
  return (
    <Link
      to={to}
      className="group block rounded-xl border border-[#E5EAF2] bg-white p-4 shadow-sm transition-all duration-150 hover:-translate-y-0.5 hover:border-[#3B82F6]"
    >
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-[#718096]">{title}</span>
        <Icon className={cn('h-4 w-4', accentClass)} />
      </div>
      <div className="mt-2 text-2xl font-semibold tracking-tight text-[#172B4D]">{value}</div>
      <div className="mt-1 text-[11px] text-[#718096] group-hover:text-[#2563EB]">{subtitle}</div>
    </Link>
  );
}

