# Will It Rain?

[![Tests](https://github.com/EduardoCassanha/Will-It-Rain-/actions/workflows/tests.yml/badge.svg)](https://github.com/EduardoCassanha/Will-It-Rain-/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![Leaflet](https://img.shields.io/badge/Leaflet-199900?style=flat&logo=leaflet&logoColor=white)

> **Don't just check the weather at your destination. Check it along the way.**

**Live:** [will-it-rain.cassanha.com](https://will-it-rain.cassanha.com)

![Curitiba to Florianópolis: the route on a dark map, coloured by chance of rain, with the verdict, trip facts, a drier departure suggestion and the trip bar](assets/screenshot-desktop.png)

Most weather apps answer one question: will it rain *here*, *now*? On a drive, that is the wrong question. Rain at your destination in an hour says nothing about the mountain road you cross in twenty minutes. **Will It Rain?** treats the trip as a timeline: it works out where you will be and when, checks the forecast for that place at that hour, and shows the result stretch by stretch.

---

## What it does

- **Rain along the route, not at a point.** Every stretch of the drive is coloured by the chance of rain at the time you pass it, on the map and on a bar summarising the whole trip. Hover or tap a stretch to see its time, kilometres, chance and millimetres.
- **A plain verdict.** "Yes. Take an umbrella." or "No. You're good to go.", with the peak chance and when it happens.
- **The driest time to leave.** If leaving a few hours earlier or later is clearly drier, it says so ("Leave at 6:00 AM and the chance drops to 45%"), and one tap checks that departure.
- **No silent wrong guesses.** Place autocomplete, weak geocoding matches rejected instead of used, and the resolved places shown with distance and duration.
- **Quick departures.** Now, +1 h, +3 h, tomorrow 8 AM, or any date and time within the 16-day forecast.
- English and Brazilian Portuguese, keyboard and screen-reader friendly, works on phones.

---

## How it works

```mermaid
flowchart TD
    A[Origin, destination, departure] --> B[Geocoding · LocationIQ]
    B --> C[Driving route · OpenRouteService]
    C --> D[Sample points along the route<br/>1 per 20 km, 5 to 25, each with its ETA]
    C --> G[Simplified route shape<br/>at most 500 vertices]
    D --> E[Hourly forecast for every point<br/>Open-Meteo, one request]
    E --> F[Match each point to the hour<br/>the driver passes it]
    F --> V[Verdict and stretches]
    E --> H[Score nearby departures<br/>against the same forecast]
    H --> V
    G --> M[Map and trip bar]
    V --> M
```

---

## Technical decisions

These are the choices that shaped the project, and why.

**Each point is forecast for the moment you reach it.** The route is sampled every ~20 km and each sample gets an ETA from its share of the road distance. The forecast hour matched to it is the one closest to that ETA, not to the departure. That is the whole point of the app, so it is tested directly (`tests/test_weather.py`).

**One forecast request does all the work.** Open-Meteo accepts many coordinates at once, so every point's hourly forecast comes back in a single call. The best departure reuses that response: it re-scores the same points for whole-hour departures from 3 h before to 7 h after, so the suggestion costs no extra request. It is only offered when the trip reaches 30% and the alternative is at least 20 points lower. Small differences are noise in a probability forecast.

**The route shape is simplified before it is sent.** OpenRouteService returns thousands of vertices for a long drive. The API first thins them by distance (at most 4,000), then ranks every vertex by how far it sits from the line between its neighbours (Douglas-Peucker as a single importance pass) and keeps the 500 that matter most. The shape stays faithful and the payload stays small. An earlier version searched for a tolerance with repeated passes and took a minute on a dense route; the single pass takes milliseconds.

**Map and bar show the same stretches.** Each forecast point owns the part of the road closer to it than to its neighbours. The shape is cut at those midpoints, with interpolated cut points, so a stretch highlighted on the bar is exactly the stretch drawn on the map.

**Rate limits are queued, not turned into errors.** LocationIQ's free plan allows 2 requests per second. Autocomplete and two parallel searches used to exceed that, and the user saw "Origin not found". Calls now take turns through an async throttle: a search waits up to 5 s and retries once after a 429, and autocomplete gives up after 0.8 s because suggestions are optional. If the service is still busy, the API answers 503 "busy" rather than a misleading 404.

**No blind geocoding.** An approximate match is only used if enough of the query's meaningful words appear in it (fuzzy, accent-insensitive). Picking an autocomplete suggestion sends its coordinates, so the exact place is used and the text is not geocoded again.

**A frontend with no build step.** Vanilla JavaScript and Leaflet (vendored, checked against its published SRI hashes). Asset links carry a content hash, and a test fails if a link is stale, so deploys reach browsers that cached the old files. Map tiles are OpenStreetMap's standard tiles darkened with a CSS filter.

### Limitations

- ETAs come from the route's total duration spread over its distance. There is no live traffic.
- Forecasts are hourly and probabilistic: "70%" is a chance, not a promise.
- Everything runs on free API tiers, so very heavy use would hit their quotas (the API rate-limits each IP to protect them).

---

## Stack

| Layer | Tools |
|---|---|
| API | Python 3.13, FastAPI, httpx (async), pydantic, slowapi |
| Frontend | HTML, CSS, vanilla JavaScript, Leaflet |
| Data | [LocationIQ](https://locationiq.com/) (geocoding, autocomplete), [openrouteservice](https://openrouteservice.org/) (routing), [Open-Meteo](https://open-meteo.com/) (forecast), [OpenStreetMap](https://www.openstreetmap.org/copyright) (map tiles) |
| Quality | pytest with mocked external APIs, GitHub Actions |
| Hosting | Render, behind Cloudflare |

---

## Project structure

```
Will_It_Rain/
├── backend/
│   ├── main.py          # FastAPI app: validation, orchestration, CORS, rate limits
│   ├── geocoding.py     # LocationIQ search and autocomplete, match scoring, throttle
│   ├── route.py         # openrouteservice route, point sampling, shape simplification
│   ├── weather.py       # Open-Meteo forecast, per-point matching, best departure
│   └── http_client.py   # Shared async HTTP client
├── frontend/
│   ├── index.html
│   ├── style.css
│   ├── script.js        # Form, autocomplete, result panel, i18n
│   ├── route-view.js    # Map: stretches, highlighting, route drawing
│   └── vendor/          # Leaflet 1.9.4
├── scripts/
│   └── bump_asset_versions.py   # Content-hash the asset links in index.html
├── tests/               # pytest suite, external APIs mocked
└── .github/workflows/   # CI: run the tests on every push and pull request
```

---

## Running locally

**Prerequisites:**
- Python 3.13+
- Free API key from [LocationIQ](https://locationiq.com/)
- Free API key from [OpenRouteService](https://openrouteservice.org/)

**Install:**
```bash
git clone https://github.com/EduardoCassanha/Will-It-Rain-.git
cd Will-It-Rain-
pip install -r requirements.txt
```

**Configure:**
```bash
cp .env.example .env
# Add your API keys to .env
```

**.env:**
```env
LOCATIONIQ_TOKEN=your_locationiq_token
ORS_API_KEY=your_ors_api_key
ALLOWED_ORIGINS=http://localhost:5500
ALLOWED_HOSTS=localhost,127.0.0.1
# Optional: country listed first in autocomplete (default br, empty to disable)
AUTOCOMPLETE_PREFERRED_COUNTRY=br
# Optional: LocationIQ plan rate limit, used to space requests (default 2)
LOCATIONIQ_REQUESTS_PER_SECOND=2
# Optional: CIDRs allowed to set cf-connecting-ip (default: Cloudflare's published ranges)
# TRUSTED_PROXY_CIDRS=
```

**Run the API:**
```bash
python -m uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000/docs` to explore and test the API via Swagger UI.

**Run the frontend:**
```bash
cd frontend
python -m http.server 5500
```

Open `http://localhost:5500` in your browser.

After editing `style.css`, `script.js` or `route-view.js`, run `python scripts/bump_asset_versions.py` so `index.html` links the new content hash (browsers cache assets for hours; a test fails if a link is stale).

**Run tests:**
```bash
pip install pytest
python -m pytest
```

The same suite runs on GitHub Actions for every push and pull request. External APIs are mocked, so no keys are needed.

**Deploying (Render behind Cloudflare):**
```bash
uvicorn backend.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips "127.0.0.1,10.0.0.0/8"
```

Rate limits are per client IP, so the API must see the real one. A request reaches the app through Cloudflare, then Render's load balancer (`10.x`), then a local proxy (`127.0.0.1`). Trusting exactly those two internal hops makes `client.host` the Cloudflare edge, and the API then reads `cf-connecting-ip`, which it honours only from Cloudflare addresses. Never use `--forwarded-allow-ips "*"`: clients could then pick their own IP and skip the limit. With either internal hop missing from the list, every user would share one limit.

---

## API

**`POST /check-rain`**
```json
{
  "origin": "Barueri, São Paulo",
  "destination": "Guarulhos, São Paulo",
  "departure_time": "2026-03-04T08:00"
}
```

`departure_time` is optional — if omitted, the current time is used. `origin_coords` / `destination_coords` (`{"lat": ..., "lon": ...}`) are optional too: the frontend sends them when the user picks an autocomplete suggestion, so that exact place is used instead of geocoding the text again.

**Response:**
```json
{
  "origin": "Barueri, São Paulo",
  "destination": "Guarulhos, São Paulo",
  "departure_time": "2026-03-04T08:00",
  "route": {
    "origin": {"label": "Barueri, São Paulo", "lat": -23.51, "lon": -46.87},
    "destination": {"label": "Guarulhos, São Paulo", "lat": -23.46, "lon": -46.53},
    "distance_km": 43.2,
    "duration_minutes": 35,
    "geometry": [[-23.51, -46.87, 0.0], [-23.49, -46.80, 8.4], "..."]
  },
  "will_rain": false,
  "max_precipitation_probability": 12,
  "recommendation": "You're good to go!",
  "route_weather": [
    {"lat": -23.5, "lon": -46.7, "distance_km": 21.6, "arrival": "2026-03-04T11:18Z",
     "time": "2026-03-04T11:00", "precipitation_probability": 12, "precipitation_mm": 0.0}
  ],
  "best_departure": null
}
```

`route.geometry` is the simplified route shape (at most 500 `[lat, lon, km]` vertices, km = road distance from the origin) for drawing a map. Each `route_weather` point has its road distance, estimated pass time (`arrival`, UTC) and the matched forecast hour (`time`, UTC).

`best_departure` suggests a nearby departure when it is clearly drier: whole hours from 3 h before to 7 h after the requested one (at least 5 minutes from now) are checked against the same forecast, and the one with the lowest worst-case chance along the route wins if it is at least 20 points lower and the trip reaches 30% or more. Otherwise it is `null`. Example: `{"departure_time": "2026-03-04T13:00Z", "max_precipitation_probability": 10, "offset_minutes": 180}`.

**`GET /autocomplete?q=Guarul&lat=-23.51&lon=-46.87&lang=pt`**

Returns up to 6 suggestions (`label`, `detail`, `lat`, `lon`). `q` needs at least 3 characters; `lat`/`lon` (optional) bias results toward that point; `lang` is `en` or `pt`. Rate limited to 60 requests per minute per IP and cached in memory for 24h.

---

## License

No license applied. All rights reserved.
