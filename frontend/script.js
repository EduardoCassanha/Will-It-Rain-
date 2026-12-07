const i18n = {
    en: {
        subtitle: "See where and when it rains along your drive.",
        originLabel: "Origin",
        destinationLabel: "Destination",
        originPlaceholder: "Where from?",
        destinationPlaceholder: "Where to?",
        swapAria: "Swap origin and destination",
        whenLabel: "Leaving",
        chips: { now: "Now", in1: "+1 h", in3: "+3 h", tomorrow: "Tomorrow 8 AM", custom: "Pick…" },
        examplesLabel: "Try",
        langAria: "Language",
        btn: "Check the route",
        btnLoading: "Checking the sky…",
        alertFields: "Fill in where you leave from and where you're going.",
        alertPast: "Departure time cannot be in the past.",
        umbrella: "Take an umbrella",
        good: "You're good to go",
        peakAt: (time) => `Peak around ${time}`,
        lowAll: "Low chance all the way",
        pctLabel: "max. chance",
        bestTime: (shift, prob) => ({ lead: "Leave at ", rest: ` (${shift}) and the chance drops to ${prob}%.` }),
        later: (d) => `${d} later`,
        earlier: (d) => `${d} earlier`,
        bestTimeBtn: "Use this time",
        stats: { distance: "distance", duration: "drive", arrival: "arrival", intensity: "peak rain", none: "no rain" },
        durationShort: (h, m) => h === 0 ? `${m} min` : `${h}h ${String(m).padStart(2, "0")}m`,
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
        subtitle: "Veja onde e quando chove no caminho da sua viagem.",
        originLabel: "Origem",
        destinationLabel: "Destino",
        originPlaceholder: "De onde você sai?",
        destinationPlaceholder: "Para onde vai?",
        swapAria: "Inverter origem e destino",
        whenLabel: "Saída",
        chips: { now: "Agora", in1: "+1 h", in3: "+3 h", tomorrow: "Amanhã 8h", custom: "Escolher…" },
        examplesLabel: "Experimente",
        langAria: "Idioma",
        btn: "Ver a rota",
        btnLoading: "Olhando o céu…",
        alertFields: "Preencha de onde você sai e para onde vai.",
        alertPast: "O horário de saída não pode estar no passado.",
        umbrella: "Leve guarda-chuva",
        good: "Pode ir tranquilo",
        peakAt: (time) => `Pico por volta das ${time}`,
        lowAll: "Chance baixa no caminho todo",
        pctLabel: "chance máx.",
        bestTime: (shift, prob) => ({ lead: "Saindo às ", rest: ` (${shift}), a chance cai para ${prob}%.` }),
        later: (d) => `${d} depois`,
        earlier: (d) => `${d} antes`,
        bestTimeBtn: "Usar horário",
        stats: { distance: "distância", duration: "viagem", arrival: "chegada", intensity: "chuva máx.", none: "sem chuva" },
        durationShort: (h, m) => h === 0 ? `${m} min` : `${h}h${String(m).padStart(2, "0")}`,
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

const ICONS = {
    umbrella: '<svg viewBox="0 0 48 48"><path d="M24 6C13.5 6 5.4 13.7 5 23.6c2.4-2.2 5.2-2.2 7.6 0 2.4-2.2 5.2-2.2 7.6 0 1.1-1 2.3-1.6 3.8-1.6s2.7.6 3.8 1.6c2.4-2.2 5.2-2.2 7.6 0 2.4-2.2 5.2-2.2 7.6 0C42.6 13.7 34.5 6 24 6Z" fill="currentColor"/><path d="M24 22.5V37a4 4 0 0 1-8 0" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>',
    sun: '<svg viewBox="0 0 48 48"><circle cx="24" cy="24" r="8.5" fill="currentColor"/><path d="M24 5v5M24 38v5M5 24h5M38 24h5M10.6 10.6l3.5 3.5M33.9 33.9l3.5 3.5M10.6 37.4l3.5-3.5M33.9 14.1l3.5-3.5" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>',
};
const SUN_COLOR = '#fbbf24';
const DESKTOP = window.matchMedia('(min-width: 900px)');

let currentLang = localStorage.getItem('lang') || 'en';

let lastData = null;
let lastError = null;

function setLang(lang) {
    currentLang = lang;
    localStorage.setItem('lang', lang);

    const t = i18n[lang];

    document.documentElement.lang = lang === 'pt' ? 'pt-BR' : 'en';
    document.getElementById('subtitle').textContent = t.subtitle;
    document.querySelector('label[for="origin"]').textContent = t.originLabel;
    document.querySelector('label[for="destination"]').textContent = t.destinationLabel;
    document.getElementById('origin').placeholder = t.originPlaceholder;
    document.getElementById('destination').placeholder = t.destinationPlaceholder;
    document.getElementById('swap').setAttribute('aria-label', t.swapAria);
    document.getElementById('when-label').textContent = t.whenLabel;
    document.getElementById('examples-label').textContent = t.examplesLabel;
    document.getElementById('lang-toggle').setAttribute('aria-label', t.langAria);
    document.getElementById('route-map').setAttribute('aria-label', t.mapAria);
    setButtonLabel();
    renderChips();

    for (const [key, label] of Object.entries(t.credits)) {
        document.getElementById(`credit-${key}`).textContent = label;
    }

    for (const code of ['en', 'pt']) {
        const button = document.getElementById(`lang-${code}`);
        button.classList.toggle('active', lang === code);
        button.setAttribute('aria-pressed', String(lang === code));
    }

    if (lastData) renderPanel(lastData, currentStretches);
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
    const el = document.getElementById('error');
    el.textContent = typeof msg === 'function' ? msg(err.arg) : msg;
    el.classList.add('show');
}

function clearError() {
    lastError = null;
    document.getElementById('error').classList.remove('show');
}

// ---- Departure time: quick choices, or a custom date and time ----

let whenChoice = 'now';

function eightTomorrow() {
    const d = new Date();
    d.setDate(d.getDate() + 1);
    d.setHours(8, 0, 0, 0);
    return d;
}

function renderChips() {
    const t = i18n[currentLang];
    document.querySelectorAll('#when-chips .chip').forEach((chip) => {
        const key = chip.dataset.when;
        if (key === 'custom') {
            chip.setAttribute('aria-label', t.chips.custom);
            chip.title = t.chips.custom;
        } else {
            chip.textContent = t.chips[key];
        }
        chip.setAttribute('aria-checked', String(key === whenChoice));
        chip.tabIndex = key === whenChoice ? 0 : -1;
    });
}

function chooseWhen(key, focus = false) {
    whenChoice = key;
    renderChips();
    const custom = document.getElementById('departure_time');
    custom.hidden = key !== 'custom';
    if (key === 'custom') {
        custom.min = toLocalInputValue(new Date());
        if (!custom.value) custom.value = toLocalInputValue(new Date(Date.now() + 60 * 60 * 1000));
        if (focus) custom.focus();
    }
}

function selectedDeparture() {
    switch (whenChoice) {
        case 'in1': return new Date(Date.now() + 60 * 60 * 1000);
        case 'in3': return new Date(Date.now() + 3 * 60 * 60 * 1000);
        case 'tomorrow': return eightTomorrow();
        case 'custom': {
            const value = document.getElementById('departure_time').value;
            return value ? new Date(value) : null;
        }
        default: return null;  // now: the API uses the current time
    }
}

function setupChips() {
    const group = document.getElementById('when-chips');
    const chips = () => [...group.querySelectorAll('.chip')];
    group.addEventListener('click', (e) => {
        const chip = e.target.closest('.chip');
        if (chip) chooseWhen(chip.dataset.when, true);
    });
    // Radio group keyboard pattern: arrows move the choice
    group.addEventListener('keydown', (e) => {
        const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
        if (!step) return;
        e.preventDefault();
        const all = chips();
        const index = all.findIndex((c) => c.dataset.when === whenChoice);
        const next = all[(index + step + all.length) % all.length];
        chooseWhen(next.dataset.when);
        next.focus();
    });
}

// ---- Result ----

function renderResult(data) {
    const padding = mapPadding();
    const stretches = typeof L === 'undefined'
        ? RouteView.buildStretches(data.route, data.route_weather || [])
        : RouteView.render(data.route, data.route_weather || [], padding);
    renderPanel(data, stretches);
}

// Everything in the side panel; safe to call again after a language change.
function renderPanel(data, stretches) {
    const t = i18n[currentLang];
    const points = data.route_weather || [];
    const prob = data.max_precipitation_probability ?? 0;
    const rain = Boolean(data.will_rain);

    const tier = RouteView.tierFor(prob);
    const color = rain ? (tier.key === 'dry' ? '#7dd3fc' : tier.color) : SUN_COLOR;
    document.body.style.setProperty('--verdict', color);

    document.getElementById('verdict-icon').innerHTML = rain ? ICONS.umbrella : ICONS.sun;
    document.getElementById('recommendation').textContent = rain ? t.umbrella : t.good;
    document.getElementById('verdict-pct').textContent = `${prob}%`;
    document.getElementById('verdict-pct-label').textContent = t.pctLabel;

    const peak = points.length > 0
        ? points.reduce((a, b) => (a.precipitation_probability >= b.precipitation_probability ? a : b))
        : null;
    document.getElementById('probability').textContent = peak && prob >= 20
        ? t.peakAt(formatTime(peak.arrival ?? peak.time))
        : t.lowAll;

    renderRoutePlaces(data.route);
    renderStats(data.route, points);
    renderBestTime(data.best_departure);
    renderRouteBar(stretches, data.route);
}

// Shows where the API actually resolved each endpoint, so a wrong guess
// ("Centro" in another state) is obvious before trusting the forecast.
function renderRoutePlaces(route) {
    const t = i18n[currentLang];
    const places = document.getElementById('route-places');
    places.hidden = !route;
    if (!route) return;
    const from = route.origin.label;
    const to = route.destination.label;
    places.textContent = `${from} → ${to}`;
    places.setAttribute('aria-label', t.routeAria(from, to));
}

function renderStats(route, points) {
    const t = i18n[currentLang];
    const list = document.getElementById('route-stats');
    const stats = [];
    if (route) {
        const km = new Intl.NumberFormat(t.locale, { maximumFractionDigits: route.distance_km < 10 ? 1 : 0 });
        stats.push([km.format(route.distance_km), 'km', t.stats.distance]);
        const total = Math.max(0, Math.round(route.duration_minutes));
        stats.push([t.durationShort(Math.floor(total / 60), total % 60), '', t.stats.duration]);
    }
    const last = points.at(-1);
    if (last?.arrival) stats.push([formatTime(last.arrival), '', t.stats.arrival]);
    const maxMm = Math.max(0, ...points.map((p) => p.precipitation_mm ?? 0));
    const mm = new Intl.NumberFormat(t.locale, { maximumFractionDigits: 1 });
    stats.push(maxMm > 0 ? [mm.format(maxMm), 'mm/h', t.stats.intensity] : ['0', 'mm', t.stats.none]);

    list.replaceChildren(...stats.map(([value, unit, label]) => {
        const li = document.createElement('li');
        const strong = document.createElement('strong');
        strong.textContent = value;
        if (unit) {
            const small = document.createElement('small');
            small.textContent = unit;
            strong.append(small);
        }
        const span = document.createElement('span');
        span.textContent = label;
        li.append(strong, span);
        return li;
    }));
}

// A nearby departure the API found clearly drier, with a one-tap re-check.
function renderBestTime(best) {
    const t = i18n[currentLang];
    const box = document.getElementById('best-time');
    box.hidden = !best;
    if (!best) return;

    const offset = best.offset_minutes ?? 0;
    const minutes = Math.abs(offset);
    // "~6 h later" reads better than "5 h 53 min later" for a whole-hour suggestion
    const amount = minutes % 60 === 0 || minutes < 60 ? formatDuration(minutes) : `~${Math.round(minutes / 60)} h`;
    const shift = (offset >= 0 ? t.later : t.earlier)(amount);
    const { lead, rest } = t.bestTime(shift, best.max_precipitation_probability);
    const time = document.createElement('strong');
    time.textContent = formatTime(best.departure_time);
    document.getElementById('best-time-text').replaceChildren(lead, time, rest);

    const button = document.getElementById('best-time-btn');
    button.textContent = t.bestTimeBtn;
    button.onclick = () => {
        chooseWhen('custom');
        document.getElementById('departure_time').value = toLocalInputValue(parseUtc(best.departure_time));
        document.getElementById('trip-form').requestSubmit();
    };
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
        seg.style.setProperty('--i', String(i));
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

// ---- Map backdrop ----

// A rough starting view from the browser's time zone: no location prompt.
function defaultView() {
    const zone = Intl.DateTimeFormat().resolvedOptions().timeZone || '';
    if (zone === 'America/Sao_Paulo') return [[-23.2, -46.9], 7];
    const brazil = ['Bahia', 'Fortaleza', 'Recife', 'Belem', 'Manaus', 'Cuiaba', 'Campo_Grande', 'Porto_Velho',
        'Boa_Vista', 'Rio_Branco', 'Maceio', 'Araguaina', 'Santarem', 'Noronha'];
    if (brazil.some((city) => zone === `America/${city}`)) return [[-12, -48], 5];
    if (zone.startsWith('Europe/')) return [[48, 9], 5];
    if (zone.startsWith('America/')) return [[38, -96], 4];
    if (zone.startsWith('Asia/')) return [[28, 100], 4];
    if (zone.startsWith('Australia/')) return [[-27, 135], 4];
    return [[20, 0], 3];
}

function panelInset() {
    return DESKTOP.matches ? document.getElementById('panel').getBoundingClientRect().right : 0;
}

// Keeps the fitted route clear of the floating panel on wide screens.
function mapPadding() {
    if (DESKTOP.matches) return { topLeft: [panelInset() + 48, 64], bottomRight: [64, 64] };
    return { topLeft: [28, 28], bottomRight: [28, 44] };
}

function setupMap() {
    const container = document.getElementById('route-map');
    // Leaflet is vendored, but keep the rest of the page usable if it failed to load
    if (typeof L === 'undefined') {
        container.hidden = true;
        return;
    }
    RouteView.init(container, defaultView(), panelInset());
}

// ---- Formatting ----

function formatTime(value) {
    return formatClock(parseUtc(value));
}

function formatClock(date) {
    return new Intl.DateTimeFormat(i18n[currentLang].locale, { hour: 'numeric', minute: '2-digit' }).format(date);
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

// Value for <input type="datetime-local"> in the user's own time zone.
function toLocalInputValue(date) {
    const pad = (n) => String(n).padStart(2, '0');
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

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
        // Field text plus the chosen place, so swapping keeps exact coordinates
        snapshot() {
            return { value: input.value, selected: state.selected };
        },
        restore(snap) {
            input.value = snap.value;
            state.selected = snap.selected;
            close();
        },
    };
}

const originAutocomplete = setupAutocomplete('origin');
const destinationAutocomplete = setupAutocomplete('destination', () => originAutocomplete.coords());

function swapPlaces() {
    const origin = originAutocomplete.snapshot();
    originAutocomplete.restore(destinationAutocomplete.snapshot());
    destinationAutocomplete.restore(origin);
    const button = document.getElementById('swap');
    button.classList.remove('spin');
    void button.offsetWidth;  // restart the rotation
    button.classList.add('spin');
}

let loading = false;

function setButtonLabel() {
    const btn = document.getElementById('btn');
    btn.textContent = loading ? i18n[currentLang].btnLoading : i18n[currentLang].btn;
}

function setLoading(on) {
    loading = on;
    const btn = document.getElementById('btn');
    btn.disabled = on;
    btn.classList.toggle('loading', on);
    btn.setAttribute('aria-busy', String(on));
    setButtonLabel();
    document.getElementById('skeleton').hidden = !on;
}

async function handleSubmit(e) {
    e?.preventDefault();
    if (loading) return;

    const originInput = document.getElementById('origin');
    const destinationInput = document.getElementById('destination');
    const origin = originInput.value.trim();
    const destination = destinationInput.value.trim();
    const departure = selectedDeparture();

    clearError();
    if (!origin || !destination) {
        lastError = new ApiError('alertFields');
        renderError(lastError);
        (origin ? destinationInput : originInput).focus();
        return;
    }
    if (whenChoice === 'custom' && departure && departure < new Date(Date.now() - 60 * 1000)) {
        lastError = new ApiError('alertPast');
        renderError(lastError);
        return;
    }

    const result = document.getElementById('result');
    result.hidden = true;
    result.classList.remove('reveal');
    lastData = null;
    RouteView.clear();
    setLoading(true);

    try {
        const data = await fetchWeather(origin, destination, departure,
            originAutocomplete.coords(), destinationAutocomplete.coords());
        lastData = data;
        setLoading(false);
        result.hidden = false;
        document.body.classList.add('has-result');
        renderResult(data);
        void result.offsetWidth;  // restart the entry animation
        result.classList.add('reveal');
        if (!DESKTOP.matches) {
            // Bring the verdict up under the pinned map
            const stage = document.querySelector('.stage');
            const top = result.getBoundingClientRect().top + window.scrollY - stage.offsetHeight - 12;
            window.scrollTo({ top: Math.max(0, top), behavior: 'smooth' });
        }
    } catch (err) {
        setLoading(false);
        lastError = err instanceof ApiError ? err : new ApiError('errGeneric');
        renderError(lastError);
    }
}

async function fetchWeather(origin, destination, departure, originCoords, destinationCoords) {
    const body = { origin, destination };
    if (originCoords) body.origin_coords = originCoords;
    if (destinationCoords) body.destination_coords = destinationCoords;
    if (departure) body.departure_time = departure.toISOString();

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

setLang(currentLang);
setupChips();
setupMap();

document.getElementById('trip-form').addEventListener('submit', handleSubmit);
document.getElementById('swap').addEventListener('click', swapPlaces);
document.getElementById('examples').addEventListener('click', (e) => {
    const example = e.target.closest('.example');
    if (!example) return;
    originAutocomplete.restore({ value: example.dataset.from, selected: null });
    destinationAutocomplete.restore({ value: example.dataset.to, selected: null });
    document.getElementById('trip-form').requestSubmit();
});
