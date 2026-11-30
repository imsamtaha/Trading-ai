const privateSiteUrl = "https://atlas-intelligence.imsamtaha-ai.chatgpt.site";

function readPublicSiteOrigin(): string | undefined {
  const value = process.env.ATLAS_PUBLIC_SITE_URL;
  if (!value) return undefined;

  try {
    const url = new URL(value);
    if (url.protocol === "https:" && !url.username && !url.password && url.href === url.origin + "/") {
      return url.origin;
    }
  } catch {
    // Keep indexing disabled when the configured URL is invalid.
  }
}

export const publicSiteOrigin = readPublicSiteOrigin();
export const siteOrigin = publicSiteOrigin ?? privateSiteUrl;
export const publicEntryPaths = ["/login", "/subscribe"];
export const publicEntryRobots = { index: Boolean(publicSiteOrigin), follow: Boolean(publicSiteOrigin) };
