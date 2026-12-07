import React from 'react'
import { Building2, Calendar, MapPin, Star, Users } from 'lucide-react'
import { formatLKR, formatSlotTime, formatTimeOnly } from '../api'

const BOOKING_BADGE = {
  CONFIRMED: 'bg-emerald-500/15 text-emerald-300',
  DISRUPTED: 'bg-rose-500/15 text-rose-300',
  RECOVERED: 'bg-cyan-500/15 text-cyan-300',
  CANCELLED: 'bg-slate-700/50 text-slate-400',
}

export default function FacilitiesGrid({ facilities, bookings }) {
  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
      {facilities.map((facility) => {
        const disruptedCount = facility.courts.filter(
          (c) => c.status === 'DISRUPTED'
        ).length
        const facilityBookings = bookings.filter(
          (b) => b.facility_id === facility.id && b.status !== 'CANCELLED'
        )

        return (
          <div
            key={facility.id}
            className="flex flex-col rounded-xl border border-slate-800 bg-slate-900/70 p-5"
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <Building2 className="h-4 w-4 text-emerald-400" />
                  <h3 className="font-semibold text-white">{facility.name}</h3>
                </div>
                <div className="mt-1 flex items-center gap-3 text-xs text-slate-400">
                  <span className="inline-flex items-center gap-1">
                    <MapPin className="h-3.5 w-3.5 text-slate-500" />
                    {facility.location_area}
                  </span>
                  <span className="inline-flex items-center gap-1 text-amber-400">
                    <Star className="h-3.5 w-3.5 fill-amber-400" />
                    {facility.amenity_score.toFixed(1)}
                  </span>
                </div>
              </div>
              <span
                className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
                  disruptedCount > 0
                    ? 'bg-rose-500/15 text-rose-300 ring-1 ring-rose-500/30'
                    : 'bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/30'
                }`}
              >
                {disruptedCount > 0
                  ? `${disruptedCount} Disrupted`
                  : 'All Operational'}
              </span>
            </div>

            {/* Courts List */}
            <div className="mt-4 space-y-2">
              {facility.courts.map((court) => {
                const isDisrupted = court.status === 'DISRUPTED'
                const courtBookings = facilityBookings.filter(
                  (b) => b.court_id === court.id
                )

                return (
                  <div
                    key={court.id}
                    className={`rounded-lg border px-3 py-2 text-xs ${
                      isDisrupted
                        ? 'border-rose-500/30 bg-rose-950/20'
                        : 'border-slate-800 bg-slate-950/60'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div>
                        <div className="font-medium text-slate-200">
                          {court.name}
                        </div>
                        <div className="mt-0.5 flex items-center gap-2 text-[11px] text-slate-400">
                          <span>{court.sport_type}</span>
                          <span>·</span>
                          <span className="inline-flex items-center gap-1">
                            <Users className="h-3 w-3" />
                            {court.capacity}
                          </span>
                          <span>·</span>
                          <span>{formatLKR(court.hourly_rate_lkr)}/hr</span>
                        </div>
                      </div>
                      <span
                        className={`rounded-md px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${
                          isDisrupted
                            ? 'bg-rose-500/20 text-rose-300'
                            : 'bg-emerald-500/15 text-emerald-300'
                        }`}
                      >
                        {court.status}
                      </span>
                    </div>

                    {courtBookings.length > 0 && (
                      <div className="mt-2 space-y-1 border-t border-slate-800/80 pt-1.5">
                        {courtBookings.map((b) => (
                          <div
                            key={b.id}
                            className="flex items-center justify-between gap-2 text-[11px]"
                          >
                            <span className="inline-flex items-center gap-1 truncate text-slate-300">
                              <Calendar className="h-3 w-3 shrink-0 text-slate-500" />
                              <span className="truncate">{b.customer_name}</span>
                              <span className="text-slate-500">·</span>
                              <span className="text-slate-400">
                                {formatSlotTime(b.start_time)}–{formatTimeOnly(b.end_time)}
                              </span>
                            </span>
                            <span
                              className={`shrink-0 rounded px-1.5 py-0.5 text-[9px] font-semibold ${
                                BOOKING_BADGE[b.status] || BOOKING_BADGE.CANCELLED
                              }`}
                            >
                              {b.status}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          </div>
        )
      })}
    </div>
  )
}
