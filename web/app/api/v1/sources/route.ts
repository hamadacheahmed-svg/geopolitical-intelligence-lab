import { connection } from "next/server";
import { CACHE_HEADERS, errorResponse, readTable } from "@/lib/early-warning";

/** GET /api/v1/sources: the latest status of each data source, including failures. Public and read-only. */
export async function GET() {
  await connection(); // always answer from the live database, never from a build-time copy
  try {
    const [status, catalog] = await Promise.all([
      readTable("ew_source_status", {
        select:
          "source_id,status,started_at,finished_at,source_version,published_at,rows_valid,rows_rejected,duplicates_removed,coverage_start,coverage_end,message",
      }),
      readTable("ew_sources", { select: "id,name,provider,url,licence,access,role,citation" }),
    ]);
    return Response.json({ status, catalog }, { headers: CACHE_HEADERS });
  } catch (e) {
    return errorResponse(e);
  }
}
