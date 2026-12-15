import { CACHE_HEADERS, errorResponse, HORIZONS, ISO3, readTable } from "@/lib/early-warning";

/**
 * GET /api/v1/forecasts?horizon=90&iso3=SDN
 * The latest published forecasts. Public and read-only.
 */
export async function GET(request: Request) {
  const params = new URL(request.url).searchParams;
  const horizon = params.get("horizon") ?? "90";
  const iso3 = params.get("iso3")?.toUpperCase();
  if (!(HORIZONS as readonly string[]).includes(horizon)) {
    return Response.json({ error: `horizon must be one of ${HORIZONS.join(", ")}` }, { status: 400 });
  }
  if (iso3 && !ISO3.test(iso3)) {
    return Response.json({ error: "iso3 must be a three-letter ISO 3166-1 code" }, { status: 400 });
  }
  try {
    const query: Record<string, string> = {
      select:
        "iso3,forecast_date,data_cutoff,horizon_days,window_start,window_end,target_id,probability,p10,p90,uncertainty_method,model_version,model,validation,evaluation_status",
      horizon_days: `eq.${horizon}`,
      order: "probability.desc",
    };
    if (iso3) query.iso3 = `eq.${iso3}`;
    const rows = await readTable("ew_latest_forecasts", query);
    return Response.json(
      {
        kind: "statistical forecast",
        note: "Probabilities from a validated model; see /lab/index.html#early for method and evaluation.",
        count: rows.length,
        forecasts: rows,
      },
      { headers: CACHE_HEADERS },
    );
  } catch (e) {
    return errorResponse(e);
  }
}
