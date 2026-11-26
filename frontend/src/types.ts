export type RouteMode =
  "ordinary" | "step_free_candidate" | "step_free_confirmed";
export type RouteStatus = "candidate_path" | "insufficient_data" | "same_room";

export interface Venue {
  venue_id: string;
  building_code: string;
  room_code_raw: string;
  floor_label: string | null;
  venue_name: string | null;
  display_name: string;
  venue_type: string | null;
  node_id: string | null;
  source_id: string | null;
}

export interface VenueList {
  count: number;
  total: number;
  limit: number;
  offset: number;
  venues: Venue[];
}

export interface Endpoint {
  reference: string;
  resolved: boolean;
  resolution: string | null;
  reason: string | null;
  venue: Venue | null;
}

export interface RouteLeg {
  edge_id: string;
  from_node_id: string;
  from_node_name: string | null;
  to_node_id: string;
  to_node_name: string | null;
  edge_type: string;
  has_steps: string;
  evidence_status: string;
  time_min_seconds: number;
  time_max_seconds: number;
  lift_wait_applied: boolean;
  source_id: string | null;
}

export interface OrdinaryAlternative {
  time_min_seconds: number;
  time_max_seconds: number;
  edge_count: number;
  known_step_legs: number;
  unknown_step_legs: number;
}

export interface RouteResult {
  route_status: RouteStatus;
  mode: RouteMode;
  step_free_status: string;
  reason: string | null;
  message: string;
  from_endpoint: Endpoint;
  to_endpoint: Endpoint;
  candidate_node_ids: string[];
  candidate_node_path: string;
  legs: RouteLeg[];
  model_time_min_seconds: number | null;
  model_time_max_seconds: number | null;
  buffer_seconds: number;
  gap_minutes: number | null;
  gap_seconds: number | null;
  simulation_assessment: string | null;
  time_status: string;
  model_id: string;
  lift_wait_count: number;
  ordinary_alternative: OrdinaryAlternative | null;
  disclaimers: string[];
}
