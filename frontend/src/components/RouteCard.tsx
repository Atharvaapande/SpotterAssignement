import { AlertTriangle, CheckCircle2, Clock, Route as RouteIcon } from 'lucide-react'
import type { RouteOption } from '../types/routing'
import { RISK_BADGE_CLASSES, RISK_LABELS, ROUTE_LINE_COLORS, formatDuration } from '../utils/formatters'

interface RouteCardProps {
  route: RouteOption
  index: number
  selected: boolean
  onSelect: () => void
}

export function RouteCard({ route, index, selected, onSelect }: RouteCardProps) {
  const lineColor = ROUTE_LINE_COLORS[index % ROUTE_LINE_COLORS.length]

  return (
    <button
      type="button"
      onClick={onSelect}
      className={`w-full text-left rounded-xl p-3.5 border transition cursor-pointer ${
        selected
          ? 'bg-slate-800/95 border-sky-500/80 shadow-lg shadow-sky-950/30'
          : 'bg-slate-900/70 border-slate-800 hover:border-slate-700 hover:bg-slate-900'
      }`}
    >
      <div className="flex items-start justify-between gap-2 mb-2">
        <div className="flex items-center gap-2 min-w-0">
          <span
            className="w-3 h-3 rounded-full shrink-0"
            style={{ backgroundColor: lineColor }}
          />
          <span className="font-semibold text-sm text-slate-100 truncate">
            {route.name}
          </span>
          {route.is_recommended && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
              <CheckCircle2 className="w-3 h-3" />
              Recommended
            </span>
          )}
          {route.no_travel_miles > 0 && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-purple-500/20 text-purple-300 border border-purple-500/40">
              <AlertTriangle className="w-3 h-3" />
              No Travel
            </span>
          )}
        </div>
        <span
          className={`px-2 py-0.5 rounded-md text-[11px] font-semibold border shrink-0 ${
            RISK_BADGE_CLASSES[route.overall_risk]
          }`}
        >
          {RISK_LABELS[route.overall_risk]}
        </span>
      </div>

      <p className="text-xs text-slate-400 truncate mb-2.5">{route.summary}</p>

      <div className="flex items-center gap-4 text-xs text-slate-200 mb-3">
        <span className="inline-flex items-center gap-1.5 font-medium">
          <Clock className="w-3.5 h-3.5 text-slate-400" />
          {formatDuration(route.duration_seconds)}
        </span>
        <span className="inline-flex items-center gap-1.5 font-medium">
          <RouteIcon className="w-3.5 h-3.5 text-slate-400" />
          {route.distance_miles.toFixed(1)} mi
        </span>
      </div>

      <div className="grid grid-cols-3 gap-2 pt-2.5 border-t border-slate-800/80 text-[11px]">
        <div>
          <div className="text-slate-400">Severe</div>
          <div className={`font-semibold ${route.severe_miles > 0 ? 'text-red-400' : 'text-slate-200'}`}>
            {route.severe_miles.toFixed(1)} mi
          </div>
        </div>
        <div>
          <div className="text-slate-400">High</div>
          <div className={`font-semibold ${route.high_miles > 0 ? 'text-orange-400' : 'text-slate-200'}`}>
            {route.high_miles.toFixed(1)} mi
          </div>
        </div>
        <div>
          <div className="text-slate-400">Avg Risk</div>
          <div className="font-semibold text-slate-200">{route.average_risk.toFixed(2)}</div>
        </div>
      </div>
    </button>
  )
}
