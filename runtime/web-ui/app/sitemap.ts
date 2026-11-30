import type { MetadataRoute } from "next";
import { publicEntryPaths, publicSiteOrigin } from "@/lib/public-site";

export default function sitemap(): MetadataRoute.Sitemap {
  if (!publicSiteOrigin) return [];

  return publicEntryPaths.map((path) => ({ url: `${publicSiteOrigin}${path}` }));
}
