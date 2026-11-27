import type { RouteMode, RouteResult, Venue, VenueList } from "./types";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function getJson<T>(url: string, signal?: AbortSignal): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, { signal });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError")
      throw error;
    throw new ApiError(0, "无法连接路线服务，请确认后端已启动。");
  }
  if (!response.ok) {
    const message =
      response.status === 503
        ? "路线服务正在加载数据，请稍后重试。"
        : response.status === 422
          ? "输入参数未通过检查，请核对教室和课间时间。"
          : response.status === 404
            ? "该教室未收录在场地目录中。"
            : `请求失败（HTTP ${response.status}），请稍后重试。`;
    throw new ApiError(response.status, message);
  }
  return response.json() as Promise<T>;
}

export async function searchVenues(query: string, signal?: AbortSignal) {
  const venues: Venue[] = [];
  let total = 0;
  do {
    const params = new URLSearchParams({
      q: query,
      limit: "200",
      offset: String(venues.length),
    });
    const page = await getJson<VenueList>(`/api/venues?${params}`, signal);
    total = page.total;
    venues.push(...page.venues);
    if (page.venues.length === 0) break;
  } while (venues.length < total);
  return {
    count: venues.length,
    total,
    limit: venues.length,
    offset: 0,
    venues,
  };
}

export function getVenue(id: string, signal?: AbortSignal) {
  return getJson<Venue>(`/api/venues/${encodeURIComponent(id)}`, signal);
}

export function getRoute(
  from: string,
  to: string,
  mode: RouteMode,
  gapMinutes: number,
  signal?: AbortSignal,
) {
  const params = new URLSearchParams({
    from,
    to,
    mode,
    gap_minutes: String(gapMinutes),
  });
  return getJson<RouteResult>(`/api/route?${params}`, signal);
}
