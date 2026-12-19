# Spotter — Weather-Aware Truck Routing

A full-stack **React + TypeScript + Django REST Framework** application that helps truck drivers choose the safest route based on ETA-aligned weather forecasts, cargo load weight rules, and travel time.

## Key Features

- **3 Alternative Routes:** Uses OSRM (`alternatives=3` with perpendicular waypoint fallback) to generate 3 distinct driving routes between any origin and destination, with live Photon/Nominatim location autocomplete.
- **ETA-Aligned Checkpoints (10 / 25 / 50 miles):** Samples route polylines using Haversine distance interpolation and computes checkpoint ETAs using segment-level OSRM durations.
- **Batched Weather Integration:** Queries Open-Meteo in batched, cached requests for all checkpoints across all 3 routes, converting units (`mph`, `in/hr`) and returning a 0–48 hour hourly forecast window.
- **Truck Load-Aware Risk Engine:**
  - Classifies wind (`<25`, `25–34`, `35–44`, `45–54`, `≥55 mph`), rain (`<0.10`, `0.10–0.25`, `0.25–0.50`, `0.50–1.00`, `>1.00 in/hr`), and snow (`<0.5`, `0.5–1.0`, `1.0–2.0`, `2.0–3.0`, `>3.0 in/hr`).
  - Applies load-weight overrides (`≥55 mph → No Travel`, `45–54 mph + >30,000 lb → No Travel`, `35–44 mph + >40,000 lb → Severe`).
  - Overall checkpoint risk is the maximum individual weather severity; route `average_risk` is distance-weighted across checkpoint Voronoi segments.
- **Lexicographical Safety Ranking:** Excludes routes with `No Travel` miles and ranks safe routes by:
  1. Fewest Severe miles
  2. Fewest High miles
  3. Lowest distance-weighted average risk
  4. Shortest travel time
- **Interactive WebGL Map & 0–48h Heatmap:** Built with MapLibre GL JS (zero API keys required) featuring route highlighting, clickable risk-colored checkpoint popups, and a 60fps 0–48 hour corridor weather heatmap slider.

## Architecture

```
backend/
├── config/           # Django settings, CORS, caching, URLs
├── routing/          # Geocoding, OSRM 3-route orchestration, REST API views
├── weather/          # Haversine checkpoint interpolation, Open-Meteo batching
├── risk_engine/      # Wind/rain/snow classifiers, load rules, route metrics
├── recommendations/  # Lexicographical safety ranking & No Travel guard
└── tests/            # Unit & API integration tests

frontend/
└── src/
    ├── components/   # SearchForm, RouteCard, RouteMap, ForecastSlider
    ├── services/     # Axios API client
    ├── types/        # TypeScript contracts
    └── utils/        # Risk colors, duration & ETA formatters
```

## Local Development

### 1. Backend (Django)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py runserver 8000
```

Run backend tests:
```bash
python manage.py test tests --verbosity=2
```

### 2. Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` requests to `http://127.0.0.1:8000`.

## API Endpoints

- `GET /api/health/` — Health check
- `GET /api/geocode/?q=<query>` — Location autocomplete
- `POST /api/routes/analyze/` — Analyze 3 routes, checkpoints, weather, risk, and recommendation

## Deployment

- **Backend (Render):** Uses `render.yaml` (`gunicorn config.wsgi:application`).
- **Frontend (Vercel):** Set `VITE_API_BASE_URL` to your deployed backend URL and deploy `frontend/` (includes `vercel.json` SPA rewrite).
