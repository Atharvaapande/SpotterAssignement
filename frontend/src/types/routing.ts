export type RiskLevel = 'LOW' | 'MODERATE' | 'HIGH' | 'SEVERE' | 'NO_TRAVEL'

export interface GeocodeResult {
  label: string
  lat: number
  lon: number
}

export interface ForecastSlot {
  h: number
  w: number
  r: number
  s: number
  risk: RiskLevel
  score: number
}

export interface CheckpointWeather {
  wind_mph: number
  rain_in_hr: number
  snow_in_hr: number
  forecast_available: boolean
}

export interface Checkpoint {
  distance_miles: number
  latitude: number
  longitude: number
  eta: string
  weather: CheckpointWeather
  risk: RiskLevel
  risk_score: number
  wind_risk: RiskLevel
  rain_risk: RiskLevel
  snow_risk: RiskLevel
  load_rule_applied: boolean
  forecast_48h: ForecastSlot[]
}

export interface RouteOption {
  id: string
  name: string
  summary: string
  distance_miles: number
  duration_seconds: number
  geometry: {
    type: 'LineString'
    coordinates: [number, number][]
  }
  severe_miles: number
  high_miles: number
  no_travel_miles: number
  moderate_miles: number
  low_miles: number
  average_risk: number
  overall_risk: RiskLevel
  is_recommended: boolean
  checkpoints: Checkpoint[]
}

export interface AnalyzeRoutesResponse {
  origin: GeocodeResult
  destination: GeocodeResult
  departure_time: string
  load_weight_lb: number
  checkpoint_interval_miles: 10 | 25 | 50
  recommended_route_id: string | null
  has_safe_route: boolean
  routes: RouteOption[]
}

export interface AnalyzeRoutesPayload {
  origin: GeocodeResult | string
  destination: GeocodeResult | string
  departure_time: string
  load_weight_lb: number
  checkpoint_interval_miles: 10 | 25 | 50
}
