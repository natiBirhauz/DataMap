// src/App.js
import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { MapContainer, TileLayer, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import './App.css';
import worldGeoJSON from './world.geo.json';
import { getClientWorldData } from './dataEngine';

// Backend URL: custom env var, localhost for dev, or production Render backend
const BACKEND_URL =
    process.env.REACT_APP_BACKEND_URL ||
    (typeof window !== 'undefined' && (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
        ? 'http://localhost:8000'
        : 'https://datamap-6vmr.onrender.com');

const SAMPLE_TOPICS = [
    { label: 'Cats', query: 'number of cats' },
    { label: 'Coffee', query: 'coffee consumption' },
    { label: 'Happiness', query: 'happiness index' },
    { label: 'Renewable Energy', query: 'renewable energy' },
    { label: 'GDP Per Capita', query: 'gdp per capita' }
];

const escapeHtml = (str) =>
    String(str ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');

// Natural Earth GeoJSON uses "-99" in iso_a3 for France (FRA) and Norway (NOR)
const getCountryIso = (props) => {
    if (!props) return '';
    if (props.iso_a3 && props.iso_a3 !== '-99') return props.iso_a3;
    return props.iso_a3_eh || props.adm0_a3 || '';
};

const getChoroplethColor = (value, maxValue) => {
    if (value == null || !isFinite(value) || maxValue <= 0) return '#BFBFBF';
    const intensity = value / maxValue;
    if (intensity > 0.8) return '#800026';
    if (intensity > 0.6) return '#BD0026';
    if (intensity > 0.4) return '#E31A1C';
    if (intensity > 0.2) return '#FC4E2A';
    return '#FED976';
};

const formatLegendVal = (val, max) => {
    if (max <= 20) return Number(val.toFixed(1)).toLocaleString();
    return Math.round(val).toLocaleString();
};

// --- Map Data Layer ---
const DataLayer = ({ mapData }) => {
    const map = useMap();
    const geoJsonLayerRef = useRef(null);

    useEffect(() => {
        if (geoJsonLayerRef.current) {
            map.removeLayer(geoJsonLayerRef.current);
            geoJsonLayerRef.current = null;
        }
        if (!mapData || mapData.length === 0) return;

        const dataMap = new Map(mapData.map(item => [item.country_code, item.value]));
        const validValues = mapData.map(item => item.value).filter(v => typeof v === 'number' && isFinite(v));
        const maxValue = validValues.length > 0 ? Math.max(...validValues) : 0;
        const mapLabel = mapData[0]?.label || 'Value';
        const safeMapLabel = escapeHtml(mapLabel);

        const newLayer = L.geoJSON(worldGeoJSON, {
            style: feature => {
                const code = getCountryIso(feature.properties);
                const value = dataMap.get(code);
                return {
                    fillColor: getChoroplethColor(value, maxValue),
                    weight: 1,
                    opacity: 1,
                    color: '#333',
                    dashArray: '3',
                    fillOpacity: 0.7
                };
            },
            onEachFeature: (feature, layer) => {
                const code = getCountryIso(feature.properties);
                const value = dataMap.get(code);
                const safeName = escapeHtml(feature.properties?.name || code || 'Unknown');
                const formattedVal = value !== undefined && value !== null ? value.toLocaleString() : 'No data';
                const html = `<strong>${safeName}</strong><br/>${safeMapLabel}: ${formattedVal}`;
                layer.bindPopup(html);
                layer.bindTooltip(html, { sticky: true });
                layer.on({
                    mouseover: (e) => {
                        e.target.setStyle({ weight: 2, color: '#fff', fillOpacity: 0.88 });
                    },
                    mouseout: (e) => {
                        newLayer.resetStyle(e.target);
                    }
                });
            }
        });

        newLayer.addTo(map);
        geoJsonLayerRef.current = newLayer;

        return () => {
            if (geoJsonLayerRef.current) {
                map.removeLayer(geoJsonLayerRef.current);
                geoJsonLayerRef.current = null;
            }
        };
    }, [mapData, map]);

    return null;
};

// --- Legend ---
const Legend = ({ mapData }) => {
    if (!mapData || mapData.length === 0) return null;

    const validValues = mapData.map(item => item.value).filter(v => typeof v === 'number' && isFinite(v));
    const max = validValues.length > 0 ? Math.max(...validValues) : 0;
    const label = mapData[0]?.label || 'Legend';
    const source = mapData[0]?.source || '';
    if (max <= 0) return null;

    const sourceBadge =
        source === 'ai'
            ? '🤖 Live AI Search'
            : source === 'world_bank'
            ? '🌍 World Bank Live API'
            : source === 'wikipedia_live'
            ? '📖 Wikipedia Live Table'
            : source === 'curated'
            ? '📊 Reference Dataset'
            : null;

    const steps = [0, 0.2, 0.4, 0.6, 0.8];

    return (
        <div className="legend">
            <h4>{label}</h4>
            {sourceBadge && (
                <div style={{ fontSize: '11px', marginBottom: '6px', opacity: 0.85, fontWeight: 600 }}>
                    {sourceBadge}
                </div>
            )}
            {steps.map((pct, idx) => {
                const low = pct * max;
                const high = idx < steps.length - 1 ? steps[idx + 1] * max : null;
                const sampleVal = (pct + 0.1) * max;
                return (
                    <div key={idx} className="legend-item">
                        <i style={{ background: getChoroplethColor(sampleVal, max) }}></i>
                        {formatLegendVal(low, max)} {high !== null ? `– ${formatLegendVal(high, max)}` : '+'}
                    </div>
                );
            })}
            <div className="legend-item">
                <i style={{ background: '#BFBFBF' }}></i>
                No data
            </div>
        </div>
    );
};

// --- Main App ---
function App() {
    const [query, setQuery] = useState('');
    const [mapData, setMapData] = useState([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');

    // Load initial map on mount (Cats dataset for lively first look)
    useEffect(() => {
        const initial = getClientWorldData('number of cats');
        if (initial && initial.length > 0) {
            setMapData(initial);
        }
    }, []);

    const performSearch = async (searchTerm) => {
        const trimmed = searchTerm.trim();
        if (!trimmed || loading) return;

        setLoading(true);
        setError('');

        let fetchedData = null;

        // 1. Always query live backend (Gemini Google Search + World Bank + Live Wikipedia Tables)
        const endpoint = `${BACKEND_URL}/api/query/`;
        try {
            const { data } = await axios.post(
                endpoint,
                { query: trimmed },
                { timeout: 30000 }
            );
            if (Array.isArray(data) && data.length > 0) {
                fetchedData = data;
            }
        } catch (err) {
            console.warn("Live backend lookup failed:", err.message);
            // Only fall back to client curated datasets when an exact factual topic matches (NEVER fake projections!)
            const exactCurated = getClientWorldData(trimmed);
            if (exactCurated && exactCurated.length > 0 && exactCurated[0]?.source === 'curated') {
                fetchedData = exactCurated;
            }
        }

        if (fetchedData && fetchedData.length > 0) {
            setMapData(fetchedData);
        } else {
            setError("Could not retrieve verified live data from the web right now (server may be waking up). Please try again in a few seconds.");
        }

        setLoading(false);
    };

    const handleSearch = (e) => {
        e.preventDefault();
        performSearch(query);
    };

    const handleChipClick = (topicQuery) => {
        setQuery(topicQuery);
        performSearch(topicQuery);
    };

    return (
        <div className="app-container">
            <header className="app-header">
                <div className="header-left">
                    <h1 className="logo">DataMap</h1>
                </div>

                <div className="search-section">
                    <form className="search-form" onSubmit={handleSearch}>
                        <input
                            type="text"
                            value={query}
                            onChange={(e) => setQuery(e.target.value)}
                            placeholder="Ask any question about the world (e.g. cats, coffee, GDP, renewable energy)..."
                        />
                        <button type="submit" disabled={loading || !query.trim()}>
                            {loading ? 'Searching...' : 'Search'}
                        </button>
                    </form>

                    <div className="topic-chips">
                        {SAMPLE_TOPICS.map((topic, idx) => (
                            <button
                                key={idx}
                                type="button"
                                className="topic-chip"
                                disabled={loading}
                                onClick={() => handleChipClick(topic.query)}
                            >
                                {topic.label}
                            </button>
                        ))}
                    </div>
                </div>

                <div className="header-right" />
            </header>

            <main className="map-area">
                {error && <div className="error-banner">{error}</div>}
                <MapContainer center={[30, 0]} zoom={2.5} zoomSnap={0.5} scrollWheelZoom={true} style={{ height: '100%', width: '100%' }}>
                    <TileLayer
                        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                    />
                    <DataLayer mapData={mapData} />
                    <Legend mapData={mapData} />
                </MapContainer>
            </main>
        </div>
    );
}

export default App;
