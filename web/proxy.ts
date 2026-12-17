import { type NextRequest } from "next/server";
import { updateSession } from "@/lib/supabase/proxy";
import { checkPublicPath } from "@/lib/gil/known-paths";

export async function proxy(request: NextRequest) {
  const known = checkPublicPath(request);
  if (known) return known;
  return updateSession(request);
}

export const config = {
  // Every page except static files and images.
  matcher: ["/((?!_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)"],
};
