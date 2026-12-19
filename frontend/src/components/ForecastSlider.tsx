import { useEffect, useState } from 'react'
import { Flame, Pause, Play } from 'lucide-react'
import { RISK_COLORS, RISK_LABELS } from '../utils/formatters'
import type { RiskLevel } from '../types/routing'

interface ForecastSliderProps {
  departureTimeIso?: string
  forecastHour: number
  onChangeHour: (hour: number) => void
  showHeatmap: boolean
  onToggleHeatmap: () => void
  disabled?: boolean
}

const LEGEND_ORDER: RiskLevel[] = ['LOW', 'MODERATE', 'HIGH', 'SEVERE', 'NO_TRAVEL']

export function ForecastSlider({
  departureTimeIso,
  forecastHour,
  onChangeHour,
  showHeatmap,
  onToggleHeatmap,
  disabled,
}: ForecastSliderProps) {
  const [playing, setPlaying] = useState(false)

  useEffect(() => {
    if (!playing || disabled) return
    const id = setInterval(() => {
      onChangeHour(forecastHour >= 48 ? 0 : forecastHour + 1)
    }, 350)
    return () => clearInterval(id)
  }, [playing, forecastHour, onChangeHour, disabled])

  const forecastTimeLabel = departureTimeIso
    ? new Date(new Date(departureTimeIso).getTime() + forecastHour * 3600 * 1000).toLocaleString(
        undefined,
        { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }
      )
    : `+${forecastHour}h from departure`

  return (
    <div className="bg-slate-900/95 border-t border-slate-800 px-4 py-2.5 flex flex-wrap items-center justify-between gap-4">
      <div className="flex items-center gap-3 flex-1 min-w-[280px]">
        <button
          type="button"
          disabled={disabled}
          onClick={() => setPlaying((p) => !p)}
          title={playing ? 'Pause forecast playback' : 'Play 0–48h forecast'}
          className="w-8 h-8 rounded-lg bg-slate-800 hover:bg-slate-700 disabled:opacity-40 flex items-center justify-center text-sky-400 cursor-pointer shrink-0"
        >
          {playing ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
        </button>

        <div className="flex-1">
          <div className="flex items-center justify-between text-xs mb-1">
            <span className="font-semibold text-slate-200">
              Corridor Weather Forecast:{' '}
              <span className="text-sky-400">+{forecastHour}h</span>
            </span>
            <span className="text-slate-400 text-[11px]">{forecastTimeLabel}</span>
          </div>
          <input
            type="range"
            min={0}
            max={48}
            step={1}
            disabled={disabled}
            value={forecastHour}
            onChange={(e) => {
              setPlaying(false)
              onChangeHour(Number(e.target.value))
            }}
            className="w-full accent-sky-400 cursor-pointer disabled:opacity-40"
          />
          <div className="flex justify-between text-[10px] text-slate-500 mt-0.5">
            <span>0h (Departure)</span>
            <span>24h</span>
            <span>48h</span>
          </div>
        </div>
      </div>

      <div className="flex items-center gap-4 flex-wrap">
        <button
          type="button"
          disabled={disabled}
          onClick={onToggleHeatmap}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium border flex items-center gap-1.5 transition cursor-pointer disabled:opacity-40 ${
            showHeatmap
              ? 'bg-orange-500/15 border-orange-500/40 text-orange-300'
              : 'bg-slate-800 border-slate-700 text-slate-400'
          }`}
        >
          <Flame className="w-3.5 h-3.5" />
          Heatmap {showHeatmap ? 'On' : 'Off'}
        </button>

        <div className="flex items-center gap-2.5 text-[11px] text-slate-300">
          {LEGEND_ORDER.map((level) => (
            <span key={level} className="inline-flex items-center gap-1">
              <span
                className="w-2.5 h-2.5 rounded-full"
                style={{ backgroundColor: RISK_COLORS[level] }}
              />
              {RISK_LABELS[level]}
            </span>
          ))}
        </div>
      </div>
    </div>
  )
}
