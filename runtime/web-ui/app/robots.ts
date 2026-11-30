import type { MetadataRoute } from "next";
import { publicEntryPaths, publicSiteOrigin } from "@/lib/public-site";

export default function robots(): MetadataRoute.Robots {
  if (!publicSiteOrigin) {
    return { rules: { userAgent: "*", disallow: "/" } };
  }

  return {
    rules: {
      userAgent: "*",
      allow: publicEntryPaths.map((path) => path + "$"),
      disallow: "/",
    },
    sitemap: `${publicSiteOrigin}/sitemap.xml`,
  };
}
