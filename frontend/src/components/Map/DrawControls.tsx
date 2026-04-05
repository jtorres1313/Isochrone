import { useEffect, useRef } from "react";
import { useMap } from "react-map-gl/mapbox";
import MapboxDraw from "@mapbox/mapbox-gl-draw";
import "@mapbox/mapbox-gl-draw/dist/mapbox-gl-draw.css";
import type { HeatmapBounds } from "../../types";

interface Props {
  onBoundsChange: (bounds: HeatmapBounds | null) => void;
}

export function DrawControls({ onBoundsChange }: Props) {
  const { current: map } = useMap();
  const drawRef = useRef<MapboxDraw | null>(null);

  useEffect(() => {
    if (!map) return;
    const mapInstance = map.getMap();

    const draw = new MapboxDraw({
      displayControlsDefault: false,
      controls: { polygon: true, trash: true },
      defaultMode: "simple_select",
    });

    drawRef.current = draw;
    mapInstance.addControl(draw, "top-right");

    function handleCreate() {
      const data = draw.getAll();
      if (!data.features.length) return;
      const bounds = getFeatureBounds(data.features[0]);
      onBoundsChange(bounds);
    }

    function handleDelete() {
      onBoundsChange(null);
    }

    function handleUpdate() {
      const data = draw.getAll();
      if (!data.features.length) {
        onBoundsChange(null);
        return;
      }
      const bounds = getFeatureBounds(data.features[0]);
      onBoundsChange(bounds);
    }

    mapInstance.on("draw.create", handleCreate);
    mapInstance.on("draw.delete", handleDelete);
    mapInstance.on("draw.update", handleUpdate);

    return () => {
      mapInstance.off("draw.create", handleCreate);
      mapInstance.off("draw.delete", handleDelete);
      mapInstance.off("draw.update", handleUpdate);
      if (mapInstance.hasControl(draw)) {
        mapInstance.removeControl(draw);
      }
    };
  }, [map, onBoundsChange]);

  return null;
}

function getFeatureBounds(feature: GeoJSON.Feature): HeatmapBounds {
  const coords = (feature.geometry as GeoJSON.Polygon).coordinates[0];
  const lngs = coords.map((c) => c[0]);
  const lats = coords.map((c) => c[1]);
  return {
    min_lat: Math.min(...lats),
    max_lat: Math.max(...lats),
    min_lng: Math.min(...lngs),
    max_lng: Math.max(...lngs),
  };
}
