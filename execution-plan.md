# **Weather-Aware Truck Routing — Assignment Breakdown & Execution Plan**

I've gone through both pages of your Spotter Full Stack Developer assignment.

First, this is not just a CRUD application or a simple weather dashboard. It's a **route intelligence system** that helps truck drivers decide which route is safest based on:

1. Weather conditions along the route.
2. Truck load weight.
3. Estimated arrival time at different locations.
4. Total travel time.
5. Weather severity and safety rules.

The interesting engineering challenge is that weather must be evaluated based on **when the truck reaches a particular location**, not just the weather at that location right now.

I'll break this into understandable pieces, then give you a practical implementation roadmap.

## **1. What exactly are you building?**

Imagine a truck driver needs to travel from New York to Boston.

They enter:

- Origin: New York
- Destination: Boston
- Departure: December 20, 2026, 8:00 AM
- Load weight: 35,000 lb

Your application should:

1. Find three possible routes between these locations.
2. Divide each route into weather checkpoints.
3. Calculate when the truck will reach each checkpoint.
4. Fetch the weather forecast for that location and arrival time.
5. Calculate weather risk using the assignment's rules.
6. Compare all three routes.
7. Recommend the safest route, considering travel time.
8. Display everything on an interactive map.

[Red Cargo Truck Driving on Snowy Highway Through Winter Forest](https://images.openai.com/static-rsc-4/xbF70qfSEyUCYmMiK3Yn5dSW1F5mQRGxzbhl42D-4QvspNfUS9uSUAsQ-HNk-bk1I0eaijB-4bko84GcN3UvKQgqwXObw68VjHDVsiiyu1naNZLq1LMqQR8ZK3isfLH8bRO6I636SSvou6Ip5t4pAFxjI-VWutF9Qz2aRgPu-DwuX8z9Q_n4Bbi7XGZ3UXZL?purpose=inline)

[Weather Data for App & Widget | Baron Weather](https://images.openai.com/static-rsc-4/64MqVcK3Q4cpCfWIClBlBUC1OpJXOsCAY8202fqC1JK7CYryLCANEMklAsWAnV_5CeR2LCgzTizDqQ2qk-uTuuvOCfGr-NRdhwf7-lvrlKymBViht5PCWVGD0jxRmmlIY2YgGr6WKJ_M2M5l5PCEP3as-LwSlAuWc3qPc-ihafg?purpose=inline)

[Garmin Dezl LGV820 Truck Europa + Südafrika | Coolblue | Autonavigation](https://images.openai.com/static-rsc-4/oi57Lh2AcXU_JeLOOq_-RIM6UC86rakif3frEkW4ELmWORO0QMy_pFxm4i6UIm9YYOLOo2xSXTVXBvEQ_QM6RNx2K8Ww39DT20eqKjSHKJeFST66KCegIqImCiuftM-Mzft23g0P5Us-T7-eNqVozxgzcUYuDyIWZOE0xQol3dM?purpose=inline)

10

**The core concept:** You're building something similar to Google Maps, but with weather intelligence and truck-specific safety calculations.

## **2. Understanding each requirement**

### **A. User input**

You need a form with four inputs:

| Input               | Purpose                      |
| ------------------- | ---------------------------- |
| Origin              | Starting location            |
| Destination         | Ending location              |
| Departure date/time | When the truck starts        |
| Load weight         | Truck cargo weight in pounds |

Origin and destination should support location autocomplete using a geocoding API.

### **B. Generate three route options**

You don't need to implement your own routing algorithm.

Use a third-party routing API to retrieve three alternative routes.

Each route should provide:

- Route geometry (coordinates).
- Total distance.
- Estimated travel duration.
- Route summary.

For example:

| Route   | Distance  | Duration |
| ------- | --------- | -------- |
| Route A | 215 miles | 4h 10m   |
| Route B | 230 miles | 4h 25m   |
| Route C | 245 miles | 4h 40m   |

These are illustrative values, not actual API results.

### **C. Generate weather checkpoints**

This is one of the most important requirements.

The assignment says weather must be sampled every **10, 25 or 50 miles**.

I recommend making this a user-selectable setting, defaulting to 25 miles.

For example, imagine Route A is 200 miles long.

Your checkpoints would be:

**Route A — 200 miles**

25-mile interval

Illustrative route

0

25

50

75

100

125

150

175

200

9 checkpoints

0–200 miles

At every checkpoint, you need:

- Latitude and longitude.
- Distance from origin.
- Estimated arrival time.
- Wind speed.
- Rain intensity.
- Snow intensity.
- Calculated risk level.

**Important:** Don't simply divide the total travel duration equally across checkpoints.

You should estimate arrival time using the distance traveled and the route's expected travel duration, ideally accounting for segment-level travel times if available.

### **D. Calculate weather risk**

This is the heart of the assignment.

The PDF provides the following exact thresholds on page 1.

\| Weather | Low | Moderate | High | Severe | No Travel |\
\|---|---|---|---|---|---|\
\| Wind (mph) | 1.00 |\
\| Snow (in/hr) | 3.0 |

You need to classify each weather measurement independently.

For example:

**Example checkpoint — Mile 75**

Wind

# **38**

High

Rain

# **0.15**

Moderate

Snow

# **0.2**

Low

**Overall checkpoint risk: High**

Illustrative example. The highest individual weather severity determines the checkpoint's overall severity, subject to load rules.

### **E. Apply truck load rules**

This is where your application becomes different from a regular weather application.

The assignment provides three additional rules on page 2:

| Condition      | Load weight | Result    |
| -------------- | ----------- | --------- |
| Wind ≥55 mph   | Any         | No Travel |
| Wind 45–54 mph | >30,000 lb  | No Travel |
| Wind 35–44 mph | >40,000 lb  | Severe    |

Example:

- Wind = 40 mph.
- Load = 45,000 lb.

Normal wind classification would be High.

But the load rule upgrades it to Severe.

Another example:

- Wind = 50 mph.
- Load = 35,000 lb.

Normal classification would be Severe.

But the load rule changes it to No Travel.

Your implementation must apply these rules correctly.

One important detail: the PDF doesn't define a complete numeric risk-scoring formula or explain how multiple weather conditions should be combined. I recommend explicitly defining and documenting your aggregation approach rather than pretending the assignment specifies one.

### **F. Recommend the safest route**

The assignment gives a strict priority order on page 2:

1. Fewest Severe miles.
2. Fewest High miles.
3. Lowest average risk.
4. Shortest travel time.

This is a **lexicographical comparison**, not a weighted average where a shorter route can compensate for significantly higher severe exposure.

For example:

| Metric       | Route A | Route B | Route C |
| ------------ | ------- | ------- | ------- |
| Severe miles | 20      | 0       | 0       |
| High miles   | 10      | 20      | 5       |
| Average risk | 2.1     | 1.8     | 1.5     |
| Duration     | 4h      | 5h      | 5.5h    |

Route C wins because it has zero severe miles and fewer high-risk miles than Route B.

The shortest route is not necessarily the recommended route.

## **3. Recommended technology architecture**

The assignment explicitly asks for React + Django, so I'd stick to that rather than introducing Node.js or another backend.

## **System architecture**

**React frontend**

Search form · Map · Route cards · Weather heatmap · Forecast slider

REST API

**Django + Django REST Framework**

Route orchestration · Checkpoint generation · Weather processing · Risk engine · Recommendation engine

External API requests

**Routing**

Mapbox Directions

**Weather**

Open-Meteo

**Geocoding**

Mapbox Geocoding

### **Technology choices**

| Layer      | Technology            | Why                               |
| ---------- | --------------------- | --------------------------------- |
| Frontend   | React + Vite          | Fast development                  |
| Language   | TypeScript            | Type safety                       |
| Styling    | Tailwind CSS          | Consistent UI                     |
| Map        | Mapbox GL JS          | Routes, markers, layers           |
| Charts     | Recharts              | Weather/risk visualizations       |
| Backend    | Django                | Required backend                  |
| API        | Django REST Framework | REST endpoints                    |
| HTTP       | Axios                 | API communication                 |
| Routing    | Mapbox Directions     | Alternative routes                |
| Weather    | Open-Meteo            | Weather forecasts                 |
| Geocoding  | Mapbox Geocoding      | Location autocomplete             |
| Database   | SQLite initially      | Simple development                |
| Deployment | Vercel + Render       | Separate frontend/backend hosting |

You can use PostgreSQL instead of SQLite if you want a more production-like setup, but a database isn't the main challenge in this assignment.

### **Why I recommend this architecture**

Keep the business logic in Django.

React should not independently calculate weather risk or decide the recommended route.

Instead:

- Django fetches routes.
- Django generates checkpoints.
- Django fetches weather.
- Django calculates risk.
- Django ranks routes.
- React displays the results.

This makes your risk engine testable and prevents business logic from being duplicated between frontend and backend.

## **4. Backend execution flow**

This is the most important part to understand before writing code.

Here's the complete sequence:

1. **Receive user request**

   Origin, destination, departure time and load weight.
2. **Geocode locations**

   Convert origin and destination into latitude/longitude.
3. **Get three alternative routes**

   Call routing API and retrieve route geometry, distance and duration.
4. **Generate checkpoints**

   Divide each route into 10, 25 or 50-mile intervals.
5. **Calculate checkpoint ETAs**

   Estimate when the truck reaches each checkpoint.
6. **Fetch weather forecasts**

   Query the weather API using checkpoint coordinates and estimated arrival times.
7. **Calculate weather severity**

   Apply wind, rain and snow thresholds.
8. **Apply load rules**

   Adjust wind severity according to the cargo weight.
9. **Calculate route statistics**

   Calculate severe miles, high miles, average risk and travel time.
10. **Rank routes**

    Apply the assignment's priority order and select the recommended route.
11. **Return structured results**

    Send routes, checkpoints, risk levels, ETAs and heatmap data to React.

### **A particularly important detail: ETA calculation**

Suppose:

- Route distance = 200 miles.
- Estimated travel time = 4 hours.
- Departure = 8:00 AM.
- Checkpoint = 100 miles.

A basic estimate is:

\\[ ETA = Departure + Duration \times \frac{Distance}{TotalDistance} \\]

Therefore:

\\[ ETA = 8:00 + 4 \times \frac{100}{200} \\]

The truck is expected to reach that checkpoint at 10:00 AM.

For a more accurate implementation, use route segment durations from the routing API rather than assuming constant speed across the entire journey.

This matters because a truck might travel slower through certain sections.

### **How to generate checkpoints correctly**

Don't simply select random coordinates from the route geometry.

The routing API returns a polyline containing coordinates, but those coordinates aren't necessarily equally spaced.

Your algorithm should:

1. Decode the route polyline.
2. Calculate the distance between consecutive coordinates using the Haversine formula.
3. Maintain cumulative distance.
4. Interpolate a coordinate whenever cumulative distance reaches the next checkpoint interval.
5. Attach the checkpoint's distance from the origin.

Pseudocode:

```
function generateCheckpoints(routeCoordinates, intervalMiles) {
  // Calculate cumulative distance along the polyline.
  // Interpolate a point at every intervalMiles.
  // Include the destination as the final checkpoint.
  // Return distance, latitude and longitude.
}
```

I'd implement this in Django using Python rather than JavaScript.

### **Weather API considerations**

For Open-Meteo, investigate these hourly forecast variables:

- `wind_speed_10m`
- `precipitation`
- `rain`
- `snowfall`

You'll need to convert the returned units into the assignment's units:

- Wind: mph.
- Rain: inches/hour.
- Snow: inches/hour.

Be careful: hourly precipitation accumulation is not necessarily the same as an instantaneous precipitation rate. Define and document how you interpret the hourly data.

Also, the assignment requires a 0–48-hour forecast slider. Make sure your chosen weather API can provide the required forecast horizon and that you handle unavailable forecast times gracefully.

## **5. Project structure**

I'd use a clean separation between the Django business logic and React presentation.

### **Backend structure**

```
backend/
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── routing/
│   ├── views.py
│   ├── urls.py
│   ├── services.py
│   └── serializers.py
│
├── weather/
│   ├── services.py
│   ├── checkpoints.py
│   └── conversions.py
│
├── risk_engine/
│   ├── classifier.py
│   ├── load_rules.py
│   └── calculator.py
│
├── recommendations/
│   └── ranking.py
│
├── tests/
│
├── manage.py
└── requirements.txt
```

Responsibilities:

| Module                     | Responsibility             |
| -------------------------- | -------------------------- |
| routing/services.py        | Routing API integration    |
| weather/services.py        | Weather API integration    |
| weather/checkpoints.py     | Checkpoint generation      |
| weather/conversions.py     | Weather unit conversion    |
| risk_engine/classifier.py  | Classify weather severity  |
| risk_engine/load_rules.py  | Apply truck load rules     |
| risk_engine/calculator.py  | Aggregate risk and mileage |
| recommendations/ranking.py | Rank three routes          |

### **Frontend structure**

```
frontend/
│
├── src/
│   ├── components/
│   │   ├── SearchForm/
│   │   ├── RouteCard/
│   │   ├── RouteMap/
│   │   ├── WeatherLegend/
│   │   ├── ForecastSlider/
│   │   └── CheckpointDetails/
│   │
│   ├── pages/
│   │   └── Dashboard.tsx
│   │
│   ├── services/
│   │   └── api.ts
│   │
│   ├── hooks/
│   │
│   ├── types/
│   │
│   └── utils/
│
└── package.json
```

## **6. What should the actual application look like?**

I'd build a single-page dashboard.

[Core Operations Forged | Dashboards, Automations, Web & Apps](https://images.openai.com/static-rsc-4/YCt58Q5XDzSJjQJuh2uKUc3bts3DVKlIER4yP1WJ0lLqct2uHxp-gSiBeW6CfhnSo8B7jb-vxhyjymVGUWugi5RsNB6N88hH49NqfwCNTWn8rxehrNW05xvGHdA6EkkruUz4mXpmUBqbhSBfpeUlnwz711Y67Tnprwjmsai5rBE?purpose=inline)

[MyRadar Weather Radar Pro - Real-Time Alerts | Free Download](https://images.openai.com/static-rsc-4/PraxF7IXdVnUX-xmhHzzat_fbCLu6rED8iXtbFRzvVp6yxNonVSZSK30-aKNYZMlw-nl5BeNS7yaXYMhI-1eNLfH_aSyn0aS45f1uBB62RrBL-R7qbq2EKBd2_ATd3Ald5rNpzmxhvvOcUur3CzLuVWsPFcFh74u8zucRAIsL5U?purpose=inline)

[PTV Logistics releases the “Next Generation” of truck route planning software | PTV Logistics](https://images.openai.com/static-rsc-4/peFyS-MYVYtIlhXadxb5SV9OyNdYy9b59fRCb89H4YDTxX6z2zOyZdz85GAVduo7r0dCANLuIc3azhkrdidGbHX8yJrtLKBO88OVlRLFmo0NQRwzjWeMGWe1knhju7NN5OIdwOTjFS5Ez1x72pyFiGEN-s8_M85gyuprGZKdfL0?purpose=inline)

13

### **Suggested dashboard layout**

## **Spotter**

Route Planner

Weather-aware truck routing

**Plan your journey**

ORIGIN

**New York, NY**

DESTINATION

**Boston, MA**

Departure

**Dec 20 · 8:00 AM**

Load weight

**35,000 lb**

**Analyze Routes**

**Route comparison**

**Route A**

Recommended

4h 25m · 230 miles

Low risk

**Route B**

High risk

4h 10m · 215 miles

**Route C**

Severe risk

4h 40m · 245 miles

**Weather forecast**

0 hours

24 hours

48 hours

Move the slider to inspect weather at different forecast times.

**Interactive route map**

[MyRadar Weather Radar Pro - Real-Time Alerts | Free Download](https://images.openai.com/static-rsc-4/PraxF7IXdVnUX-xmhHzzat_fbCLu6rED8iXtbFRzvVp6yxNonVSZSK30-aKNYZMlw-nl5BeNS7yaXYMhI-1eNLfH_aSyn0aS45f1uBB62RrBL-R7qbq2EKBd2_ATd3Ald5rNpzmxhvvOcUur3CzLuVWsPFcFh74u8zucRAIsL5U?purpose=inline)

[app.fanli.com](https://app.fanli.com/app/myradar-weather-radar-pro?utm_source=chatgpt.com)

Conceptual preview — actual map should be interactive.

This is the layout direction I'd follow:

**Top:** Search and journey configuration.

**Left panel:** Three route comparison cards, recommendation and route statistics.

**Main area:** Large interactive map showing all routes and weather checkpoints.

**Bottom or overlay:** Weather forecast timeline slider and legend.

### **Map requirements**

Your map should display:

- Three differently colored route polylines.
- Checkpoint markers.
- Risk-colored checkpoint indicators.
- Origin and destination markers.
- Clickable checkpoint information.
- Selected route highlighting.
- Weather heatmap overlay.

The checkpoint marker popup should show:

| Field    | Example    |
| -------- | ---------- |
| Distance | 75 miles   |
| ETA      | 9:30 AM    |
| Wind     | 38 mph     |
| Rain     | 0.15 in/hr |
| Snow     | 0.2 in/hr  |
| Risk     | High       |

The heatmap should be a separate visualization from the checkpoint markers. For the heatmap, interpolate or render forecast intensity over a corridor/grid around the routes, using weather data for the selected forecast time. Avoid implying that a smooth heatmap represents measurements at every pixel.

## **7. Step-by-step execution plan**

Now let's get into the actual development strategy.

My recommendation is to build this in **8 phases**, completing and testing one phase before moving to the next.

Don't start with the map UI. The risk calculation and checkpoint logic are the foundation. If those are wrong, a beautiful dashboard won't save the assignment.

## **Development roadmap**

Estimated development time

# **5–7 days**

Assuming focused full-time development and no major API integration blockers.

1. **Phase 1 — Project setup**

   0.5 day
   - Create GitHub repository.
   - Initialize React + TypeScript + Vite.
   - Initialize Django + Django REST Framework.
   - Configure CORS and environment variables.
   - Create basic dashboard layout.
   - Verify React can communicate with Django.

   **Deliverable:** Working frontend and backend.
2. **Phase 2 — Routing integration**

   0.5–1 day
   - Create Mapbox account.
   - Configure geocoding.
   - Implement origin/destination autocomplete.
   - Integrate Directions API.
   - Retrieve three alternative routes.
   - Extract route geometry, distance and duration.
   - Display routes on the map.

   **Deliverable:** Three real routes displayed on an interactive map.
3. **Phase 3 — Checkpoint generation**

   0.5–1 day
   - Decode route geometry.
   - Implement Haversine distance calculation.
   - Generate checkpoints at 10, 25 and 50-mile intervals.
   - Interpolate coordinates.
   - Calculate estimated arrival times.
   - Test checkpoint generation against different route lengths.

   **Deliverable:** Accurate checkpoint coordinates and ETAs.
4. **Phase 4 — Weather integration**

   0.5–1 day
   - Integrate Open-Meteo.
   - Fetch forecasts for checkpoint coordinates.
   - Retrieve weather corresponding to checkpoint arrival times.
   - Convert weather units.
   - Handle missing forecasts and API failures.
   - Store weather results against checkpoints.

   **Deliverable:** Every checkpoint has weather data.
5. **Phase 5 — Risk engine**

   0.5–1 day
   - Implement wind classification.
   - Implement rain classification.
   - Implement snow classification.
   - Implement load-based wind rules.
   - Determine overall checkpoint severity.
   - Calculate severe miles and high miles.
   - Calculate average risk.
   - Write unit tests for boundary values.

   **Deliverable:** Fully functional and tested risk engine.
6. **Phase 6 — Recommendation engine**

   0.5 day
   - Calculate route-level statistics.
   - Implement lexicographical ranking.
   - Handle routes with No Travel conditions.
   - Select the recommended route.
   - Return route comparisons to React.

   **Deliverable:** Correctly ranked routes.
7. **Phase 7 — Dashboard and heatmap**

   1–1.5 days
   - Build search form.
   - Build route comparison cards.
   - Add risk-colored checkpoint markers.
   - Implement checkpoint detail popups.
   - Implement weather heatmap.
   - Add 0–48-hour forecast slider.
   - Add loading, empty and error states.
   - Optimize map rendering.

   **Deliverable:** Complete application experience.
8. **Phase 8 — Testing and deployment**

   0.5–1 day
   - Test complete user journeys.
   - Test weather and load rule edge cases.
   - Test multiple route alternatives.
   - Test forecast slider.
   - Deploy backend.
   - Deploy frontend.
   - Configure production environment variables.
   - Write README.
   - Record 5–10-minute Loom walkthrough.

   **Deliverable:** Hosted application and GitHub repository.

## **8. Important algorithms you should implement**

Before development, I want you to understand four algorithms particularly well.

### **Algorithm 1: Weather classification**

Use a common severity scale:

| Risk      | Score |
| --------- | ----- |
| Low       | 0     |
| Moderate  | 1     |
| High      | 2     |
| Severe    | 3     |
| No Travel | 4     |

Example Python implementation:

```
def classify_wind(speed):
    if speed >= 55:
        return "NO_TRAVEL"

    if speed >= 45:
        return "SEVERE"

    if speed >= 35:
        return "HIGH"

    if speed >= 25:
        return "MODERATE"

    return "LOW"


def classify_rain(rate):
    if rate > 1.0:
        return "NO_TRAVEL"

    if rate >= 0.50:
        return "SEVERE"

    if rate >= 0.25:
        return "HIGH"

    if rate >= 0.10:
        return "MODERATE"

    return "LOW"


def classify_snow(rate):
    if rate > 3.0:
        return "NO_TRAVEL"

    if rate >= 2.0:
        return "SEVERE"

    if rate >= 1.0:
        return "HIGH"

    if rate >= 0.5:
        return "MODERATE"

    return "LOW"
```

Notice that the comparison operators matter.

For example, rain at exactly 1.00 inches/hour is Severe, not No Travel.

### **Algorithm 2: Load adjustment**

```
def apply_load_rules(wind_speed, load_weight, wind_risk):

    if wind_speed >= 55:
        return "NO_TRAVEL"

    if 45 <= wind_speed < 55 and load_weight > 30000:
        return "NO_TRAVEL"

    if 35 <= wind_speed < 45 and load_weight > 40000:
        return "SEVERE"

    return wind_risk
```

### **Algorithm 3: Overall checkpoint risk**

My suggested approach:

```
RISK_SCORES = {
    "LOW": 0,
    "MODERATE": 1,
    "HIGH": 2,
    "SEVERE": 3,
    "NO_TRAVEL": 4,
}

def calculate_checkpoint_risk(
    wind_risk,
    rain_risk,
    snow_risk
):
    risks = [
        wind_risk,
        rain_risk,
        snow_risk
    ]

    return max(
        risks,
        key=lambda risk: RISK_SCORES[risk]
    )
```

This uses the highest individual weather severity as the overall checkpoint severity.

This is an implementation decision because the assignment doesn't explicitly prescribe an aggregation formula.

### **Algorithm 4: Route recommendation**

This is where you need to be especially careful.

```
def route_sort_key(route):
    return (
        route["severe_miles"],
        route["high_miles"],
        route["average_risk"],
        route["duration_seconds"]
    )


def recommend_route(routes):

    # No Travel is a hard safety constraint.
    safe_routes = [
        route for route in routes
        if route["no_travel_miles"] == 0
    ]

    if not safe_routes:
        return None

    return min(safe_routes, key=route_sort_key)
```

If all three routes contain No Travel conditions, return no safe recommendation and clearly communicate that to the driver.

Keep No Travel miles as a separate statistic. This is a safety-oriented extension to the assignment's ranking criteria, which do not explicitly specify how No Travel should affect ranking.

For average risk, use distance-weighted ordinal scores, rather than giving every checkpoint equal weight:

\\[ AverageRisk = \frac{\sum (RiskScore_i \times Miles_i)} {\sum Miles_i} \\]

That way, a dangerous 25-mile section has more influence than a dangerous 2-mile section.

## **9. API response structure**

Plan your backend response before building the frontend.

This will make frontend/backend integration much easier.

A suggested response:

```
{
  "recommended_route_id": "route_2",
  "routes": [
    {
      "id": "route_1",
      "distance_miles": 215,
      "duration_seconds": 15000,
      "severe_miles": 20,
      "high_miles": 10,
      "no_travel_miles": 0,
      "average_risk": 2.1,
      "is_recommended": false,
      "checkpoints": [
        {
          "distance_miles": 25,
          "latitude": 42.1,
          "longitude": -71.2,
          "eta": "2026-12-20T09:00:00Z",
          "weather": {
            "wind_mph": 38,
            "rain_in_hr": 0.15,
            "snow_in_hr": 0.2
          },
          "risk": "HIGH"
        }
      ]
    }
  ]
}
```

This is a proposed contract, not actual API data.

I'd also expose two backend endpoints:

| Endpoint                    | Purpose                                                      |
| --------------------------- | ------------------------------------------------------------ |
| `POST /api/routes/analyze/` | Generate routes, fetch weather and calculate recommendations |
| `GET /api/health/`          | Health check                                                 |

The first endpoint should accept all user inputs, including checkpoint interval.

For the forecast slider, you can initially return the forecast data needed for the 48-hour window and let React update the visualization locally. Don't refetch all routes every time someone moves the slider.

## **10. Testing strategy — don't skip this!**

This assignment gives 40% to routes, weather, risk and recommendation logic. That's where I'd spend the most testing effort.

Here are the test cases I'd prioritize.

### **Risk engine tests**

| Test input  | Expected result |
| ----------- | --------------- |
| Wind 24 mph | Low             |
| Wind 25 mph | Moderate        |
| Wind 35 mph | High            |
| Wind 45 mph | Severe          |
| Wind 55 mph | No Travel       |
| Rain 0.10   | Moderate        |
| Rain 1.00   | Severe          |
| Rain 1.01   | No Travel       |
| Snow 0.50   | Moderate        |
| Snow 3.01   | No Travel       |

### **Load rule tests**

| Wind   | Load      | Expected result |
| ------ | --------- | --------------- |
| 40 mph | 30,000 lb | High            |
| 40 mph | 40,000 lb | High            |
| 40 mph | 40,001 lb | Severe          |
| 50 mph | 30,000 lb | Severe          |
| 50 mph | 30,001 lb | No Travel       |
| 55 mph | Any load  | No Travel       |

### **Route recommendation tests**

Test these scenarios:

- Route A has fewer severe miles than B and C.
- Route A has fewer high miles but more severe miles than B.
- Two routes have equal severe and high miles.
- Two routes have equal average risk.
- One route is shorter but has more severe miles.
- All routes have No Travel conditions.
- All routes have identical risk statistics.

The expected winner should follow the assignment's priority order exactly.

## **11. How to maximize your evaluation score**

The evaluation section on page 2 is particularly important.

## **Evaluation breakdown**

**Routes, weather, risk & recommendation**

# **40%**

Accurate checkpoints, ETAs, weather, load rules and ranking.

**UI, map & heatmap**

# **40%**

Smooth map, readable route comparisons, responsive heatmap and slider.

**Code quality**

# **15%**

Modular architecture, reusable components, error handling and tests.

**Documentation & walkthrough**

# **5%**

Clear README, setup instructions and Loom demonstration.

My recommended allocation of your development effort:

- 40% — Backend logic, routing, weather and testing.
- 35% — Map, dashboard and heatmap.
- 15% — Code quality and architecture.
- 10% — Documentation, deployment and walkthrough.

This is a suggested effort allocation, not the official evaluation weighting.

**One thing I'd avoid:** Don't waste time building authentication, user profiles, admin dashboards, payment systems or database-heavy features. They're not required.

## **12. Your actual development checklist**

Here's the order I'd follow. You can use this as your project tracker.

**Project progress**

# **0%**

0 of 44 tasks completed

**Phase 1 — Setup**

0/5

Create GitHub repository

Initialize React + Vite + TypeScript

Initialize Django + DRF

Configure environment variables and CORS

Verify frontend-backend connection

**Phase 2 — Routing**

0/5

Configure Mapbox API

Implement geocoding

Implement alternative routes API

Render three routes on map

Display distance and duration

**Phase 3 — Checkpoints**

0/5

Implement Haversine calculation

Implement polyline interpolation

Generate 10/25/50-mile checkpoints

Calculate checkpoint ETAs

Write checkpoint tests

**Phase 4 — Weather**

0/5

Configure Open-Meteo API

Fetch checkpoint weather

Implement unit conversions

Match weather to checkpoint ETAs

Handle missing forecast data

**Phase 5 — Risk engine**

0/7

Implement wind thresholds

Implement rain thresholds

Implement snow thresholds

Implement load adjustment rules

Calculate checkpoint risk

Calculate route-level risk metrics

Write boundary and regression tests

**Phase 6 — Recommendation**

0/4

Implement lexicographical ranking

Handle No Travel routes

Select recommended route

Return comparison response

**Phase 7 — Frontend**

0/7

Build search form

Build route comparison cards

Build checkpoint markers and popups

Build weather heatmap

Build 0–48-hour slider

Add loading and error states

Optimize map performance

**Phase 8 — Delivery**

0/6

Test full application

Deploy Django backend

Deploy React frontend

Write README

Record Loom walkthrough

Verify GitHub repository and hosted application

Reset checklist

## **13. Final recommendations before you start**

There are five things I particularly want you to get right:

1. **Checkpoint interpolation:** Route geometry coordinates aren't equally spaced. Implement distance-based interpolation properly.
2. **ETA accuracy:** Weather must be queried for the estimated arrival time, not departure time.
3. **Risk boundaries:** Follow the exact thresholds, especially inclusive versus exclusive comparisons.
4. **Recommendation ranking:** Never let travel time override the first three safety priorities.
5. **Heatmap performance:** Don't make hundreds of independent API requests every time the forecast slider changes. Batch requests, cache weather responses and update the map layers efficiently.

Also, account for API limitations: alternative route availability, forecast coverage, request limits and missing hourly forecast values. Build clear fallback/error states rather than silently displaying misleading data.

## **14. What I'd do first**

My suggested starting sequence is:

**Day 1:** Project setup + routing API + three routes on a map.

**Day 2:** Checkpoint generation + ETA calculations.

**Day 3:** Weather integration + unit conversion.

**Day 4:** Risk engine + load rules + automated tests.

**Day 5:** Recommendation engine + route comparison UI.

**Day 6:** Heatmap + forecast slider + polish.

**Day 7:** Deployment + documentation + Loom.

The most important milestone is getting this working:

> Enter origin and destination → generate three routes → generate checkpoints → fetch weather → calculate risk → recommend the safest route.

Once this works end-to-end, you're already through the hardest part.

**My suggestion:** Let's build this assignment incrementally, starting with the architecture and repository setup, then implementing and testing the backend before moving to the React dashboard. That will give you a much stronger submission than rushing straight into UI development.