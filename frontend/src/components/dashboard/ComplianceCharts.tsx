import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { DashboardAnalysisItem, DashboardReadinessResponse } from '@/types/api';

interface ComplianceChartsProps {
  readiness?: DashboardReadinessResponse;
  analyses: DashboardAnalysisItem[];
}

const DECISION_COLORS = {
  Accepted: '#0F766E',
  'Review Required': '#D97706',
  'Insufficient Proof': '#64748B',
};

export function ComplianceCharts({ readiness, analyses }: ComplianceChartsProps) {
  const pieData = readiness
    ? [
        { name: 'Accepted', value: readiness.accept_count, color: DECISION_COLORS.Accepted },
        {
          name: 'Review Required',
          value: readiness.send_for_review_count,
          color: DECISION_COLORS['Review Required'],
        },
        {
          name: 'Insufficient Proof',
          value: readiness.abstain_count,
          color: DECISION_COLORS['Insufficient Proof'],
        },
      ].filter((d) => d.value > 0)
    : [];

  const barData = analyses.slice(0, 5).map((a) => ({
    name: a.name.length > 18 ? `${a.name.slice(0, 18)}…` : a.name,
    Accepted: a.accept_count,
    Review: a.review_count,
    Abstain: a.abstain_count,
    Risks: a.critical_risk_count,
  }));

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      {/* Donut / Pie Chart: Decision Distribution */}
      <div className="rounded-2xl border border-[#E5EAF2] bg-white p-5 shadow-sm transition-shadow duration-200 hover:shadow-md">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-[#172B4D]">
              Compliance Decision Distribution
            </h2>
            <p className="text-xs text-[#718096]">
              {readiness ? readiness.analysis_name : 'Select an analysis to view distribution'}
            </p>
          </div>
          {readiness && (
            <span className="rounded-full bg-[#EFF6FF] px-2.5 py-0.5 text-xs font-medium text-[#2563EB]">
              {readiness.total_requirements} requirements
            </span>
          )}
        </div>

        {pieData.length === 0 ? (
          <div className="flex h-56 items-center justify-center text-xs text-[#718096]">
            No compliance decisions evaluated yet for this tender.
          </div>
        ) : (
          <div className="mt-3 grid grid-cols-1 items-center gap-4 sm:grid-cols-12">
            <div className="h-56 sm:col-span-7">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={52}
                    outerRadius={82}
                    paddingAngle={3}
                    isAnimationActive
                    animationDuration={550}
                  >
                    {pieData.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} stroke="#FFFFFF" strokeWidth={2} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      borderRadius: '10px',
                      borderColor: '#E5EAF2',
                      fontSize: '12px',
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="space-y-2.5 sm:col-span-5">
              {pieData.map((entry) => (
                <div
                  key={entry.name}
                  className="flex items-center justify-between rounded-lg border border-[#E5EAF2] bg-[#F4F7FC]/70 px-3 py-2 text-xs"
                >
                  <span className="flex items-center gap-2 font-medium text-[#172B4D]">
                    <span
                      className="h-2.5 w-2.5 rounded-full"
                      style={{ backgroundColor: entry.color }}
                    />
                    {entry.name}
                  </span>
                  <span className="font-semibold text-[#172B4D]">{entry.value}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Bar Chart: Decisions & Critical Risks Across Recent Tenders */}
      <div className="rounded-2xl border border-[#E5EAF2] bg-white p-5 shadow-sm transition-shadow duration-200 hover:shadow-md">
        <div>
          <h2 className="text-base font-semibold text-[#172B4D]">
            Decisions & Critical Risks by Tender
          </h2>
          <p className="text-xs text-[#718096]">
            Live comparison across your most recent tender analyses.
          </p>
        </div>

        {barData.length === 0 ? (
          <div className="flex h-56 items-center justify-center text-xs text-[#718096]">
            Create a tender analysis to compare compliance metrics.
          </div>
        ) : (
          <div className="mt-4 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={barData} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF2" vertical={false} />
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#718096' }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#718096' }} />
                <Tooltip
                  contentStyle={{
                    borderRadius: '10px',
                    borderColor: '#E5EAF2',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="Accepted" fill="#0F766E" radius={[4, 4, 0, 0]} animationDuration={550} />
                <Bar dataKey="Review" fill="#D97706" radius={[4, 4, 0, 0]} animationDuration={550} />
                <Bar dataKey="Abstain" fill="#64748B" radius={[4, 4, 0, 0]} animationDuration={550} />
                <Bar dataKey="Risks" fill="#DC2626" radius={[4, 4, 0, 0]} animationDuration={550} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  );
}

