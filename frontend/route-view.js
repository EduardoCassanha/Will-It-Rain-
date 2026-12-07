// Route map: the trip drawn on a dark map, each stretch coloured by the
// chance of rain where and when the traveller passes it.
//
// The API returns the route shape as [lat, lon, km] vertices and forecast
// points with their road distance (km). Each forecast point "owns" the
// stretch closer to it than to its neighbours; the shape is cut at those
// boundaries so every stretch can be coloured and highlighted on its own.
const RouteView = (() => {
    const TIERS = [
        { min: 70, key: 'veryLikely', color: '#a78bfa', weight: 7 },
        { min: 40, key: 'likely', color: '#3b82f6', weight: 6 },
        { min: 20, key: 'possible', color: '#7dd3fc', weight: 5 },
        { min: 0, key: 'dry', color: '#6b7280', weight: 4 },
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
    const listeners = new Set();

    function ensureMap(container) {
        if (map) return map;
        map = L.map(container, { zoomControl: true, scrollWheelZoom: false, attributionControl: true });
        // OSM's standard tiles need no key (CARTO's now do outside localhost);
        // style.css darkens them to match the page.
        L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 19,
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        }).addTo(map);
        layer = L.layerGroup().addTo(map);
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

    // Draws the route; returns the stretches so other views can reuse them.
    function render(container, route, points) {
        const geometry = route?.geometry ?? [];
        const stretches = buildStretches(route, points);
        container.hidden = geometry.length < 2;
        if (container.hidden) return stretches;

        ensureMap(container);
        layer.clearLayers();
        lines = [];
        active = -1;

        // Thin dark casing under the coloured stretches keeps them readable on any tile
        L.polyline(geometry.map((g) => [g[0], g[1]]), { color: '#0b0b0b', weight: 10, opacity: 0.6 }).addTo(layer);

        stretches.forEach((stretch, i) => {
            const line = L.polyline(sliceGeometry(geometry, stretch.fromKm, stretch.toKm), styleFor(stretch, false));
            line.on('mouseover click', () => highlight(i));
            line.on('mouseout', () => highlight(-1));
            line.addTo(layer);
            lines.push({ line, stretch });
        });

        const endpoint = (latlng, color) => L.circleMarker(latlng, {
            radius: 7, color: '#0b0b0b', weight: 2, fillColor: color, fillOpacity: 1,
        }).addTo(layer);
        endpoint([geometry[0][0], geometry[0][1]], '#f0f0f0');
        endpoint([geometry.at(-1)[0], geometry.at(-1)[1]], '#60a5fa');

        // The card was hidden while loading: Leaflet must measure it again before fitting
        requestAnimationFrame(() => {
            map.invalidateSize();
            map.fitBounds(L.latLngBounds(geometry.map((g) => [g[0], g[1]])), { padding: [24, 24] });
        });
        return stretches;
    }

    return {
        TIERS,
        tierFor,
        buildStretches,
        render,
        highlight,
        onHighlight: (fn) => listeners.add(fn),
    };
})();
