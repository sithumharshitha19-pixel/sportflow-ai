import React, { useCallback, useEffect, useState } from 'react'
import {
  Activity,
  BarChart3,
  LayoutDashboard,
  RotateCcw,
  Smartphone,
} from 'lucide-react'
import { api } from './api'
import AnalyticsAndBpmn from './components/AnalyticsAndBpmn'
import CustomerPortal from './components/CustomerPortal'
import ManagerConsole from './components/ManagerConsole'

const TABS = [
  {
    id: 'manager',
    label: 'Facility Manager Console',
    icon: LayoutDashboard,
  },
  {
    id: 'customer',
    label: 'Customer Recovery Portal',
    icon: Smartphone,
  },
  {
    id: 'analytics',
    label: 'Recovery Analytics & BPMN Flow',
    icon: BarChart3,
  },
]

export default function App() {
  const [activeTab, setActiveTab] = useState('manager')
  const [kpis, setKpis] = useState(null)
  const [aiWeights, setAiWeights] = useState(null)
  const [facilities, setFacilities] = useState([])
  const [courts, setCourts] = useState([])
  const [bookings, setBookings] = useState([])
  const [disruptions, setDisruptions] = useState([])
  const [offers, setOffers] = useState([])
  const [loading, setLoading] = useState(false)
  const [banner, setBanner] = useState(null)

  const refreshAll = useCallback(async () => {
    const overview = await api.getOverview()
    setKpis(overview.kpis)
    setAiWeights(overview.ai_weights)
    setFacilities(overview.facilities)
    setCourts(overview.courts)
    setBookings(overview.bookings)
    setDisruptions(overview.disruptions)
    setOffers(overview.recovery_offers)
  }, [])

  useEffect(() => {
    refreshAll().catch((err) =>
      setBanner({ type: 'error', text: err.message })
    )
  }, [refreshAll])

  const runAction = async (fn, successMsg) => {
    setLoading(true)
    setBanner(null)
    try {
      const result = await fn()
      await refreshAll()
      if (successMsg) {
        setBanner({
          type: 'success',
          text:
            typeof successMsg === 'function' ? successMsg(result) : successMsg,
        })
      }
      return result
    } catch (err) {
      setBanner({ type: 'error', text: err.message })
      return null
    } finally {
      setLoading(false)
    }
  }

  const sentOffersCount = offers.filter((o) => o.bpm_state === 'OFFER_SENT').length

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Unified Header */}
      <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-slate-950/95 backdrop-blur-md">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-4 py-3.5">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-500 to-cyan-500 shadow-lg shadow-emerald-500/20">
                <Activity className="h-5 w-5 text-slate-950" />
              </div>
              <div>
                <div className="flex items-baseline gap-2">
                  <h1 className="text-lg font-extrabold tracking-tight text-white">
                    SportFlow AI
                  </h1>
                  <span className="text-xs font-medium text-emerald-400">
                    Keep the Game Going.
                  </span>
                </div>
                <p className="text-[11px] text-slate-400">
                  Sri Lankan Sports Venue Disruption Recovery & BPMN 2.0 Engine
                </p>
              </div>
            </div>

            <button
              type="button"
              disabled={loading}
              onClick={() =>
                runAction(
                  () => api.resetDemo(),
                  'Demo database reset to fresh Sri Lankan venues & 12 bookings.'
                )
              }
              className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-300 transition hover:bg-amber-500/20 disabled:opacity-50"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Reset Demo Data
            </button>
          </div>

          {/* Navigation Tabs */}
          <nav className="-mb-px flex flex-wrap gap-2 pb-0">
            {TABS.map((tab) => {
              const Icon = tab.icon
              const isActive = activeTab === tab.id
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveTab(tab.id)}
                  className={`inline-flex items-center gap-2 border-b-2 px-3 py-2.5 text-xs font-semibold transition sm:text-sm ${
                    isActive
                      ? 'border-emerald-400 text-emerald-300'
                      : 'border-transparent text-slate-400 hover:border-slate-700 hover:text-slate-200'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  <span>{tab.label}</span>
                  {tab.id === 'customer' && sentOffersCount > 0 && (
                    <span className="rounded-full bg-cyan-500/20 px-2 py-0.5 text-[10px] font-bold text-cyan-300">
                      {sentOffersCount}
                    </span>
                  )}
                </button>
              )
            })}
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6">
        {banner && (
          <div
            className={`flex items-center justify-between rounded-xl border px-4 py-3 text-xs font-medium ${
              banner.type === 'error'
                ? 'border-rose-500/40 bg-rose-500/10 text-rose-200'
                : 'border-emerald-500/40 bg-emerald-500/10 text-emerald-200'
            }`}
          >
            <span>{banner.text}</span>
            <button
              type="button"
              onClick={() => setBanner(null)}
              className="ml-4 text-xs underline opacity-75 hover:opacity-100"
            >
              Dismiss
            </button>
          </div>
        )}

        {activeTab === 'manager' && (
          <ManagerConsole
            facilities={facilities}
            courts={courts}
            bookings={bookings}
            disruptions={disruptions}
            offers={offers}
            loading={loading}
            onTriggerDisruption={(payload) =>
              runAction(
                () => api.createDisruption(payload),
                (res) =>
                  `Disruption logged at ${res.facility_name}: ${res.affected_bookings_count} booking(s) impacted, ${res.recovery_offers.length} AI recovery offer(s) generated.`
              )
            }
            onApproveOffer={(id) =>
              runAction(
                () => api.approveOffer(id),
                'Offer approved and sent (OFFER_SENT). Open Customer Recovery Portal to simulate player response.'
              )
            }
            onResolveDisruption={(id) =>
              runAction(
                () => api.resolveDisruption(id),
                'Disruption resolved and affected courts restored to AVAILABLE.'
              )
            }
          />
        )}

        {activeTab === 'customer' && (
          <CustomerPortal
            offers={offers}
            loading={loading}
            onRespondOffer={(id, decision) =>
              runAction(
                () => api.respondOffer(id, decision),
                (res) =>
                  res.decision === 'ACCEPTED'
                    ? `Booking transfer confirmed! New booking #${res.created_booking?.id} created.`
                    : res.next_best_offer
                      ? `Offer declined. Next best option (${res.next_best_offer.target_facility_name} — ${res.next_best_offer.target_court_name}) surfaced in Facility Manager Console.`
                      : 'Offer declined.'
              )
            }
            onSwitchToManager={() => setActiveTab('manager')}
          />
        )}

        {activeTab === 'analytics' && (
          <AnalyticsAndBpmn
            kpis={kpis}
            aiWeights={aiWeights}
            disruptions={disruptions}
            bookings={bookings}
            offers={offers}
          />
        )}
      </main>
    </div>
  )
}
