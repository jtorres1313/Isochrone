import { useCallback, useEffect, useRef } from "react";
import Map, { Layer, Marker, NavigationControl, Source } from "react-map-gl/mapbox";
import "mapbox-gl/dist/mapbox-gl.css";
import { DrawControls } from "./DrawControls";
import type { HeatmapBounds, HeatmapPoint } from "../../types";

interface ClickedPoint {
  lat: number;
  lng: number;
  satisfies_all?: boolean;
}

interface Props {
  onPointClick: (lat: number, lng: number) => void;
  onBoundsChange: (bounds: HeatmapBounds | null) => void;
  clickedPoint: ClickedPoint | null;
  heatmapPoints: HeatmapPoint[];
  loading: boolean;
}

const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_TOKEN ?? "";

// Continental US + Alaska/Hawaii max bounds
const US_MAX_BOUNDS: [[number, number], [number, number]] = [
  [-180, 15],   // SW: far west (Hawaii), south
  [-60, 72],    // NE: east coast, north (Alaska)
];

export function MapView({ onPointClick, onBoundsChange, clickedPoint, heatmapPoints, loading }: Props) {
  const handleClick = useCallback(
    (event: { lngLat: { lat: number; lng: number } }) => {
      if (loading) return;
      onPointClick(event.lngLat.lat, event.lngLat.lng);
    },
    [onPointClick, loading]
  );

  // Build GeoJSON FeatureCollection from heatmap points
  const geojson: GeoJSON.FeatureCollection = {
    type: "FeatureCollection",
    features: heatmapPoints.map((p) => ({
      type: "Feature",
      geometry: { type: "Point", coordinates: [p.lng, p.lat] },
      properties: { score: p.score, passes_all: p.passes_all ? 1 : 0 },
    })),
  };

  if (!MAPBOX_TOKEN) {
    return (
      <div className="map-placeholder">
        <p>Add your Mapbox token to <code>.env</code>:</p>
        <pre>VITE_MAPBOX_TOKEN=pk.your_token_here</pre>
        <p>Get a free token at <strong>mapbox.com</strong></p>
      </div>
    );
  }

  return (
    <Map
      id="main"
      mapboxAccessToken={MAPBOX_TOKEN}
      initialViewState={{ longitude: -98.5795, latitude: 39.8283, zoom: 4 }}
      style={{ width: "100%", height: "100%" }}
      mapStyle="mapbox://styles/mapbox/outdoors-v12"
      maxBounds={US_MAX_BOUNDS}
      minZoom={3}
      cursor={loading ? "wait" : "crosshair"}
      onClick={handleClick}
    >
      <NavigationControl position="top-left" />
      <DrawControls onBoundsChange={onBoundsChange} />

      {heatmapPoints.length > 0 && (
        <Source id="heatmap-data" type="geojson" data={geojson}>
          {/* Heatmap layer — green where score=1, red where score=0 */}
          <Layer
            id="heatmap-layer"
            type="heatmap"
            paint={{
              "heatmap-weight": ["get", "score"],
              "heatmap-intensity": 1.5,
              "heatmap-radius": 40,
              "heatmap-opacity": 0.75,
              "heatmap-color": [
                "interpolate", ["linear"], ["heatmap-density"],
                0,   "rgba(220,38,38,0)",
                0.2, "rgba(220,38,38,0.8)",
                0.5, "rgba(234,179,8,0.9)",
                0.8, "rgba(34,197,94,0.9)",
                1,   "rgba(21,128,61,1)",
              ],
            }}
          />
          {/* Circle layer for exact dots at high zoom */}
          <Layer
            id="heatmap-dots"
            type="circle"
            minzoom={6}
            paint={{
              "circle-radius": 8,
              "circle-color": [
                "interpolate", ["linear"], ["get", "score"],
                0,   "#dc2626",
                0.5, "#eab308",
                1,   "#16a34a",
              ],
              "circle-opacity": 0.85,
              "circle-stroke-width": 1,
              "circle-stroke-color": "#fff",
            }}
          />
        </Source>
      )}

      {clickedPoint && (
        <Marker longitude={clickedPoint.lng} latitude={clickedPoint.lat} anchor="center">
          <div
            className={`map-marker ${
              clickedPoint.satisfies_all === undefined
                ? "pending"
                : clickedPoint.satisfies_all
                ? "pass"
                : "fail"
            }`}
          >
            {loading
              ? "…"
              : clickedPoint.satisfies_all === undefined
              ? "?"
              : clickedPoint.satisfies_all
              ? "✓"
              : "✗"}
          </div>
        </Marker>
      )}
    </Map>
  );
}
