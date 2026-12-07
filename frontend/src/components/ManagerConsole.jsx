import React, { useMemo, useState } from 'react'
import {
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  Building2,
  CheckCircle2,
  Clock,
  Flame,
  Layers,
  Send,
  Sparkles,
  Zap,
} from 'lucide-react'
import { formatLKR, formatSlotTime, formatTimeOnly } from '../api'
import FacilitiesGrid from './FacilitiesGrid'

const DISRUPTION_TYPES = [
  'Lighting Failure',
  'Roof Leak',
  'Rainout',
  'Equipment Failure',
]

const BPM_BADGES = {
  PENDING_APPROVAL: 'bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/30',
  OFFER_SENT: 'bg-cyan-500/15 text-cyan-300 ring-1 ring-cyan-500/30',
  ACCEPTED: 'bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/30',
  DECLINED: 'bg-rose-500/15 text-rose-300 ring-1 ring-rose-500/30',
  EXPIRED: 'bg-slate-700/40 text-slate-400 ring-1 ring-slate-600/30',
}

function ScoreBar({ label, value }) {
  return (
    <div>
      <div className="flex justify-between text-[11px]">
        <span className="text-slate-400">{label}</span>
        <span className="font-semibold text-slate-200">{Math.round(value)}</span>
      </div>
      <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
        <div
          className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-cyan-400"
          style={{ width: `${Math.min(100, Math.max(0, value))}%` }}
        />
      </div>
    </div>
  )
}

export default function ManagerConsole({
  facilities,
  courts,
  bookings,
  disruptions,
  offers,
  loading,
  onTriggerDisruption,
  onApproveOffer,
  onResolveDisruption,
}) {
  const [facilityId, setFacilityId] = useState('')
  const [courtId, setCourtId] = useState('')
  const [disruptionType, setDisruptionType] = useState('Lighting Failure')
  const [description, setDescription] = useState('')

  const selectedFacility = useMemo(
    () => facilities.find((f) => String(f.id) === String(facilityId)),
    [facilities, facilityId]
  )

  const activeDisruptions = useMemo(
    () => disruptions.filter((d) => d.status !== 'RESOLVED'),
    [disruptions]
  )
  const disruptedBookings = useMemo(
    () => bookings.filter((b) => b.status === 'DISRUPTED'),
    [bookings]
  )

  // Group recovery offers by original_booking_id
  const groupedOffers = useMemo(() => {
    const map = new Map()
    for (const offer of offers) {
      if (!map.has(offer.original_booking_id)) {
        map.set(offer.original_booking_id, [])
      }
      map.get(offer.original_booking_id).push(offer)
    }
    return Array.from(map.entries()).map(([bookingId, list]) => {
      const booking = bookings.find((b) => b.id === bookingId)
      const sorted = [...list].sort((a, b) => b.ai_score - a.ai_score)
      return {
        bookingId,
        booking,
        offers: sorted,
      }
    })
  }, [offers, bookings])

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!facilityId || !description.trim()) return
    await onTriggerDisruption({
      facility_id: Number(facilityId),
      court_id: courtId ? Number(courtId) : null,
      disruption_type: disruptionType,
      description: description.trim(),
    })
    setDescription('')
  }

  const runDemoPreset = async (preset) => {
    if (preset === 'internal') {
      const colombo = facilities.find((f) =>
        f.name.includes('Colombo Indoor Arena')
      )
      const court = colombo?.courts.find((c) => c.name === 'Badminton Court 1')
      if (!colombo || !court) return
      await onTriggerDisruption({
        facility_id: colombo.id,
        court_id: court.id,
        disruption_type: 'Lighting Failure',
        description:
          'Overhead LED ballast tripped on Badminton Court 1; maintenance ETA 4 hours.',
      })
    } else if (preset === 'partner') {
      const moratuwa = facilities.find((f) =>
        f.name.includes('Moratuwa Smash')
      )
      const turf = moratuwa?.courts.find((c) => c.name === 'Futsal Turf 1')
      if (!moratuwa || !turf) return
      await onTriggerDisruption({
        facility_id: moratuwa.id,
        court_id: turf.id,
        disruption_type: 'Rainout',
        description:
          'Heavy afternoon squall caused drainage overflow on Futsal Turf 1.',
      })
    }
  }

  const availableCourtsCount = courts.filter((c) => c.status === 'AVAILABLE').length
  const disruptedCourtsCount = courts.filter((c) => c.status === 'DISRUPTED').length

  return (
    <div className="space-y-6">
      {/* Console Summary Bar */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
              Total Network Courts
            </p>
            <p className="mt-1 text-2xl font-bold text-white">{courts.length}</p>
            <p className="mt-0.5 text-xs text-slate-400">
              {availableCourtsCount} available · {disruptedCourtsCount} disrupted
            </p>
          </div>
          <span className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-2.5 text-emerald-400">
            <Building2 className="h-5 w-5" />
          </span>
        </div>

        <div className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
              Active Disruptions
            </p>
            <p className="mt-1 text-2xl font-bold text-white">
              {activeDisruptions.length}
            </p>
            <p className="mt-0.5 text-xs text-slate-400">
              {disruptions.length} total incidents logged
            </p>
          </div>
          <span
            className={`rounded-xl border p-2.5 ${
              activeDisruptions.length > 0
                ? 'border-rose-500/30 bg-rose-500/10 text-rose-400'
                : 'border-slate-700 bg-slate-800 text-slate-400'
            }`}
          >
            <AlertTriangle className="h-5 w-5" />
          </span>
        </div>

        <div className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
              Disrupted Bookings Awaiting Recovery
            </p>
            <p className="mt-1 text-2xl font-bold text-white">
              {disruptedBookings.length}
            </p>
            <p className="mt-0.5 text-xs text-slate-400">
              {offers.filter((o) => o.bpm_state === 'PENDING_APPROVAL').length} offers pending approval
            </p>
          </div>
          <span className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-2.5 text-amber-400">
            <Layers className="h-5 w-5" />
          </span>
        </div>
      </div>

      {/* Report Disruption Form + Active Incidents */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 lg:col-span-5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertOctagon className="h-5 w-5 text-rose-400" />
              <h2 className="text-base font-semibold text-white">
                Report Disruption
              </h2>
            </div>
            <span className="rounded-md bg-rose-500/10 px-2 py-0.5 text-[11px] font-medium text-rose-300">
              BPM + AI Engine
            </span>
          </div>

          <div className="mt-3 rounded-lg border border-slate-800 bg-slate-950/70 p-3">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Quick Demo Triggers
            </p>
            <div className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
              <button
                type="button"
                disabled={loading}
                onClick={() => runDemoPreset('internal')}
                className="flex items-center gap-1.5 rounded-lg border border-amber-500/30 bg-amber-500/10 px-2.5 py-2 text-left text-[11px] font-medium text-amber-200 transition hover:bg-amber-500/20 disabled:opacity-50"
              >
                <Zap className="h-3.5 w-3.5 shrink-0 text-amber-400" />
                Colombo Badminton Ct 1
              </button>
              <button
                type="button"
                disabled={loading}
                onClick={() => runDemoPreset('partner')}
                className="flex items-center gap-1.5 rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-2 text-left text-[11px] font-medium text-cyan-200 transition hover:bg-cyan-500/20 disabled:opacity-50"
              >
                <Flame className="h-3.5 w-3.5 shrink-0 text-cyan-400" />
                Moratuwa Futsal Turf 1
              </button>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="mt-4 space-y-3.5">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">
                Facility
              </label>
              <select
                required
                value={facilityId}
                onChange={(e) => {
                  setFacilityId(e.target.value)
                  setCourtId('')
                }}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none"
              >
                <option value="">Select facility...</option>
                {facilities.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.name} ({f.location_area})
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-300">
                  Court / Scope
                </label>
                <select
                  value={courtId}
                  disabled={!selectedFacility}
                  onChange={(e) => setCourtId(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none disabled:opacity-50"
                >
                  <option value="">Entire Venue / All Outdoor Turfs</option>
                  {(selectedFacility?.courts || []).map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} ({c.sport_type})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-slate-300">
                  Disruption Type
                </label>
                <select
                  value={disruptionType}
                  onChange={(e) => setDisruptionType(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none"
                >
                  {DISRUPTION_TYPES.map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">
                Description
              </label>
              <textarea
                required
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Describe the issue (e.g., floodlight breaker failure, turf flooding)..."
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
              />
            </div>

            <button
              type="submit"
              disabled={loading || !facilityId}
              className="w-full rounded-lg bg-rose-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-rose-500 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {loading
                ? 'Running AI Recovery...'
                : 'Log Disruption & Run AI Recovery'}
            </button>
          </form>
        </div>

        {/* Active Disruptions Feed */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 lg:col-span-7">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-white">
              Logged Disruptions ({disruptions.length})
            </h2>
            <span className="text-xs text-slate-400">
              {activeDisruptions.length} in recovery ·{' '}
              {disruptions.length - activeDisruptions.length} resolved
            </span>
          </div>

          {disruptions.length === 0 ? (
            <div className="mt-8 flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 py-14 text-center">
              <CheckCircle2 className="h-8 w-8 text-emerald-500/70" />
              <p className="mt-2 text-sm font-medium text-slate-300">
                All venues operating normally
              </p>
              <p className="mt-1 max-w-sm text-xs text-slate-500">
                Log a disruption or click a quick demo trigger to run AI court
                matching and stage BPM recovery offers.
              </p>
            </div>
          ) : (
            <div className="mt-4 max-h-[380px] space-y-3 overflow-y-auto pr-1">
              {disruptions.map((d) => {
                const isResolved = d.status === 'RESOLVED'
                return (
                  <div
                    key={d.id}
                    className={`rounded-lg border p-3.5 ${
                      isResolved
                        ? 'border-slate-800 bg-slate-950/40 opacity-75'
                        : 'border-rose-500/30 bg-rose-950/15'
                    }`}
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-semibold text-white">
                            {d.facility_name}
                          </span>
                          <span className="text-xs text-slate-400">·</span>
                          <span className="text-xs font-medium text-slate-300">
                            {d.court_name}
                          </span>
                        </div>
                        <p className="mt-1 text-xs text-slate-300">
                          <span className="font-semibold text-rose-300">
                            {d.disruption_type}:
                          </span>{' '}
                          {d.description}
                        </p>
                        <div className="mt-2 flex flex-wrap items-center gap-3 text-[11px] text-slate-400">
                          <span>Reported {formatSlotTime(d.reported_at)}</span>
                          <span>·</span>
                          <span>{d.affected_bookings_count} bookings impacted</span>
                          <span>·</span>
                          <span>{d.recovery_offers.length} offers generated</span>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                            isResolved
                              ? 'bg-emerald-500/15 text-emerald-300'
                              : 'bg-amber-500/15 text-amber-300'
                          }`}
                        >
                          {d.status}
                        </span>
                        {!isResolved && (
                          <button
                            type="button"
                            disabled={loading}
                            onClick={() => onResolveDisruption(d.id)}
                            className="rounded-md border border-emerald-500/40 bg-emerald-500/10 px-2.5 py-1 text-xs font-medium text-emerald-300 transition hover:bg-emerald-500/20 disabled:opacity-50"
                          >
                            Restore Court
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      </div>

      {/* AI Recovery Recommendations Panel (Grouped by Disrupted Booking) */}
      <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-emerald-400" />
              <h2 className="text-base font-semibold text-white">
                AI Recovery Recommendations Panel
              </h2>
            </div>
            <p className="mt-0.5 text-xs text-slate-400">
              Each disrupted booking is paired with its top AI-ranked internal
              and partner alternatives. Approve an option to dispatch it to the
              Customer Recovery Portal.
            </p>
          </div>
        </div>

        {groupedOffers.length === 0 ? (
          <div className="mt-4 rounded-xl border border-dashed border-slate-800 py-10 text-center text-xs text-slate-500">
            No recovery recommendations staged yet. Log a disruption above to
            generate AI-scored alternatives.
          </div>
        ) : (
          <div className="mt-5 space-y-5">
            {groupedOffers.map(({ bookingId, booking, offers: bookingOffers }) => {
              const first = bookingOffers[0]
              return (
                <div
                  key={bookingId}
                  className="rounded-xl border border-slate-800 bg-slate-950/60 p-4"
                >
                  {/* Disrupted Booking Header */}
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="rounded bg-rose-500/15 px-2 py-0.5 text-[11px] font-semibold text-rose-300">
                          Booking #{bookingId} · {booking?.status || 'DISRUPTED'}
                        </span>
                        <span className="text-sm font-semibold text-white">
                          {first.customer_name} ({first.sport_type})
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-slate-400">
                        Original: {first.original_facility_name} —{' '}
                        {first.original_court_name} ·{' '}
                        {formatSlotTime(first.original_start_time)}–
                        {formatTimeOnly(first.original_end_time)}
                      </p>
                    </div>
                    <span className="text-xs text-slate-400">
                      {bookingOffers.length} AI-ranked option(s)
                    </span>
                  </div>

                  {/* Ranked Offers Grid */}
                  <div className="mt-3 grid grid-cols-1 gap-3 lg:grid-cols-3">
                    {bookingOffers.map((offer) => {
                      const bd = offer.score_breakdown || {}
                      const isPartner = offer.recovery_mode === 'PARTNER_FACILITY'

                      return (
                        <div
                          key={offer.id}
                          className="flex flex-col justify-between rounded-lg border border-slate-800 bg-slate-900/70 p-3.5"
                        >
                          <div>
                            <div className="flex flex-wrap items-center justify-between gap-1.5">
                              <div className="flex items-center gap-1.5">
                                {bd.rank && (
                                  <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] font-bold text-slate-200">
                                    #{bd.rank}
                                  </span>
                                )}
                                <span
                                  className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                                    isPartner
                                      ? 'bg-indigo-500/15 text-indigo-300'
                                      : 'bg-emerald-500/15 text-emerald-300'
                                  }`}
                                >
                                  {isPartner ? 'PARTNER FACILITY' : 'INTERNAL COURT'}
                                </span>
                              </div>
                              <span
                                className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                                  BPM_BADGES[offer.bpm_state] || BPM_BADGES.EXPIRED
                                }`}
                              >
                                {offer.bpm_state}
                              </span>
                            </div>

                            <div className="mt-2.5 flex items-start justify-between gap-2">
                              <div>
                                <div className="text-sm font-semibold text-white">
                                  {offer.target_facility_name}
                                </div>
                                <div className="text-xs text-slate-300">
                                  {offer.target_court_name} ·{' '}
                                  {formatLKR(offer.target_hourly_rate_lkr)}/hr
                                </div>
                                <div className="mt-1 inline-flex items-center gap-1 text-[11px] text-emerald-300">
                                  <ArrowRight className="h-3 w-3" />
                                  {formatSlotTime(offer.proposed_start_time)}–
                                  {formatTimeOnly(offer.proposed_end_time)}
                                </div>
                              </div>
                              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-2 py-1 text-center">
                                <div className="text-[9px] uppercase text-emerald-300">
                                  AI Score
                                </div>
                                <div className="text-sm font-bold text-emerald-300">
                                  {offer.ai_score.toFixed(1)}
                                </div>
                              </div>
                            </div>

                            {/* Score Breakdown Bars */}
                            <div className="mt-3 grid grid-cols-2 gap-x-3 gap-y-1.5">
                              <ScoreBar
                                label="Time 35%"
                                value={bd.time_proximity_score || 0}
                              />
                              <ScoreBar
                                label="Distance 30%"
                                value={bd.geographic_distance_score || 0}
                              />
                              <ScoreBar
                                label="Amenity 20%"
                                value={bd.facility_quality_score || 0}
                              />
                              <ScoreBar
                                label="Preference 15%"
                                value={bd.customer_preference_score || 0}
                              />
                            </div>
                          </div>

                          <div className="mt-3 flex items-center justify-between gap-2 border-t border-slate-800 pt-2.5">
                            <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                              <Clock className="h-3 w-3" />
                              {bd.distance_km ?? 0} km · {bd.time_shift_minutes ?? 0}m
                            </span>

                            {offer.bpm_state === 'PENDING_APPROVAL' && (
                              <button
                                type="button"
                                disabled={loading}
                                onClick={() => onApproveOffer(offer.id)}
                                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-2.5 py-1.5 text-xs font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
                              >
                                <Send className="h-3 w-3" />
                                Approve & Send Offer
                              </button>
                            )}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </section>

      {/* Facility & Court Status Grid */}
      <section className="space-y-3">
        <h2 className="text-base font-semibold text-white">
          Facility & Court Status Grid
        </h2>
        <FacilitiesGrid facilities={facilities} bookings={bookings} />
      </section>
    </div>
  )
}
