import React from 'react'
import {
  AlertTriangle,
  ArrowRight,
  BrainCircuit,
  CheckCircle2,
  Clock,
  Gauge,
  GitBranch,
  ShieldCheck,
  ThumbsUp,
} from 'lucide-react'
import { formatLKR } from '../api'

export default function AnalyticsAndBpmn({
  kpis,
  aiWeights,
  disruptions,
  bookings,
  offers,
}) {
  const kpiCards = kpis
    ? [
        {
          label: 'Booking Recovery Rate',
          value: `${kpis.booking_recovery_rate_pct}%`,
          sub: 'Disrupted bookings re-booked',
          icon: CheckCircle2,
          accent: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30',
        },
        {
          label: 'Average Resolution Time',
          value: `${kpis.average_resolution_time_mins} mins`,
          sub: 'Mean offer-to-acceptance duration',
          icon: Clock,
          accent: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/30',
        },
        {
          label: 'Customer Offer Acceptance Rate',
          value: `${kpis.customer_offer_acceptance_rate_pct}%`,
          sub: 'Accepted out of responded offers',
          icon: ThumbsUp,
          accent: 'text-indigo-400 bg-indigo-500/10 border-indigo-500/30',
        },
        {
          label: 'Alternative Capacity Utilization',
          value: `${kpis.alternative_capacity_utilization_pct}%`,
          sub: 'Available courts absorbing recoveries',
          icon: Gauge,
          accent: 'text-amber-400 bg-amber-500/10 border-amber-500/30',
        },
        {
          label: 'Net Revenue Retained',
          value: formatLKR(kpis.net_revenue_retained_lkr),
          sub: 'Protected LKR booking value',
          icon: ShieldCheck,
          accent: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30',
        },
        {
          label: 'Unrecovered Disruption Rate',
          value: `${kpis.unrecovered_disruption_rate_pct}%`,
          sub: 'Impacted bookings still unrecovered',
          icon: AlertTriangle,
          accent:
            kpis.unrecovered_disruption_rate_pct > 0
              ? 'text-rose-400 bg-rose-500/10 border-rose-500/30'
              : 'text-slate-400 bg-slate-800 border-slate-700',
        },
      ]
    : []

  const impactedBookingsCount = bookings.filter(
    (b) => b.status === 'DISRUPTED' || b.status === 'RECOVERED'
  ).length
  const pendingApprovalCount = offers.filter(
    (o) => o.bpm_state === 'PENDING_APPROVAL'
  ).length
  const sentCount = offers.filter((o) => o.bpm_state === 'OFFER_SENT').length
  const acceptedCount = offers.filter((o) => o.bpm_state === 'ACCEPTED').length
  const declinedCount = offers.filter((o) => o.bpm_state === 'DECLINED').length

  const bpmnStages = [
    {
      step: '1',
      title: 'Incident Logged',
      subtitle: 'Court / Venue Outage Reported',
      count: disruptions.length,
      unit: 'incidents',
      kind: 'start',
      active: disruptions.length > 0,
    },
    {
      step: '2',
      title: 'Impact Mapped',
      subtitle: 'Confirmed Bookings Flagged',
      count: impactedBookingsCount,
      unit: 'bookings',
      kind: 'task',
      active: impactedBookingsCount > 0,
    },
    {
      step: '3',
      title: 'AI Ranked',
      subtitle: 'Top-3 Alternatives Scored',
      count: offers.length,
      unit: 'offers',
      kind: 'task',
      active: offers.length > 0,
    },
    {
      step: '4',
      title: 'Manager Approved',
      subtitle: 'PENDING_APPROVAL → OFFER_SENT',
      count: sentCount + acceptedCount + declinedCount,
      unit: 'approved',
      kind: 'task',
      active: pendingApprovalCount > 0 || sentCount > 0 || acceptedCount > 0,
    },
    {
      step: '5',
      title: 'Customer Notified',
      subtitle: 'Decision Gateway (Accept / Decline)',
      count: sentCount,
      unit: 'awaiting reply',
      kind: 'gateway',
      active: sentCount > 0,
    },
    {
      step: '6',
      title: 'Transfer Confirmed',
      subtitle: 'New Booking Confirmed & Resolved',
      count: acceptedCount,
      unit: 'confirmed',
      kind: 'end',
      active: acceptedCount > 0,
    },
  ]

  const weightEntries = aiWeights
    ? [
        {
          label: 'Time Slot Proximity',
          key: 'time_proximity',
          val: aiWeights.weights.time_proximity,
          desc: '100 at exact slot, -15 pts/hr offset',
        },
        {
          label: 'Geographic Distance',
          key: 'geographic_distance',
          val: aiWeights.weights.geographic_distance,
          desc: '100 at same venue, cosine decay to 15 km',
        },
        {
          label: 'Facility Quality & Amenity',
          key: 'facility_quality',
          val: aiWeights.weights.facility_quality,
          desc: 'Amenity rating + internal continuity bonus',
        },
        {
          label: 'Customer Preference Fit',
          key: 'customer_preference',
          val: aiWeights.weights.customer_preference,
          desc: 'Preferred area & time window alignment',
        },
      ]
    : []

  return (
    <div className="space-y-6">
      {/* 6 Live KPI Cards */}
      <section className="space-y-3">
        <h2 className="text-base font-semibold text-white">
          Live Recovery KPIs
        </h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {kpiCards.map((card) => {
            const Icon = card.icon
            return (
              <div
                key={card.label}
                className="rounded-xl border border-slate-800 bg-slate-900/70 p-4"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
                    {card.label}
                  </span>
                  <span className={`rounded-lg border p-1.5 ${card.accent}`}>
                    <Icon className="h-4 w-4" />
                  </span>
                </div>
                <div className="mt-2.5 text-2xl font-bold tracking-tight text-white">
                  {card.value}
                </div>
                <p className="mt-1 text-xs text-slate-400">{card.sub}</p>
              </div>
            )
          })}
        </div>
      </section>

      {/* Scikit-learn Weight Calibration Panel */}
      {aiWeights && (
        <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-2 text-emerald-400">
                <BrainCircuit className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-base font-semibold text-white">
                  Scikit-Learn Weight Calibration (LogisticRegression)
                </h2>
                <p className="text-xs text-slate-400">
                  Automatically calibrates recommendation weights once at least{' '}
                  {aiWeights.min_required} mixed ACCEPTED/DECLINED offers are
                  recorded.
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <span
                className={`rounded-full px-3 py-1 text-xs font-semibold ${
                  aiWeights.calibrated
                    ? 'bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/30'
                    : 'bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/30'
                }`}
              >
                {aiWeights.status}
              </span>
              <span className="rounded-lg border border-slate-800 bg-slate-950 px-3 py-1 text-xs text-slate-300">
                {aiWeights.accepted_count} Accepted · {aiWeights.declined_count}{' '}
                Declined ({aiWeights.sample_count}/{aiWeights.min_required})
              </span>
            </div>
          </div>

          <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {weightEntries.map((w) => {
              const pct = Math.round(w.val * 1000) / 10
              return (
                <div
                  key={w.key}
                  className="rounded-lg border border-slate-800 bg-slate-950/70 p-3.5"
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-200">
                      {w.label}
                    </span>
                    <span className="font-mono font-bold text-emerald-300">
                      {pct}%
                    </span>
                  </div>
                  <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-800">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-cyan-400"
                      style={{ width: `${Math.min(100, pct * 2)}%` }}
                    />
                  </div>
                  <p className="mt-2 text-[11px] text-slate-400">{w.desc}</p>
                </div>
              )
            })}
          </div>
        </section>
      )}

      {/* Visual BPMN 2.0 Workflow Diagram */}
      <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <GitBranch className="h-5 w-5 text-cyan-400" />
            <div>
              <h2 className="text-base font-semibold text-white">
                BPMN 2.0 Disruption Recovery Orchestration Flow
              </h2>
              <p className="text-xs text-slate-400">
                End-to-end state machine with exclusive customer decision
                gateway and automated AI fallback loop on decline.
              </p>
            </div>
          </div>
        </div>

        <div className="mt-6 flex flex-col items-stretch gap-3 lg:flex-row lg:items-center lg:justify-between">
          {bpmnStages.map((stage, idx) => (
            <React.Fragment key={stage.title}>
              <div
                className={`flex flex-1 flex-col justify-between rounded-xl border p-3.5 transition ${
                  stage.active
                    ? 'border-emerald-500/40 bg-emerald-950/20'
                    : 'border-slate-800 bg-slate-950/60'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span
                    className={`flex h-6 w-6 items-center justify-center text-[11px] font-bold ${
                      stage.kind === 'start'
                        ? 'rounded-full border-2 border-emerald-400 text-emerald-300'
                        : stage.kind === 'end'
                          ? 'rounded-full border-4 border-cyan-400 text-cyan-300'
                          : stage.kind === 'gateway'
                            ? 'rotate-45 rounded-sm border-2 border-amber-400 text-amber-300'
                            : 'rounded-md border border-slate-600 bg-slate-800 text-slate-200'
                    }`}
                  >
                    <span className={stage.kind === 'gateway' ? '-rotate-45' : ''}>
                      {stage.step}
                    </span>
                  </span>
                  <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[10px] font-semibold text-slate-300">
                    {stage.count} {stage.unit}
                  </span>
                </div>

                <div className="mt-3">
                  <h3 className="text-xs font-bold text-white">{stage.title}</h3>
                  <p className="mt-0.5 text-[11px] text-slate-400">
                    {stage.subtitle}
                  </p>
                </div>
              </div>

              {idx < bpmnStages.length - 1 && (
                <div className="flex items-center justify-center text-slate-600">
                  <ArrowRight className="h-4 w-4 rotate-90 lg:rotate-0" />
                </div>
              )}
            </React.Fragment>
          ))}
        </div>

        {/* Decline Fallback Loop Callout */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-500/20 bg-amber-950/15 px-4 py-2.5 text-xs text-amber-200">
          <span>
            <strong>Exclusive Gateway Fallback Loop:</strong> When a customer
            selects <em>Decline</em> at Step 5, the BPMN engine marks the offer{' '}
            <code>DECLINED</code> ({declinedCount} recorded) and automatically
            surfaces the next highest-ranked option back at{' '}
            <em>Manager Approved</em> (Step 4).
          </span>
        </div>
      </section>
    </div>
  )
}
