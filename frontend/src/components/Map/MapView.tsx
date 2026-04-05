import { useCallback, useState } from "react";
import Map, { Marker, NavigationControl } from "react-map-gl/mapbox";
import "mapbox-gl/dist/mapbox-gl.css";

interface ClickedPoint {
  lat: number;
  lng: number;
  satisfies_all?: boolean;
}

interface Props {
  onPointClick: (lat: number, lng: number) => void;
  clickedPoint: ClickedPoint | null;
  loading: boolean;
}

const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_TOKEN ?? "";

export function MapView({ onPointClick, clickedPoint, loading }: Props) {
  const [cursor, setCursor] = useState("crosshair");

  const handleClick = useCallback(
    (event: { lngLat: { lat: number; lng: number } }) => {
      if (loading) return;
      onPointClick(event.lngLat.lat, event.lngLat.lng);
    },
    [onPointClick, loading]
  );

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
      mapboxAccessToken={MAPBOX_TOKEN}
      initialViewState={{
        longitude: -98.5795,
        latitude: 39.8283,
        zoom: 4,
      }}
      style={{ width: "100%", height: "100%" }}
      mapStyle="mapbox://styles/mapbox/outdoors-v12"
      cursor={loading ? "wait" : cursor}
      onClick={handleClick}
      onMouseEnter={() => setCursor("crosshair")}
    >
      <NavigationControl position="top-right" />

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
            {loading ? "..." : clickedPoint.satisfies_all === undefined ? "?" : clickedPoint.satisfies_all ? "✓" : "✗"}
          </div>
        </Marker>
      )}
    </Map>
  );
}
