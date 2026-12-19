import axios from 'axios'
import type { AnalyzeRoutesPayload, AnalyzeRoutesResponse, GeocodeResult } from '../types/routing'

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '') || ''

const client = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
})

export async function geocodeLocations(query: string): Promise<GeocodeResult[]> {
  if (query.trim().length < 2) return []
  const { data } = await client.get<{ results: GeocodeResult[] }>('/api/geocode/', {
    params: { q: query.trim() },
  })
  return data.results
}

export async function analyzeRoutes(payload: AnalyzeRoutesPayload): Promise<AnalyzeRoutesResponse> {
  const { data } = await client.post<AnalyzeRoutesResponse>('/api/routes/analyze/', payload)
  return data
}
