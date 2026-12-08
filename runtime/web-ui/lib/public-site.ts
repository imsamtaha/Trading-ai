const canonicalSiteUrl = "https://justai-atlas.online";

function readPublicSiteOrigin(): string | undefined {
  const value = process.env.ATLAS_PUBLIC_SITE_URL || canonicalSiteUrl + "/";
  try {
    const url = new URL(value);
    if (url.protocol === "https:" && !url.username && !url.password && url.href === url.origin + "/") {
      return url.origin;
    }
  } catch {
    // Invalid canonical URL: keep metadata on the known production origin.
  }
  return canonicalSiteUrl;
}

export const publicSiteOrigin = readPublicSiteOrigin();
export const siteOrigin = publicSiteOrigin;
export const publicEntryPaths = ["/login", "/subscribe"];
export const publicEntryRobots = { index: Boolean(publicSiteOrigin), follow: Boolean(publicSiteOrigin) };
