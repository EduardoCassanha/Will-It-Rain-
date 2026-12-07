const i18n = {
    en: {
        subtitle: "Check if you need an umbrella for your trip",
        originLabel: "Origin",
        destinationLabel: "Destination",
        departureLabel: "Departure time (optional)",
        originPlaceholder: "e.g. Campinas, São Paulo",
        destinationPlaceholder: "e.g. Guarulhos, São Paulo",
        btn: "Check",
        btnLoading: "Checking...",
        alertFields: "Please fill in origin and destination.",
        alertPast: "Departure time cannot be in the past.",
        noRecommendation: "No recommendation available.",
        umbrella: "Take an umbrella!",
        good: "You're good to go!",
        maxProb: (prob) => `Max precipitation probability: ${prob}%`,
        around: (time) => ` around ${time}`,
        credits: { forecast: "Forecast", routes: "Routes", search: "Search", mapData: "Map data" },
        locale: "en-US",
        routeAria: (from, to) => `Route from ${from} to ${to}`,
        mapAria: "Map of the route, coloured by chance of rain",
        barAria: "Your trip from start to finish, by chance of rain",
        tiers: { dry: "Dry", possible: "Rain possible", likely: "Rain likely", veryLikely: "Rain very likely" },
        barSummary: (pct) => pct === 0 ? "No rain expected along the way. Tap a stretch for details."
            : `Rain likely on ${pct}% of the way. Tap a stretch for details.`,
        stretchDetail: (s) => `${s.time} · km ${s.from}–${s.to} · ${s.tier} · ${s.prob}%${s.mm ? ` · ${s.mm} mm` : ''}`,
        stretchAria: (s) => `${s.time}, km ${s.from} to ${s.to}: ${s.tier}, ${s.prob}%`,
        errValidation: "Please check the origin and destination you entered.",
        errRateLimit: "Too many requests. Please wait a minute and try again.",
        errOriginNotFound: (place) => `Origin "${place}" not found.`,
        errDestinationNotFound: (place) => `Destination "${place}" not found.`,
        errNotFound: "Location not found. Try a more specific name.",
        errNoRoute: "No driving route found between these locations.",
        errWeatherUnavailable: "Weather data is unavailable right now. Please try again later.",
        errNetwork: "Could not reach the server. Check your connection and try again.",
        errGeneric: "Something went wrong. Please try again.",
        errTooFarAhead: "Forecasts only cover the next 16 days. Pick an earlier departure.",
        errBusy: "The location service is busy. Try again in a few seconds.",
    },
    pt: {
        subtitle: "Veja se você precisa de guarda-chuva na sua viagem",
        originLabel: "Origem",
        destinationLabel: "Destino",
        departureLabel: "Horário de saída (opcional)",
        originPlaceholder: "ex: Campinas, São Paulo",
        destinationPlaceholder: "ex: Guarulhos, São Paulo",
        btn: "Verificar",
        btnLoading: "Verificando...",
        alertFields: "Preencha origem e destino.",
        alertPast: "O horário de saída não pode estar no passado.",
        noRecommendation: "Nenhuma recomendação disponível.",
        umbrella: "Leve um guarda-chuva!",
        good: "Pode ir tranquilo!",
        maxProb: (prob) => `Probabilidade máxima de chuva: ${prob}%`,
        around: (time) => ` por volta das ${time}`,
        credits: { forecast: "Previsão", routes: "Rotas", search: "Busca", mapData: "Dados do mapa" },
        locale: "pt-BR",
        routeAria: (from, to) => `Rota de ${from} até ${to}`,
        mapAria: "Mapa da rota, colorido pela chance de chuva",
        barAria: "Sua viagem do início ao fim, pela chance de chuva",
        tiers: { dry: "Seco", possible: "Chuva possível", likely: "Chuva provável", veryLikely: "Chuva muito provável" },
        barSummary: (pct) => pct === 0 ? "Sem chuva prevista no caminho. Toque num trecho para ver detalhes."
            : `Chuva provável em ${pct}% do caminho. Toque num trecho para ver detalhes.`,
        stretchDetail: (s) => `${s.time} · km ${s.from}–${s.to} · ${s.tier} · ${s.prob}%${s.mm ? ` · ${s.mm} mm` : ''}`,
        stretchAria: (s) => `${s.time}, km ${s.from} a ${s.to}: ${s.tier}, ${s.prob}%`,
        errValidation: "Verifique a origem e o destino informados.",
        errRateLimit: "Muitas requisições. Aguarde um minuto e tente novamente.",
        errOriginNotFound: (place) => `Origem "${place}" não encontrada.`,
        errDestinationNotFound: (place) => `Destino "${place}" não encontrado.`,
        errNotFound: "Local não encontrado. Tente um nome mais específico.",
        errNoRoute: "Nenhuma rota de carro encontrada entre esses locais.",
        errWeatherUnavailable: "Dados do tempo indisponíveis no momento. Tente novamente mais tarde.",
        errNetwork: "Não foi possível conectar ao servidor. Verifique sua conexão e tente novamente.",
        errGeneric: "Algo deu errado. Tente novamente.",
        errTooFarAhead: "A previsão só cobre os próximos 16 dias. Escolha uma saída mais próxima.",
        errBusy: "O serviço de localização está ocupado. Tente de novo em alguns segundos.",
    }
}

let currentLang = localStorage.getItem('lang') || 'en';

let lastData = null;
let lastError = null;

function setLang(lang) {
  currentLang = lang;
  localStorage.setItem('lang', lang);

  const t = i18n[lang];

  document.querySelector('.subtitle').textContent = t.subtitle;
  document.querySelector('label[for="origin"]').textContent = t.originLabel;
  document.querySelector('label[for="destination"]').textContent = t.destinationLabel;
  document.querySelector('label[for="departure_time"]').textContent = t.departureLabel;
  document.getElementById('origin').placeholder = t.originPlaceholder;
  document.getElementById('destination').placeholder = t.destinationPlaceholder;
  document.getElementById('btn').textContent = t.btn;

  document.documentElement.lang = lang === 'pt' ? 'pt-BR' : 'en';
  for (const [key, label] of Object.entries(t.credits)) {
      document.getElementById(`credit-${key}`).textContent = label;
  }

  document.getElementById('lang-en').classList.toggle('active', lang === 'en');
  document.getElementById('lang-pt').classList.toggle('active', lang === 'pt');

  if (lastData) renderResult(lastData);
  if (lastError) renderError(lastError);
}

class ApiError extends Error {
    constructor(key, arg) {
        super(key);
        this.key = key;
        this.arg = arg;
    }
}

function renderError(err) {
    const msg = i18n[currentLang][err.key] ?? i18n[currentLang].errGeneric;
    document.getElementById('error').textContent = typeof msg === 'function' ? msg(err.arg) : msg;
}

function renderResult(data) {
    const t = i18n[currentLang];

    document.getElementById('verdict').textContent = data.will_rain ? '☂️' : '☀️';
    document.getElementById('recommendation').textContent = data.will_rain ? t.umbrella : t.good;

    const prob = data.max_precipitation_probability ?? 0;
    let detailText = t.maxProb(prob);

    if (data.route_weather && data.route_weather.length > 0) {
        const maxPoint = data.route_weather.reduce((prev, current) =>
            (prev.precipitation_probability > current.precipitation_probability) ? prev : current
        );

        if (maxPoint.precipitation_probability > 0) {
            detailText += t.around(formatTime(maxPoint.arrival ?? maxPoint.time));
        }
    }

    document.getElementById('probability').textContent = detailText;
    renderRouteSummary(data.route);
    const stretches = renderRouteMap(data.route, data.route_weather || []);
    renderRouteBar(stretches, data.route);
}

// Shows where the API actually resolved each endpoint, so a wrong guess
// ("Centro" in another state) is obvious before trusting the forecast.
function renderRouteSummary(route) {
    const t = i18n[currentLang];
    const container = document.getElementById('route-summary');
    container.hidden = !route;
    if (!route) return;

    const from = route.origin.label;
    const to = route.destination.label;
    const places = document.getElementById('route-places');
    places.textContent = `${from} → ${to}`;
    places.setAttribute('aria-label', t.routeAria(from, to));

    const km = new Intl.NumberFormat(t.locale, { maximumFractionDigits: route.distance_km < 10 ? 1 : 0 });
    document.getElementById('route-stats').textContent =
        `${km.format(route.distance_km)} km · ${formatDuration(route.duration_minutes)}`;
}

function renderRouteMap(route, points) {
    const container = document.getElementById('route-map');
    container.setAttribute('aria-label', i18n[currentLang].mapAria);
    // Leaflet is vendored, but keep the rest of the result usable if it failed to load
    if (typeof L === 'undefined') {
        container.hidden = true;
        return [];
    }
    return RouteView.render(container, route, points);
}

let currentStretches = [];

function stretchInfo(stretch) {
    const t = i18n[currentLang];
    const km = new Intl.NumberFormat(t.locale, { maximumFractionDigits: 0 });
    const mm = new Intl.NumberFormat(t.locale, { maximumFractionDigits: 1 });
    const p = stretch.point;
    return {
        time: formatTime(p.arrival ?? p.time),
        from: km.format(stretch.fromKm),
        to: km.format(stretch.toKm),
        tier: t.tiers[stretch.tier.key],
        prob: p.precipitation_probability ?? 0,
        mm: p.precipitation_mm > 0 ? mm.format(p.precipitation_mm) : '',
    };
}

// The whole trip as one bar: each stretch as wide as its distance, coloured
// like the map. Hovering or focusing a stretch highlights it on the map too.
function renderRouteBar(stretches, route) {
    const t = i18n[currentLang];
    currentStretches = stretches;
    const wrap = document.getElementById('route-bar-wrap');
    const bar = document.getElementById('route-bar');
    wrap.hidden = stretches.length === 0;
    bar.replaceChildren();
    if (wrap.hidden) return;

    bar.setAttribute('aria-label', t.barAria);
    stretches.forEach((stretch, i) => {
        const seg = document.createElement('button');
        seg.type = 'button';
        seg.className = 'route-seg';
        seg.style.flexGrow = String(stretch.toKm - stretch.fromKm);
        seg.style.background = stretch.tier.color;
        seg.setAttribute('aria-label', t.stretchAria(stretchInfo(stretch)));
        seg.addEventListener('mouseenter', () => RouteView.highlight(i));
        seg.addEventListener('focus', () => RouteView.highlight(i));
        seg.addEventListener('click', () => RouteView.highlight(i));
        seg.addEventListener('mouseleave', () => RouteView.highlight(-1));
        seg.addEventListener('blur', () => RouteView.highlight(-1));
        bar.appendChild(seg);
    });

    const km = new Intl.NumberFormat(t.locale, { maximumFractionDigits: 0 });
    const first = stretches[0].point;
    const last = stretches.at(-1).point;
    document.getElementById('route-bar-start').textContent = `${formatTime(first.arrival ?? first.time)} · km 0`;
    document.getElementById('route-bar-end').textContent =
        `${formatTime(last.arrival ?? last.time)} · km ${km.format(route?.distance_km ?? stretches.at(-1).toKm)}`;

    const legend = document.getElementById('route-legend');
    legend.replaceChildren(...[...RouteView.TIERS].reverse().map((tier) => {
        const li = document.createElement('li');
        const swatch = document.createElement('span');
        swatch.className = 'route-swatch';
        swatch.style.background = tier.color;
        li.append(swatch, t.tiers[tier.key]);
        return li;
    }));

    showStretchDetail(-1);
}

function showStretchDetail(index) {
    const t = i18n[currentLang];
    const detail = document.getElementById('route-detail');
    [...document.querySelectorAll('.route-seg')].forEach((seg, i) => seg.classList.toggle('active', i === index));
    if (index >= 0 && currentStretches[index]) {
        detail.textContent = t.stretchDetail(stretchInfo(currentStretches[index]));
        return;
    }
    const totalKm = currentStretches.reduce((sum, s) => sum + (s.toKm - s.fromKm), 0);
    const rainyKm = currentStretches
        .filter((s) => (s.point.precipitation_probability ?? 0) >= 40)
        .reduce((sum, s) => sum + (s.toKm - s.fromKm), 0);
    detail.textContent = t.barSummary(totalKm > 0 ? Math.round((rainyKm / totalKm) * 100) : 0);
}

if (typeof RouteView !== 'undefined') RouteView.onHighlight(showStretchDetail);

function formatTime(value) {
    return new Intl.DateTimeFormat(i18n[currentLang].locale, { hour: 'numeric', minute: '2-digit' })
        .format(parseUtc(value));
}

function formatDuration(minutes) {
    const total = Math.max(0, Math.round(minutes));
    const h = Math.floor(total / 60);
    const m = total % 60;
    if (h === 0) return `${m} min`;
    return m === 0 ? `${h} h` : `${h} h ${m} min`;
}

// The API returns naive UTC timestamps (e.g. "2026-12-06T14:00").
function parseUtc(time) {
    return new Date(/(Z|[+-]\d{2}:?\d{2})$/.test(time) ? time : time + 'Z');
}

setLang(currentLang);

// Use a local backend when the page itself is served locally (python -m http.server)
const API_BASE = ['localhost', '127.0.0.1'].includes(location.hostname)
    ? 'http://localhost:8000'
    : 'https://api-will-it-rain.cassanha.com';
const API_URL = `${API_BASE}/check-rain`;
const AUTOCOMPLETE_URL = `${API_BASE}/autocomplete`;

// Place suggestions while typing (ARIA combobox). Picking one stores its
// coordinates, so /check-rain uses exactly that place instead of guessing.
function setupAutocomplete(inputId, getNear) {
    const input = document.getElementById(inputId);
    const list = document.getElementById(`${inputId}-list`);
    const state = { selected: null, items: [], active: -1, timer: null, controller: null };

    function close() {
        list.hidden = true;
        list.replaceChildren();
        state.items = [];
        state.active = -1;
        input.setAttribute('aria-expanded', 'false');
        input.removeAttribute('aria-activedescendant');
    }

    function highlight(index) {
        state.active = index;
        [...list.children].forEach((li, i) => li.setAttribute('aria-selected', String(i === index)));
        if (index >= 0) {
            input.setAttribute('aria-activedescendant', list.children[index].id);
            list.children[index].scrollIntoView({ block: 'nearest' });
        } else {
            input.removeAttribute('aria-activedescendant');
        }
    }

    function choose(index) {
        const s = state.items[index];
        if (!s) return;
        state.selected = s;
        input.value = s.label;
        close();
    }

    function render(suggestions) {
        state.items = suggestions;
        list.replaceChildren();
        if (suggestions.length === 0 || document.activeElement !== input) {
            close();
            return;
        }
        suggestions.forEach((s, i) => {
            const li = document.createElement('li');
            li.id = `${inputId}-option-${i}`;
            li.setAttribute('role', 'option');
            li.setAttribute('aria-selected', 'false');

            const label = document.createElement('span');
            label.className = 'suggestion-label';
            label.textContent = s.label;
            const detail = document.createElement('span');
            detail.className = 'suggestion-detail';
            detail.textContent = s.detail;

            li.append(label, detail);
            // mousedown (not click) fires before the input loses focus
            li.addEventListener('mousedown', (e) => {
                e.preventDefault();
                choose(i);
            });
            list.appendChild(li);
        });
        list.hidden = false;
        input.setAttribute('aria-expanded', 'true');
        highlight(-1);
    }

    async function fetchSuggestions(query) {
        state.controller?.abort();
        state.controller = new AbortController();

        const params = new URLSearchParams({ q: query, lang: currentLang });
        const near = getNear?.();
        if (near) {
            params.set('lat', near.lat.toFixed(4));
            params.set('lon', near.lon.toFixed(4));
        }
        try {
            const response = await fetch(`${AUTOCOMPLETE_URL}?${params}`, { signal: state.controller.signal });
            if (!response.ok) return close();  // suggestions are optional: fail quietly
            const data = await response.json();
            if (input.value.trim() === query) render(data.suggestions || []);
        } catch (e) {
            if (e.name !== 'AbortError') close();
        }
    }

    input.addEventListener('input', () => {
        state.selected = null;  // typed text no longer matches the chosen place
        clearTimeout(state.timer);
        const query = input.value.trim();
        if (query.length < 3) {
            state.controller?.abort();
            return close();
        }
        state.timer = setTimeout(() => fetchSuggestions(query), 300);
    });

    input.addEventListener('keydown', (e) => {
        const open = !list.hidden && state.items.length > 0;
        if (e.key === 'ArrowDown' && open) {
            e.preventDefault();
            highlight((state.active + 1) % state.items.length);
        } else if (e.key === 'ArrowUp' && open) {
            e.preventDefault();
            highlight(state.active <= 0 ? state.items.length - 1 : state.active - 1);
        } else if (e.key === 'Enter' && open && state.active >= 0) {
            e.preventDefault();
            choose(state.active);
        } else if (e.key === 'Escape') {
            // Also drop a pending lookup: it would spend LocationIQ quota for nothing
            clearTimeout(state.timer);
            state.controller?.abort();
            if (open) {
                e.preventDefault();
                close();
            }
        }
    });

    input.addEventListener('blur', () => {
        clearTimeout(state.timer);
        close();
    });

    return {
        // Coordinates only while the field still shows the chosen suggestion
        coords() {
            const s = state.selected;
            return s && input.value.trim() === s.label ? { lat: s.lat, lon: s.lon } : null;
        },
    };
}

const originAutocomplete = setupAutocomplete('origin');
const destinationAutocomplete = setupAutocomplete('destination', () => originAutocomplete.coords());

document.getElementById('btn').addEventListener('click', handleSubmit);

async function handleSubmit() {
    const origin = document.getElementById('origin').value.trim();
    const destination = document.getElementById('destination').value.trim();
    const departure = document.getElementById('departure_time').value.trim();

    if (!origin || !destination) {
        alert(i18n[currentLang].alertFields);
        return;
    }

    if (departure) {
        const selectedTime = new Date(departure);
        const now = new Date();
        now.setSeconds(0, 0);

        if (selectedTime < now) {
            alert(i18n[currentLang].alertPast);
            return;
        }
    }

    const btn = document.getElementById('btn');
    const result = document.getElementById('result');
    const error = document.getElementById('error');

    btn.disabled = true;
    btn.textContent = i18n[currentLang].btnLoading;
    result.classList.remove('show');
    error.classList.remove('show');
    lastData = null;
    lastError = null;

    try {
        const data = await fetchWeather(origin, destination, departure,
            originAutocomplete.coords(), destinationAutocomplete.coords());
        lastData = data;

        renderResult(data);
        result.classList.add('show');

    } catch (e) {
        lastError = e instanceof ApiError ? e : new ApiError('errGeneric');
        renderError(lastError);
        error.classList.add('show');
    } finally {
        btn.disabled = false;
        btn.textContent = i18n[currentLang].btn;
    }
}

async function fetchWeather(origin, destination, departure, originCoords, destinationCoords) {
    const body = { origin, destination };
    if (originCoords) body.origin_coords = originCoords;
    if (destinationCoords) body.destination_coords = destinationCoords;
    if (departure) {
        const localDate = new Date(departure);
        body.departure_time = localDate.toISOString();
    }

    let response;
    try {
        response = await fetch(API_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
    } catch {
        throw new ApiError('errNetwork');
    }

    if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw toApiError(response.status, errorData.detail);
    }

    return await response.json();
}

// FastAPI returns `detail` as a string for HTTPException and as an array for
// request validation (422); slowapi's 429 and the generic 404/500 handlers
// return `{"error": ...}` with no `detail` at all.
function toApiError(status, detail) {
    if (status === 429) return new ApiError('errRateLimit');
    if (status === 503 && /busy/i.test(typeof detail === 'string' ? detail : '')) return new ApiError('errBusy');

    if (Array.isArray(detail)) return new ApiError('errValidation');

    const text = typeof detail === 'string' ? detail : '';

    if (status === 404) {
        const match = text.match(/^(Origin|Destination) '(.*)' not found\.?$/);
        if (match) {
            return new ApiError(match[1] === 'Origin' ? 'errOriginNotFound' : 'errDestinationNotFound', match[2]);
        }
        return new ApiError('errNotFound');
    }

    if (status === 400 && /past/i.test(text)) return new ApiError('alertPast');
    if (status === 400 && /too far ahead/i.test(text)) return new ApiError('errTooFarAhead');
    if (status === 422 && /route/i.test(text)) return new ApiError('errNoRoute');
    if (status === 422 && /weather/i.test(text)) return new ApiError('errWeatherUnavailable');
    if (status === 422) return new ApiError('errValidation');

    return new ApiError('errGeneric');
}