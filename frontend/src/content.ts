import type { Venue } from "./types";

export function venueLabel(venue: Venue) {
  const location = `${venue.building_code} ${venue.room_code_raw}`;
  return venue.display_name.toUpperCase().startsWith(location.toUpperCase())
    ? venue.display_name
    : `${location} · ${venue.display_name}`;
}

export function splitSourceIds(value: string | null | undefined) {
  return (
    value
      ?.split(";")
      .map((id) => id.trim())
      .filter(Boolean) ?? []
  );
}

export const examples = [
  { id: "C024", from: "VEN-0071", to: "VEN-0072" },
  { id: "C028", from: "VEN-0071", to: "VEN-0071" },
  { id: "C019", from: "VEN-0067", to: "VEN-0105" },
  { id: "C022", from: "VEN-0071", to: "VEN-0026" },
] as const;
