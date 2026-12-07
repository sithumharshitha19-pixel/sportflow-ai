import React, { useEffect, useMemo, useState } from 'react'
import {
  ArrowLeftRight,
  CheckCircle2,
  MapPin,
  Receipt,
  Smartphone,
  Sparkles,
  UserCheck,
  XCircle,
} from 'lucide-react'
import { formatLKR, formatSlotTime, formatTimeOnly } from '../api'

export default function CustomerPortal({
  offers,
  loading,
  onRespondOffer,
  onSwitchToManager,
}) {
  const sentOffers = useMemo(
    () => offers.filter((o) => o.bpm_state === 'OFFER_SENT'),
    [offers]
  )

  const [selectedOfferId, setSelectedOfferId] = useState('')
  const [receipt, setReceipt] = useState(null)
  const [declinedNotice, setDeclinedNotice] = useState(null)

  useEffect(() => {
    if (sentOffers.length > 0) {
      const stillExists = sentOffers.some(
        (o) => String(o.id) === String(selectedOfferId)
      )
      if (!stillExists) {
        setSelectedOfferId(String(sentOffers[0].id))
      }
    } else {
      setSelectedOfferId('')
    }
  }, [sentOffers, selectedOfferId])

  const activeOffer = useMemo(
    () => sentOffers.find((o) => String(o.id) === String(selectedOfferId)),
    [sentOffers, selectedOfferId]
  )

  const handleDecision = async (decision) => {
    if (!activeOffer) return
    setDeclinedNotice(null)
    const res = await onRespondOffer(activeOffer.id, decision)
    if (res?.decision === 'ACCEPTED') {
      setReceipt({
        offer: res.updated_offer,
        createdBooking: res.created_booking,
      })
    } else if (res?.decision === 'DECLINED') {
      setDeclinedNotice({
        declinedOffer: res.updated_offer,
        nextBest: res.next_best_offer,
      })
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      {/* Customer Selector Bar */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Smartphone className="h-5 w-5 text-cyan-400" />
            <div>
              <h2 className="text-sm font-semibold text-white">
                Customer Recovery Link Simulator
              </h2>
              <p className="text-xs text-slate-400">
                Inspect and respond to active recovery offers in OFFER_SENT state.
              </p>
            </div>
          </div>

          <span className="rounded-full bg-cyan-500/15 px-2.5 py-0.5 text-xs font-semibold text-cyan-300">
            {sentOffers.length} Active Link(s)
          </span>
        </div>

        {sentOffers.length > 0 && (
          <div className="mt-3">
            <label className="mb-1 block text-xs font-medium text-slate-300">
              Select Affected Customer / Recovery Offer
            </label>
            <select
              value={selectedOfferId}
              onChange={(e) => {
                setSelectedOfferId(e.target.value)
                setReceipt(null)
                setDeclinedNotice(null)
              }}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
            >
              {sentOffers.map((o) => (
                <option key={o.id} value={o.id}>
                  {o.customer_name} — {o.sport_type} (#{o.original_booking_id}) →{' '}
                  {o.target_facility_name} ({o.target_court_name})
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {/* Live Booking Transfer Confirmation Receipt */}
      {receipt && (
        <div className="mx-auto max-w-md rounded-2xl border border-emerald-500/40 bg-gradient-to-b from-emerald-950/40 to-slate-900 p-6 shadow-xl">
          <div className="flex items-center justify-between">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/20 px-3 py-1 text-xs font-semibold text-emerald-300">
              <CheckCircle2 className="h-4 w-4" />
              Transfer Confirmed
            </span>
            <Receipt className="h-5 w-5 text-emerald-400" />
          </div>

          <h3 className="mt-4 text-lg font-bold text-white">
            Booking Transfer Receipt
          </h3>
          <p className="mt-1 text-xs text-slate-300">
            Your game is confirmed, {receipt.offer.customer_name}. Your original
            reservation #{receipt.offer.original_booking_id} has been transferred
            with zero rebooking fees.
          </p>

          <div className="mt-4 space-y-2.5 rounded-xl border border-slate-800 bg-slate-950/80 p-4 text-xs">
            <div className="flex justify-between">
              <span className="text-slate-400">New Booking ID</span>
              <span className="font-mono font-bold text-emerald-300">
                #{receipt.createdBooking?.id}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Venue</span>
              <span className="font-semibold text-white">
                {receipt.offer.target_facility_name}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Court</span>
              <span className="text-slate-200">
                {receipt.offer.target_court_name}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Confirmed Slot</span>
              <span className="text-emerald-300">
                {formatSlotTime(receipt.offer.proposed_start_time)}–
                {formatTimeOnly(receipt.offer.proposed_end_time)}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Rate</span>
              <span className="text-slate-200">
                {formatLKR(receipt.offer.target_hourly_rate_lkr)}/hr
              </span>
            </div>
            <div className="flex justify-between border-t border-slate-800 pt-2">
              <span className="text-slate-400">Status</span>
              <span className="font-semibold text-emerald-400">CONFIRMED</span>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setReceipt(null)}
            className="mt-4 w-full rounded-xl border border-slate-700 bg-slate-800 py-2 text-xs font-semibold text-slate-200 transition hover:bg-slate-700"
          >
            Done
          </button>
        </div>
      )}

      {/* Declined Fallback Notification */}
      {declinedNotice && (
        <div className="mx-auto max-w-md rounded-xl border border-amber-500/30 bg-amber-950/20 p-4 text-xs">
          <div className="flex items-center gap-2 font-semibold text-amber-300">
            <XCircle className="h-4 w-4" />
            Alternative Declined
          </div>
          <p className="mt-1 text-slate-300">
            {declinedNotice.nextBest
              ? `SportFlow AI surfaced the next best option: ${declinedNotice.nextBest.target_facility_name} (${declinedNotice.nextBest.target_court_name}, AI Score ${declinedNotice.nextBest.ai_score}). Approve it in the Facility Manager Console to send.`
              : 'Offer marked DECLINED. No additional fallback slots were found.'}
          </p>
        </div>
      )}

      {/* Mobile-Friendly Recovery Offer Card */}
      {activeOffer ? (
        <div className="mx-auto max-w-md overflow-hidden rounded-3xl border border-slate-700/80 bg-slate-900 shadow-2xl">
          {/* Simulated Mobile Top Bar */}
          <div className="bg-gradient-to-r from-emerald-600 to-cyan-600 px-5 py-4 text-slate-950">
            <div className="flex items-center justify-between text-[11px] font-bold uppercase tracking-wider">
              <span>SportFlow AI Recovery Pass</span>
              <span>Match {activeOffer.ai_score.toFixed(1)}%</span>
            </div>
            <h3 className="mt-1 text-lg font-extrabold">
              Hi {activeOffer.customer_name}, we saved your game!
            </h3>
            <p className="text-xs font-medium text-slate-900/80">
              Your {activeOffer.sport_type} court had an unexpected outage. Review
              your AI-matched replacement below.
            </p>
          </div>

          <div className="space-y-4 p-5">
            {/* Side-by-Side Comparison */}
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="rounded-xl border border-rose-500/30 bg-rose-950/20 p-3.5 text-xs">
                <span className="text-[10px] font-bold uppercase tracking-wider text-rose-300">
                  Original (Disrupted)
                </span>
                <div className="mt-1.5 font-semibold text-slate-200">
                  {activeOffer.original_facility_name}
                </div>
                <div className="text-slate-400">
                  {activeOffer.original_court_name}
                </div>
                <div className="mt-2 text-[11px] text-slate-400">
                  {formatSlotTime(activeOffer.original_start_time)} –{' '}
                  {formatTimeOnly(activeOffer.original_end_time)}
                </div>
              </div>

              <div className="rounded-xl border border-emerald-500/40 bg-emerald-950/25 p-3.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-300">
                    Recommended
                  </span>
                  <span className="inline-flex items-center gap-0.5 text-[10px] font-bold text-emerald-300">
                    <Sparkles className="h-3 w-3" />
                    {activeOffer.ai_score.toFixed(1)}
                  </span>
                </div>
                <div className="mt-1.5 font-semibold text-white">
                  {activeOffer.target_facility_name}
                </div>
                <div className="text-slate-300">
                  {activeOffer.target_court_name}
                </div>
                <div className="mt-2 font-medium text-emerald-300">
                  {formatSlotTime(activeOffer.proposed_start_time)} –{' '}
                  {formatTimeOnly(activeOffer.proposed_end_time)}
                </div>
              </div>
            </div>

            {/* Distance & Metadata */}
            <div className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/70 px-3.5 py-2.5 text-xs">
              <span className="inline-flex items-center gap-1.5 text-slate-300">
                <MapPin className="h-3.5 w-3.5 text-cyan-400" />
                Distance:{' '}
                <strong className="text-white">
                  {activeOffer.score_breakdown?.distance_km ?? 0} km
                </strong>
              </span>
              <span className="inline-flex items-center gap-1.5 text-slate-300">
                <ArrowLeftRight className="h-3.5 w-3.5 text-emerald-400" />
                {activeOffer.recovery_mode === 'PARTNER_FACILITY'
                  ? 'Partner Venue'
                  : 'Same Venue'}
              </span>
            </div>

            {activeOffer.score_breakdown?.explanation && (
              <p className="text-xs leading-relaxed text-slate-300">
                {activeOffer.score_breakdown.explanation}
              </p>
            )}

            {/* Action Buttons */}
            <div className="grid grid-cols-2 gap-3 pt-1">
              <button
                type="button"
                disabled={loading}
                onClick={() => handleDecision('DECLINED')}
                className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs font-semibold text-rose-300 transition hover:bg-rose-500/20 disabled:opacity-50"
              >
                Decline
              </button>
              <button
                type="button"
                disabled={loading}
                onClick={() => handleDecision('ACCEPTED')}
                className="rounded-xl bg-emerald-500 px-4 py-3 text-xs font-bold text-slate-950 transition hover:bg-emerald-400 disabled:opacity-50"
              >
                Accept Alternative
              </button>
            </div>
          </div>
        </div>
      ) : (
        !receipt && (
          <div className="rounded-2xl border border-dashed border-slate-800 bg-slate-900/40 px-6 py-14 text-center">
            <UserCheck className="mx-auto h-9 w-9 text-slate-500" />
            <h3 className="mt-3 text-sm font-semibold text-slate-200">
              No active customer recovery links right now
            </h3>
            <p className="mx-auto mt-1 max-w-sm text-xs text-slate-400">
              Log a disruption in the Facility Manager Console and click{' '}
              <strong className="text-slate-200">Approve & Send Offer</strong>{' '}
              to dispatch a live customer recovery link here.
            </p>
            <button
              type="button"
              onClick={onSwitchToManager}
              className="mt-4 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-emerald-500"
            >
              Go to Facility Manager Console
            </button>
          </div>
        )
      )}
    </div>
  )
}
