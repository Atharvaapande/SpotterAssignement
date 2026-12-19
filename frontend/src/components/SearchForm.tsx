import { useEffect, useRef, useState } from 'react'
import { Calendar, Loader2, MapPin, Navigation, Scale } from 'lucide-react'
import { geocodeLocations } from '../services/api'
import type { AnalyzeRoutesPayload, GeocodeResult } from '../types/routing'

interface SearchFormProps {
  loading: boolean
  onAnalyze: (payload: AnalyzeRoutesPayload) => void
}

interface LocationFieldProps {
  label: string
  placeholder: string
  value: string
  onChangeText: (text: string) => void
  onSelect: (item: GeocodeResult) => void
  icon: 'origin' | 'destination'
}

function LocationAutocomplete({
  label,
  placeholder,
  value,
  onChangeText,
  onSelect,
  icon,
}: LocationFieldProps) {
  const [suggestions, setSuggestions] = useState<GeocodeResult[]>([])
  const [open, setOpen] = useState(false)
  const [searching, setSearching] = useState(false)
  const containerRef = useRef<HTMLDivElement>(null)
  const skipFetchRef = useRef(false)

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  useEffect(() => {
    if (skipFetchRef.current) {
      skipFetchRef.current = false
      return
    }
    if (value.trim().length < 2) {
      setSuggestions([])
      return
    }
    const timer = setTimeout(async () => {
      setSearching(true)
      try {
        const res = await geocodeLocations(value)
        setSuggestions(res)
        setOpen(res.length > 0)
      } catch {
        setSuggestions([])
      } finally {
        setSearching(false)
      }
    }, 300)
    return () => clearTimeout(timer)
  }, [value])

  return (
    <div ref={containerRef} className="relative flex-1 min-w-[200px]">
      <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
        {label}
      </label>
      <div className="relative">
        {icon === 'origin' ? (
          <Navigation className="w-4 h-4 text-sky-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
        ) : (
          <MapPin className="w-4 h-4 text-emerald-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
        )}
        <input
          type="text"
          value={value}
          onChange={(e) => onChangeText(e.target.value)}
          onFocus={() => suggestions.length > 0 && setOpen(true)}
          placeholder={placeholder}
          required
          className="w-full bg-slate-900 border border-slate-700/80 rounded-lg pl-9 pr-8 py-2 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-sky-500/50 focus:border-sky-500"
        />
        {searching && (
          <Loader2 className="w-3.5 h-3.5 text-slate-400 animate-spin absolute right-2.5 top-1/2 -translate-y-1/2" />
        )}
      </div>
      {open && suggestions.length > 0 && (
        <ul className="absolute z-50 mt-1 w-full bg-slate-900 border border-slate-700 rounded-lg shadow-xl max-h-52 overflow-y-auto">
          {suggestions.map((item, idx) => (
            <li key={`${item.lat}-${item.lon}-${idx}`}>
              <button
                type="button"
                onClick={() => {
                  skipFetchRef.current = true
                  onSelect(item)
                  setOpen(false)
                }}
                className="w-full text-left px-3 py-2 text-xs text-slate-200 hover:bg-slate-800 border-b border-slate-800/70 last:border-none truncate"
              >
                {item.label}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

function defaultDepartureLocal(): string {
  const d = new Date(Date.now() + 60 * 60 * 1000)
  d.setMinutes(0, 0, 0)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export function SearchForm({ loading, onAnalyze }: SearchFormProps) {
  const [originText, setOriginText] = useState('New York, NY')
  const [originCoord, setOriginCoord] = useState<GeocodeResult | null>({
    label: 'New York, NY',
    lat: 40.7128,
    lon: -74.006,
  })
  const [destText, setDestText] = useState('Boston, MA')
  const [destCoord, setDestCoord] = useState<GeocodeResult | null>({
    label: 'Boston, MA',
    lat: 42.3601,
    lon: -71.0589,
  })
  const [departure, setDeparture] = useState(defaultDepartureLocal)
  const [loadWeight, setLoadWeight] = useState('35000')
  const [intervalMiles, setIntervalMiles] = useState<10 | 25 | 50>(25)

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const isoDeparture = new Date(departure).toISOString()
    onAnalyze({
      origin: originCoord ?? originText,
      destination: destCoord ?? destText,
      departure_time: isoDeparture,
      load_weight_lb: Math.max(0, Number(loadWeight) || 0),
      checkpoint_interval_miles: intervalMiles,
    })
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-slate-900/90 border-b border-slate-800 px-4 py-3 flex flex-wrap items-end gap-3"
    >
      <LocationAutocomplete
        label="Origin"
        placeholder="City, state or address"
        value={originText}
        onChangeText={(t) => {
          setOriginText(t)
          setOriginCoord(null)
        }}
        onSelect={(item) => {
          setOriginText(item.label)
          setOriginCoord(item)
        }}
        icon="origin"
      />

      <LocationAutocomplete
        label="Destination"
        placeholder="City, state or address"
        value={destText}
        onChangeText={(t) => {
          setDestText(t)
          setDestCoord(null)
        }}
        onSelect={(item) => {
          setDestText(item.label)
          setDestCoord(item)
        }}
        icon="destination"
      />

      <div className="w-48">
        <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
          Departure
        </label>
        <div className="relative">
          <Calendar className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
          <input
            type="datetime-local"
            value={departure}
            onChange={(e) => setDeparture(e.target.value)}
            required
            className="w-full bg-slate-900 border border-slate-700/80 rounded-lg pl-9 pr-2.5 py-2 text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-sky-500/50"
          />
        </div>
      </div>

      <div className="w-36">
        <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
          Load Weight (lb)
        </label>
        <div className="relative">
          <Scale className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
          <input
            type="number"
            min={0}
            max={120000}
            step={500}
            value={loadWeight}
            onChange={(e) => setLoadWeight(e.target.value)}
            required
            className="w-full bg-slate-900 border border-slate-700/80 rounded-lg pl-9 pr-2.5 py-2 text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-sky-500/50"
          />
        </div>
      </div>

      <div className="w-36">
        <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
          Checkpoints
        </label>
        <select
          value={intervalMiles}
          onChange={(e) => setIntervalMiles(Number(e.target.value) as 10 | 25 | 50)}
          className="w-full bg-slate-900 border border-slate-700/80 rounded-lg px-3 py-2 text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-sky-500/50"
        >
          <option value={10}>Every 10 mi</option>
          <option value={25}>Every 25 mi</option>
          <option value={50}>Every 50 mi</option>
        </select>
      </div>

      <button
        type="submit"
        disabled={loading}
        className="h-[38px] px-5 rounded-lg bg-sky-500 hover:bg-sky-400 disabled:bg-sky-500/50 text-slate-950 font-semibold text-sm transition flex items-center gap-2 cursor-pointer"
      >
        {loading && <Loader2 className="w-4 h-4 animate-spin" />}
        {loading ? 'Analyzing...' : 'Analyze Routes'}
      </button>
    </form>
  )
}
