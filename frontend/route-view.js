// Route map: the trip drawn on a dark map, each stretch coloured by the
// chance of rain where and when the traveller passes it.
//
// The API returns the route shape as [lat, lon, km] vertices and forecast
// points with their road distance (km). Each forecast point "owns" the
// stretch closer to it than to its neighbours; the shape is cut at those
// boundaries so every stretch can be coloured and highlighted on its own.
const RouteView = (() => {
    const TIERS = [
        // One blue ramp: the rainier the stretch, the brighter it reads on the dark map
        { min: 70, key: 'veryLikely', color: '#a8d4ff', weight: 6 },
        { min: 40, key: 'likely', color: '#3b8eea', weight: 6 },
        { min: 20, key: 'possible', color: '#3f6d9e', weight: 5 },
        { min: 0, key: 'dry', color: '#66645f', weight: 4 },
    ];

    function tierFor(prob) {
        return TIERS.find((t) => (prob ?? 0) >= t.min);
    }

    // Point on the route shape at a given road distance (linear interpolation).
    function pointAtKm(geometry, km) {
        if (km <= geometry[0][2]) return [geometry[0][0], geometry[0][1]];
        for (let i = 1; i < geometry.length; i++) {
            const [lat, lon, k] = geometry[i];
            if (k >= km) {
                const [plat, plon, pk] = geometry[i - 1];
                const f = k === pk ? 0 : (km - pk) / (k - pk);
                return [plat + (lat - plat) * f, plon + (lon - plon) * f];
            }
        }
        const last = geometry[geometry.length - 1];
        return [last[0], last[1]];
    }

    function sliceGeometry(geometry, fromKm, toKm) {
        const inner = geometry.filter((g) => g[2] > fromKm && g[2] < toKm).map((g) => [g[0], g[1]]);
        return [pointAtKm(geometry, fromKm), ...inner, pointAtKm(geometry, toKm)];
    }

    // One stretch per forecast point: [fromKm, toKm] around it, plus its forecast.
    function buildStretches(route, points) {
        const totalKm = route?.distance_km ?? 0;
        const located = points
            .filter((p) => typeof p.distance_km === 'number')
            .sort((a, b) => a.distance_km - b.distance_km);
        if (located.length === 0 || totalKm <= 0) return [];

        return located.map((p, i) => {
            const prev = located[i - 1];
            const next = located[i + 1];
            const fromKm = prev ? (prev.distance_km + p.distance_km) / 2 : 0;
            const toKm = next ? (p.distance_km + next.distance_km) / 2 : totalKm;
            return { fromKm, toKm, point: p, tier: tierFor(p.precipitation_probability) };
        }).filter((s) => s.toKm > s.fromKm);
    }

    let map = null;
    let layer = null;
    let lines = [];
    let active = -1;
    let drawToken = 0;
    const listeners = new Set();
    const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    // The map is the page's backdrop, so it exists before any search.
    // `view` is [[lat, lon], zoom].
    function init(container, view) {
        if (map) return map;
        map = L.map(container, {
            zoomControl: false,
            scrollWheelZoom: window.matchMedia('(min-width: 900px)').matches,
            attributionControl: true,
            zoomSnap: 0.25,
        });
        L.control.zoom({ position: 'topright' }).addTo(map);
        // OSM's standard tiles need no key (CARTO's now do outside localhost);
        // style.css darkens them to match the page.
        L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 19,
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        }).addTo(map);
        layer = L.layerGroup().addTo(map);
        map.setView(view[0], view[1]);
        return map;
    }

    function styleFor(stretch, isActive) {
        return {
            color: stretch.tier.color,
            weight: stretch.tier.weight + (isActive ? 4 : 0),
            opacity: active === -1 || isActive ? 1 : 0.55,
            lineCap: 'round',
            lineJoin: 'round',
        };
    }

    function highlight(index) {
        active = index;
        lines.forEach(({ line, stretch }, i) => {
            line.setStyle(styleFor(stretch, i === index));
            if (i === index) line.bringToFront();
        });
        listeners.forEach((fn) => fn(index));
    }

    function clear() {
        drawToken++;
        layer?.clearLayers();
        lines = [];
        active = -1;
    }

    // Reveals the route from start to finish, each stretch taking its share of the time.
    function animateDraw(token, extras, totalKm) {
        if (token !== drawToken) return;
        extras.forEach((el) => {
            el.style.transition = 'opacity 400ms ease';
            el.style.opacity = '';
        });
        const totalMs = 1100;
        lines.forEach(({ line, stretch }) => {
            const el = line.getElement();
            if (!el) return;
            const length = el.getTotalLength();
            const delay = (stretch.fromKm / totalKm) * totalMs;
            const duration = Math.max(60, ((stretch.toKm - stretch.fromKm) / totalKm) * totalMs);
            el.style.strokeDasharray = `${length} ${length}`;
            el.style.strokeDashoffset = String(length);
            el.style.opacity = '';
            el.getBoundingClientRect();  // commit the start state before transitioning
            el.style.transition = `stroke-dashoffset ${duration}ms linear ${delay}ms`;
            el.style.strokeDashoffset = '0';
            setTimeout(() => {
                if (token !== drawToken) return;
                el.style.transition = '';
                el.style.strokeDasharray = '';
                el.style.strokeDashoffset = '';
            }, delay + duration + 50);
        });
    }

    // Draws the route; returns the stretches so other views can reuse them.
    // `padding` is { topLeft: [x, y], bottomRight: [x, y] } around the fitted route.
    function render(route, points, padding) {
        const geometry = route?.geometry ?? [];
        const stretches = buildStretches(route, points);
        clear();
        if (!map || geometry.length < 2) return stretches;

        const token = drawToken;
        const animate = !reducedMotion();
        const extras = [];

        // Thin dark casing under the coloured stretches keeps them readable on any tile
        const casing = L.polyline(geometry.map((g) => [g[0], g[1]]), { color: '#080808', weight: 10, opacity: 0.8 }).addTo(layer);
        extras.push(casing.getElement());

        stretches.forEach((stretch, i) => {
            const line = L.polyline(sliceGeometry(geometry, stretch.fromKm, stretch.toKm), styleFor(stretch, false));
            line.on('mouseover click', () => highlight(i));
            line.on('mouseout', () => highlight(-1));
            line.addTo(layer);
            lines.push({ line, stretch });
        });

        // Origin hollow, destination filled, like the From / To rows
        const endpoint = (latlng, stroke, fill) => L.circleMarker(latlng, {
            radius: 6, color: stroke, weight: 2, fillColor: fill, fillOpacity: 1,
        }).addTo(layer);
        extras.push(endpoint([geometry[0][0], geometry[0][1]], '#e9e7e2', '#0b0b0a').getElement());
        extras.push(endpoint([geometry.at(-1)[0], geometry.at(-1)[1]], '#0b0b0a', '#e9e7e2').getElement());

        if (animate) {
            extras.forEach((el) => { el.style.opacity = '0'; });
            lines.forEach(({ line }) => { line.getElement().style.opacity = '0'; });
        }

        const bounds = L.latLngBounds(geometry.map((g) => [g[0], g[1]]));
        const fit = {
            paddingTopLeft: padding?.topLeft ?? [32, 32],
            paddingBottomRight: padding?.bottomRight ?? [32, 32],
        };
        // The layout may have just changed: Leaflet must measure the container again
        map.invalidateSize();
        if (!animate) {
            map.fitBounds(bounds, fit);
            return stretches;
        }

        let started = false;
        const start = () => {
            if (started) return;
            started = true;
            animateDraw(token, extras, route.distance_km || stretches.at(-1)?.toKm || 1);
        };
        map.once('moveend', start);
        setTimeout(start, 1400);  // moveend may not fire when the view does not change
        map.flyToBounds(bounds, { ...fit, duration: 0.9 });
        return stretches;
    }

    return {
        TIERS,
        tierFor,
        buildStretches,
        init,
        render,
        clear,
        highlight,
        onHighlight: (fn) => listeners.add(fn),
    };
})();
