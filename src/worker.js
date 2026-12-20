const CANONICAL_HOST = "aicreatorcalcs.com";
const LEGACY_REDIRECTS = {"/articles/estimating-monthly-token-costs-ai-support-bots-content-pipelines-2026": "/articles/estimating-monthly-ai-token-costs-support-bots-content-pipelines-2026", "/articles/hourly-rate-vs-value-based-retainers-solo-consultants-2026": "/articles/hourly-rate-vs-value-based-retainers-solo-consultants"};

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const isCanonicalHost = url.hostname === CANONICAL_HOST;
    const isWwwHost = url.hostname === `www.${CANONICAL_HOST}`;

    if (url.pathname === "/favicon.ico") {
      url.pathname = "/favicon.svg";
      if (isWwwHost) url.hostname = CANONICAL_HOST;
      return Response.redirect(url.toString(), 301);
    }

    if (isCanonicalHost || isWwwHost) {
      let path = url.pathname;
      if (path.endsWith("/index.html")) {
        path = path.slice(0, -"index.html".length) || "/";
      } else if (path.endsWith(".html")) {
        path = path.slice(0, -".html".length);
      }
      if (Object.prototype.hasOwnProperty.call(LEGACY_REDIRECTS, path)) {
        path = LEGACY_REDIRECTS[path];
      }
      if (isWwwHost || path !== url.pathname) {
        url.protocol = "https:";
        url.hostname = CANONICAL_HOST;
        url.pathname = path;
        return Response.redirect(url.toString(), 301);
      }
    }

    return env.ASSETS.fetch(request);
  },
};
