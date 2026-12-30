import datetime
import email.utils
import html
import json
import re
import subprocess
import sys
import textwrap
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "Pillow"])
    from PIL import Image, ImageDraw, ImageFont

DATA_FILE = Path("data/articles.json")
DIST = Path("dist")

GUMROAD_TOOLKIT_URL = "https://rokhjow.gumroad.com/l/qoczje"

GUMROAD_CTA_HTML = f"""
<section class="my-8 rounded-2xl bg-gradient-to-br from-emerald-950/90 via-slate-900 to-slate-950 border border-emerald-500/40 p-6 sm:p-7 shadow-xl">
  <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-5">
    <div class="space-y-2 max-w-2xl">
      <div class="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-emerald-500/15 border border-emerald-400/30 text-emerald-300 text-xs font-extrabold tracking-wide uppercase">
        Excel + PDF Toolkit · One-Time $15
      </div>
      <h3 class="text-xl sm:text-2xl font-black text-white leading-tight">
        2026–2027 Creator Income, Sponsorship &amp; Tax Tracker
      </h3>
      <p class="text-sm text-slate-300 leading-relaxed">
        Stop paying $35–$55/month for accounting software. Track AdSense, brand deals, affiliate payouts, deductible write-offs, and automatic Quarterly Tax Reserves in one clean Excel/Google Sheets workbook + printable 2-page PDF Tax Write-Off Checklist.
      </p>
    </div>
    <div class="flex-shrink-0 flex flex-col items-start md:items-end gap-2">
      <a href="{GUMROAD_TOOLKIT_URL}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center justify-center px-6 py-3.5 rounded-xl bg-emerald-400 hover:bg-emerald-300 text-slate-950 font-black text-sm sm:text-base transition-all shadow-lg shadow-emerald-500/20 whitespace-nowrap">
        Get the Toolkit — $15 →
      </a>
      <span class="text-xs text-slate-400">Instant digital download · Works in Excel &amp; Google Sheets</span>
    </div>
  </div>
</section>
"""

SITE_URL = "https://aicreatorcalcs.com"
ADSENSE_CLIENT = ""  # Fill ca-pub-XXXXXXXXXXXXXXXX after AdSense approval

CANONICAL_HOST = "aicreatorcalcs.com"
LEGACY_REDIRECTS = {'/articles/estimating-monthly-token-costs-ai-support-bots-content-pipelines-2026': '/articles/estimating-monthly-ai-token-costs-support-bots-content-pipelines-2026', '/articles/hourly-rate-vs-value-based-retainers-solo-consultants-2026': '/articles/hourly-rate-vs-value-based-retainers-solo-consultants'}
FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="AC">
  <defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#38BDF8"/><stop offset="1" stop-color="#6366F1"/></linearGradient></defs>
  <rect width="64" height="64" rx="14" fill="url(#g)"/>
  <circle cx="50" cy="14" r="5" fill="#34D399"/>
  <text x="32" y="41" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="24" font-weight="900" fill="#0B0F19">AC</text>
</svg>
"""


def canonical_path(path):
    """Return the extensionless URL path used as this site's canonical form."""
    path = str(path or "/")
    suffix = ""
    for marker in ("?", "#"):
        if marker in path:
            path, tail = path.split(marker, 1)
            suffix = marker + tail
            break
    if path.endswith("/index.html"):
        path = path[:-len("index.html")]
    elif path.endswith(".html"):
        path = path[:-len(".html")]
    return (path or "/") + suffix


def normalize_url(url):
    url = str(url)
    if url.startswith(SITE_URL):
        return SITE_URL + canonical_path(url[len(SITE_URL):] or "/")
    return url


def normalize_html_links(markup):
    """Normalize internal page links without rewriting external .html links."""
    pattern = re.compile(r'(href=)(["\'])((?:' + re.escape(SITE_URL) + r')?/[^"\'<>]*?\.html)((?:[?#][^"\'<>]*)?)\2')
    def repl(match):
        prefix, quote, target, suffix = match.groups()
        if target.startswith(SITE_URL):
            target = normalize_url(target)
        else:
            target = canonical_path(target)
        return f"{prefix}{quote}{target}{suffix or ''}{quote}"
    return pattern.sub(repl, markup)


# --- A5 E-E-A-T minimal set (2026-12-20): editorial byline, dates, sources ---
EDITORIAL_TEAM = "AICreatorCalcs Editorial Team"
PAGE_UPDATED = "2026-12-20"  # date byline/source/methodology links were added to pre-existing guides
# Per-article "updated" in data/articles.json records a later material revision.
# Effective updated date = max(publication, explicit revision, PAGE_UPDATED for
# guides that already existed then) -- never earlier than publication.
BENCHMARK_UPDATED = "2026-12-22"  # date per-benchmark editorial notes were added
# Official/vendor source pages, each verified reachable (HTTP 200) on 2026-12-20.
SOURCE_LINKS = {
    "AI API Costs": [
        ("OpenAI API pricing", "https://openai.com/api/pricing/"),
        ("Anthropic pricing", "https://www.anthropic.com/pricing"),
        ("Google Gemini API pricing", "https://ai.google.dev/gemini-api/docs/pricing"),
    ],
    "YouTube Monetization": [
        ("YouTube Partner Program overview (YouTube Help)", "https://support.google.com/youtube/answer/72851"),
        ("How AdSense payments work (Google AdSense Help)", "https://support.google.com/adsense/answer/180195"),
    ],
    "Sponsorship Pricing": [
        ("YouTube Partner Program overview (YouTube Help)", "https://support.google.com/youtube/answer/72851"),
    ],
    "Creator Taxes": [
        ("IRS: Estimated taxes", "https://www.irs.gov/businesses/small-businesses-self-employed/estimated-taxes"),
        ("IRS: Self-Employed Individuals Tax Center", "https://www.irs.gov/businesses/small-businesses-self-employed/self-employed-individuals-tax-center"),
    ],
    "Creator Finance": [
        ("IRS: Self-Employed Individuals Tax Center", "https://www.irs.gov/businesses/small-businesses-self-employed/self-employed-individuals-tax-center"),
        ("YouTube Partner Program overview (YouTube Help)", "https://support.google.com/youtube/answer/72851"),
    ],
    "Digital Products": [
        ("Lemon Squeezy pricing", "https://www.lemonsqueezy.com/pricing"),
        ("Stripe pricing", "https://stripe.com/pricing"),
    ],
    "Freelance Pricing": [
        ("IRS: Self-Employed Individuals Tax Center", "https://www.irs.gov/businesses/small-businesses-self-employed/self-employed-individuals-tax-center"),
    ],
    "AI Builders": [
        ("Cloudflare Workers pricing", "https://developers.cloudflare.com/workers/platform/pricing/"),
        ("GitHub Actions billing", "https://docs.github.com/en/billing/managing-billing-for-github-actions/about-billing-for-github-actions"),
    ],
    # SaaS Economics / Creator Wealth: no single official source fits; none forced.
}
SLUG_SOURCES = {
    "llc-vs-s-corp-profit-threshold-creator-taxes": [
        ("IRS: S corporations", "https://www.irs.gov/businesses/small-businesses-self-employed/s-corporations"),
        ("IRS: Self-Employed Individuals Tax Center", "https://www.irs.gov/businesses/small-businesses-self-employed/self-employed-individuals-tax-center"),
    ],
}
BENCHMARK_SOURCES = {
    "AI API Costs": SOURCE_LINKS["AI API Costs"],
    "YouTube RPM": SOURCE_LINKS["YouTube Monetization"],
    "Freelance Pricing": SOURCE_LINKS["Freelance Pricing"],
}

def effective_updated(date_str, explicit_updated=""):
    """Real last-updated date for a guide; never before its publication date."""
    candidates = [date_str]
    if explicit_updated:
        candidates.append(str(explicit_updated))
    elif date_str <= PAGE_UPDATED:
        # Guide already existed when byline/sources were added site-wide.
        candidates.append(PAGE_UPDATED)
    valid = [c for c in candidates if re.fullmatch(r"\d{4}-\d{2}-\d{2}", c or "")]
    return max(valid) if valid else date_str

def byline_html(date_str, updated_str=None):
    updated_str = updated_str or effective_updated(date_str)
    return (
        '<p class="text-xs sm:text-sm text-slate-400 mb-5">By '
        f'<span class="font-bold text-slate-200">{EDITORIAL_TEAM}</span> · '
        f'Published <time datetime="{html.escape(date_str)}">{html.escape(date_str)}</time> · '
        f'Page updated <time datetime="{html.escape(updated_str)}">{html.escape(updated_str)}</time> · '
        '<a href="/methodology.html" class="text-sky-400 hover:underline">How we prepare these numbers</a></p>'
    )

def sources_html(links):
    if not links:
        return ('<section class="mt-10 rounded-2xl bg-slate-900 border border-slate-800 p-5">'
                '<h2 class="text-base font-extrabold text-white mb-2">Sources &amp; method</h2>'
                '<p class="text-xs sm:text-sm text-slate-300 leading-relaxed">Figures on this page are worked '
                'examples modelled by the editorial team, not measurements from a single official dataset. '
                'See our <a href="/methodology.html" class="text-sky-400 hover:underline">methodology</a> for '
                'assumptions and limitations.</p></section>')
    items = "".join(
        f'<li><a href="{url}" target="_blank" rel="noopener noreferrer" class="text-sky-400 hover:underline">{html.escape(name)}</a></li>'
        for name, url in links)
    return ('<section class="mt-10 rounded-2xl bg-slate-900 border border-slate-800 p-5">'
            '<h2 class="text-base font-extrabold text-white mb-2">Sources &amp; method</h2>'
            '<p class="text-xs sm:text-sm text-slate-300 leading-relaxed mb-2">Official and vendor pages '
            'readers can use to check the inputs behind this guide (prices and rules change; confirm on the '
            'source page before acting):</p>'
            f'<ul class="list-disc ps-5 text-xs sm:text-sm space-y-1">{items}</ul>'
            '<p class="text-xs sm:text-sm text-slate-300 leading-relaxed mt-2">How benchmarks are modelled: '
            '<a href="/methodology.html" class="text-sky-400 hover:underline">methodology &amp; data sources</a>.</p></section>')

def methodology_body():
    src_items = "".join(
        f'<li><a href="{url}" target="_blank" rel="noopener noreferrer" class="text-sky-400 hover:underline">{html.escape(name)}</a></li>'
        for links in SOURCE_LINKS.values() for name, url in links)
    return f"""<h1 class='text-3xl sm:text-4xl font-black text-white mb-4'>Methodology &amp; Data Sources</h1>
<p class='text-slate-300 leading-relaxed mb-4'>Prepared by the {EDITORIAL_TEAM}. Page updated {PAGE_UPDATED}. AICreatorCalcs is an editor-operated reference site: the byline on our guides names the editorial team rather than an individual author, and we do not claim first-hand earnings data we do not have.</p>
<h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Calculators</h2>
<p class='text-slate-300 leading-relaxed mb-4'>The calculators run entirely in your browser. They apply the inputs you enter (views, RPM, token counts, rates, churn, and similar) to the arithmetic shown on each tool page; nothing is measured from your accounts. Change an input and the result changes with it, which is the point: the tools expose assumptions instead of presenting one supposedly universal figure.</p>
<h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Benchmarks and guides</h2>
<p class='text-slate-300 leading-relaxed mb-4'>Benchmark figures are modelled worked examples built from publicly available platform and vendor information — published API price schedules, platform monetisation rules, payment-processor pricing, and tax guidance — combined with clearly labelled assumptions. They are estimates for planning, not audited statistics and not a promise of income. Where a guide has a directly relevant official source, that source is linked at the foot of the guide; where no single official dataset exists (for example SaaS unit-economics examples), we say so rather than attaching an unrelated citation.</p>
<h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Primary sources we check against</h2>
<ul class='list-disc ps-5 text-slate-300 leading-relaxed mb-4 space-y-1'>{src_items}</ul>
<h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Dates, updates, and corrections</h2>
<p class='text-slate-300 leading-relaxed mb-4'>Each guide shows its original publication date from our editorial records. A separate “page updated” date shows the last material revision of that guide (sourcing and method information was added to guides that already existed on {PAGE_UPDATED}); it is never earlier than the guide’s publication date, and a guide with no later revision shows its publication date. Vendor prices and platform rules change without notice, so confirm current figures on the linked source page before spending money. If you spot a stale price or an arithmetic error, send the page and the current source through the <a class='text-sky-400 hover:underline' href='/contact.html'>contact page</a> and we will correct it.</p>
<h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Limits</h2>
<p class='text-slate-300 leading-relaxed mb-4'>Nothing here is financial, tax, or legal advice. Tax pages summarise general IRS guidance for orientation; your filing position depends on your own facts and jurisdiction.</p>"""


def write_site_infrastructure():
    """Write canonical-host redirects and brand assets into the Pages output."""
    DIST.mkdir(parents=True, exist_ok=True)
    (DIST / "favicon.svg").write_text(FAVICON_SVG, encoding="utf-8")
    redirect_lines = ["/index.html / 301"]
    if CANONICAL_HOST == "yallaplayguide.com":
        redirect_lines.append("/en/index.html /en/ 301")
    for old, new in LEGACY_REDIRECTS.items():
        redirect_lines.append(f"{old} {new} 301")
        redirect_lines.append(f"{old}.html {new} 301")
        stale = DIST / old.lstrip("/")
        for candidate in (stale.with_suffix(".html"), DIST / "pins" / f"{stale.name}.png"):
            if candidate.exists():
                candidate.unlink()
    (DIST / "_redirects").write_text("\n".join(redirect_lines) + "\n", encoding="utf-8")
    worker = """const CANONICAL_HOST = "__CANONICAL_HOST__";
const LEGACY_REDIRECTS = __LEGACY_REDIRECTS__;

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
""".replace("__CANONICAL_HOST__", CANONICAL_HOST).replace(
        "__LEGACY_REDIRECTS__", json.dumps(LEGACY_REDIRECTS)
    )
    worker_dir = DIST.parent / "src"
    worker_dir.mkdir(exist_ok=True)
    (worker_dir / "worker.js").write_text(worker, encoding="utf-8")
    (DIST / ".assetsignore").write_text("_worker.js\n", encoding="utf-8")
    stale_worker = DIST / "_worker.js"
    if stale_worker.exists():
        stale_worker.unlink()


TOOLS = [
    {
        "slug": "youtube-money",
        "badge": "Creator Earnings",
        "title": "YouTube AdSense & RPM Earnings Calculator (2026)",
        "short": "YouTube RPM Calc",
        "desc": "Estimate daily, monthly, and yearly YouTube ad revenue by niche RPM, views, and Shorts vs. long-form split.",
        "pin_cards": [
            ("Finance / Tech RPM", "$14 - $18 / 1K", "Typical Tier-1 US/UK YouTube RPM"),
            ("10,000 Daily Views", "$3,000 - $5,400 / mo", "Estimated long-form AdSense range"),
            ("Shorts vs Long-Form", "100x+ RPM Gap", "Model your exact channel mix free"),
        ],
    },
    {
        "slug": "ai-token-cost",
        "badge": "AI & Developers",
        "title": "AI API Token Cost Calculator (Gemini, GPT & Claude)",
        "short": "AI Token Cost",
        "desc": "Compare monthly and annual LLM API costs across Gemini 3.5 Flash-Lite, Gemini 3.6 Flash, and custom model rates.",
        "pin_cards": [
            ("Flash-Lite Tier", "$0.30 / $2.50", "Per 1M input / output tokens (2026)"),
            ("500 Daily Requests", "< $35 / month", "Estimated automated agent API spend"),
            ("Instant Side-by-Side", "4 Model Tiers", "Avoid surprise monthly AI bills"),
        ],
    },
    {
        "slug": "freelance-rate",
        "badge": "Solo Business",
        "title": "Freelance Hourly & Day Rate Calculator",
        "short": "Freelance Rate",
        "desc": "Calculate your exact hourly rate, day rate, and monthly retainer after taxes, expenses, and non-billable time.",
        "pin_cards": [
            ("$90,000 Net Target", "$112 / hour", "At 25 billable hrs/wk & 30% tax/overhead"),
            ("Recommended Day Rate", "$784 / day", "7-hour client engagement benchmark"),
            ("Stop Undercharging", "Tax + Vacation Built In", "Calculate your real rate in 10 seconds"),
        ],
    },
    {
        "slug": "saas-roi",
        "badge": "SaaS & Indie",
        "title": "SaaS MRR, LTV & Break-Even Calculator",
        "short": "SaaS MRR & LTV",
        "desc": "Model customer lifetime value (LTV), churn impact, and break-even subscriber count for digital products.",
        "pin_cards": [
            ("$29/mo at 5% Churn", "$580 LTV", "Average customer lifetime value"),
            ("Healthy LTV : CAC", "3.0x+ Target", "Check if paid ads are profitable"),
            ("$5,000 MRR Goal", "173 Paid Users", "Model pricing & churn live free"),
        ],
    },
    {
        "slug": "compound-income",
        "badge": "Personal Finance",
        "title": "Creator Wealth & Compound Growth Calculator",
        "short": "Compound Calc",
        "desc": "Project long-term portfolio growth and 4%-rule monthly passive income from reinvesting side-hustle earnings.",
        "pin_cards": [
            ("$500/mo at 8% Return", "$189,500+", "Projected 15-year compounded balance"),
            ("4% Safe Withdrawal", "$632 / month", "Estimated passive monthly income"),
            ("Reinvest Side Income", "Zero Login Needed", "Simulate your freedom timeline free"),
        ],
    },
]


def load_font(size, bold=False):
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _wrap_text_px(draw, text, font, max_w, max_lines):
    words = str(text or "").split()
    if not words:
        return []
    lines = []
    cur = words[0]
    for w in words[1:]:
        test = cur + " " + w
        if draw.textbbox((0, 0), test, font=font)[2] <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) <= max_lines:
        return lines
    kept = lines[:max_lines]
    last = kept[-1]
    while last and draw.textbbox((0, 0), last + "...", font=font)[2] > max_w:
        parts = last.rsplit(" ", 1)
        if len(parts) == 1:
            last = last[:-1]
        else:
            last = parts[0]
    kept[-1] = (last.rstrip(" ,;:-") + "...") if last else "..."
    return kept


def _fit_single_line(draw, text, max_w, start_size, min_size=18, bold=True):
    txt = str(text or "").strip()
    for sz in range(start_size, min_size - 1, -2):
        font = load_font(sz, bold=bold)
        if draw.textbbox((0, 0), txt, font=font)[2] <= max_w:
            return txt, font
    font = load_font(min_size, bold=bold)
    words = txt.split()
    cur = ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textbbox((0, 0), test + "...", font=font)[2] <= max_w:
            cur = test
        else:
            break
    return (cur.rstrip(" ,;:-") + "...") if cur else txt[:24], font


def generate_pin_image(out_path, badge, headline, subline, cards):
    W, H = 1000, 1500
    BG = (244, 247, 255)
    CARD_BG = (255, 255, 255)
    CARD_BORDER = (203, 213, 225)
    PRIMARY = (37, 99, 235)
    PILL_BG = (219, 234, 254)
    PILL_TXT = (29, 78, 216)
    H1_COLOR = (15, 23, 42)
    SUB_COLOR = (71, 85, 105)
    VAL_COLOR = (15, 23, 42)
    NOTE_COLOR = (100, 116, 139)
    CTA_TXT_COLOR = (255, 255, 255)
    PALETTE = [(37, 99, 235), (5, 150, 105), (99, 102, 241)]
    CTA_TEXT = 'Free Calculator -> AICreatorCalcs.com'

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Top accent bar
    draw.rectangle([(0, 0), (W, 20)], fill=PRIMARY)

    # Dynamic auto-sizing brand pill (never overflows border)
    badge_txt, f_pill = _fit_single_line(draw, str(badge).upper(), W - 220, start_size=26, min_size=18, bold=True)
    pb = draw.textbbox((0, 0), badge_txt, font=f_pill)
    pw, ph = pb[2] - pb[0], pb[3] - pb[1]
    pill_w = min(pw + 64, W - 160)
    pill_h = max(ph + 30, 58)
    draw.rounded_rectangle([(80, 68), (80 + pill_w, 68 + pill_h)], radius=pill_h // 2, fill=PILL_BG, outline=PRIMARY, width=3)
    draw.text((80 + (pill_w - pw) // 2, 68 + (pill_h - ph) // 2 - pb[1]), badge_txt, fill=PILL_TXT, font=f_pill)

    # Dynamic word-wrapped headline (auto-scales so full title fits cleanly)
    max_text_w = W - 160
    h1_lines, f_h1, line_h = [], load_font(56, bold=True), 68
    for sz in (62, 56, 50, 44):
        f_try = load_font(sz, bold=True)
        raw_words = _wrap_text_px(draw, headline, f_try, max_text_w, max_lines=10)
        if len(raw_words) <= 3:
            h1_lines, f_h1, line_h = raw_words, f_try, int(sz * 1.24)
            break
    else:
        f_h1 = load_font(44, bold=True)
        h1_lines = _wrap_text_px(draw, headline, f_h1, max_text_w, max_lines=4)
        line_h = 56

    y = 68 + pill_h + 38
    for line in h1_lines:
        draw.text((80, y), line, fill=H1_COLOR, font=f_h1)
        y += line_h

    # Clean word-wrapped subline (max 2 lines)
    f_sub = load_font(30, bold=False)
    y += 14
    for line in _wrap_text_px(draw, subline, f_sub, max_text_w, max_lines=2):
        draw.text((80, y), line, fill=SUB_COLOR, font=f_sub)
        y += 42

    # 3 Clean Data Cards with left accent strip
    cy = max(y + 40, 550)
    card_h = 212
    card_inner_w = W - 240
    for idx, (label, val, note) in enumerate(cards[:3]):
        accent = PALETTE[idx % len(PALETTE)]
        draw.rounded_rectangle([(80, cy), (W - 80, cy + card_h)], radius=26, fill=CARD_BG, outline=CARD_BORDER, width=2)
        draw.rounded_rectangle([(80, cy), (98, cy + card_h)], radius=8, fill=accent)
        lbl_txt, f_lbl = _fit_single_line(draw, label, card_inner_w, start_size=28, min_size=20, bold=True)
        val_txt, f_val = _fit_single_line(draw, val, card_inner_w, start_size=48, min_size=28, bold=True)
        note_txt, f_note = _fit_single_line(draw, note, card_inner_w, start_size=25, min_size=18, bold=False)
        draw.text((126, cy + 26), lbl_txt, fill=accent, font=f_lbl)
        draw.text((126, cy + 74), val_txt, fill=VAL_COLOR, font=f_val)
        draw.text((126, cy + 152), note_txt, fill=NOTE_COLOR, font=f_note)
        cy += card_h + 28

    # Bottom CTA pill (centered)
    draw.rounded_rectangle([(80, H - 170), (W - 80, H - 72)], radius=24, fill=PRIMARY)
    cta_fit, f_cta = _fit_single_line(draw, CTA_TEXT, W - 220, start_size=30, min_size=22, bold=True)
    bbox = draw.textbbox((0, 0), cta_fit, font=f_cta)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((W - tw) // 2, H - 121 - th // 2 - bbox[1]), cta_fit, fill=CTA_TXT_COLOR, font=f_cta)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    return out_path.stat().st_size



def render_page(title, desc, body_html, canonical_path="/", schema_json=None, og_image=None):
    canonical_path = globals()["canonical_path"](canonical_path)
    adsense_tag = (
        f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>'
        if ADSENSE_CLIENT
        else "<!-- AdSense script activates once ADSENSE_CLIENT is set -->"
    )
    og_img_tag = f'<meta property="og:image" content="{og_image}" />' if og_image else ""
    schema_tag = (
        f'<script type="application/ld+json">{json.dumps(schema_json, ensure_ascii=False)}</script>'
        if schema_json
        else ""
    )
    rendered = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
  <title>{html.escape(title)} | AICreatorCalcs</title>
  <meta name="description" content="{html.escape(desc)}" />
  <meta property="og:title" content="{html.escape(title)} | AICreatorCalcs" />
  <meta property="og:description" content="{html.escape(desc)}" />
  <meta property="og:type" content="website" />
  {og_img_tag}
  <link rel="canonical" href="{SITE_URL}{canonical_path}" />
  <link rel="alternate" type="application/rss+xml" title="AICreatorCalcs RSS" href="{SITE_URL}/rss.xml" />
  {adsense_tag}
  {schema_tag}
  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
  <style>
    html, body {{ background-color: #0B0F19; color: #F1F5F9; overflow-x: hidden; }}
    .accent-grad {{ background: linear-gradient(135deg,#38BDF8,#6366F1 55%,#34D399); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
    .glass {{ background: rgba(11,15,25,0.92); backdrop-filter: blur(12px); }}
  </style>
</head>
<body class="font-sans antialiased min-h-screen flex flex-col">
  <header class="sticky top-0 z-30 glass border-b border-slate-800">
    <div class="max-w-5xl mx-auto px-4 h-16 flex items-center justify-between gap-2">
      <a href="/" class="flex items-center gap-2.5">
        <span class="w-8 h-8 rounded-lg bg-gradient-to-br from-sky-400 to-indigo-500 flex items-center justify-center text-slate-950 font-black text-sm">AC</span>
        <span class="leading-tight">
          <span class="block font-black text-white text-sm sm:text-base">AICreatorCalcs</span>
          <span class="block text-[10px] text-sky-400 font-semibold">Free Pro Calculators &amp; Guides</span>
        </span>
      </a>
      <nav class="flex items-center gap-2 sm:gap-4 text-xs font-bold text-slate-300">
        <a href="/tools/youtube-money.html" class="px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700 hover:border-sky-400 text-sky-300">YouTube Calc</a>
        <a href="/tools/ai-token-cost.html" class="px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700 hover:border-emerald-400 text-emerald-300 hidden sm:inline">AI Cost</a>
        <a href="/tools/freelance-rate.html" class="hover:text-white hidden md:inline">Freelance</a>
        <a href="/guides.html" class="px-3 py-1.5 rounded-lg bg-sky-400 text-slate-950 font-extrabold">Guides</a>
        <a href="https://rokhjow.gumroad.com/l/qoczje" target="_blank" rel="noopener noreferrer" class="px-3 py-1.5 rounded-lg bg-emerald-400 hover:bg-emerald-300 text-slate-950 font-extrabold hidden sm:inline">Tax Toolkit ($15)</a>
      </nav>
    </div>
  </header>

  <main class="max-w-5xl mx-auto px-4 py-8 flex-1 w-full">
    {body_html}
  </main>

  <footer class="border-t border-slate-800 bg-slate-950/80 mt-12">
    <div class="max-w-5xl mx-auto px-4 py-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-400">
      <div>© {datetime.date.today().year} AICreatorCalcs.com · Practical Calculators for Creators &amp; Builders</div>
      <div class="flex flex-wrap items-center gap-4 font-semibold">
        <a href="/rss.xml" class="hover:text-sky-400">RSS Feed</a>
        <a href="/guides.html" class="hover:text-sky-400">Guides</a>
        <a href="/methodology.html" class="hover:text-white">Methodology</a>
        <a href="/about.html" class="hover:text-white">About</a>
        <a href="/privacy.html" class="hover:text-white">Privacy Policy</a>
        <a href="/terms.html" class="hover:text-white">Terms</a>
        <a href="/disclaimer.html" class="hover:text-white">Disclosure</a>
        <a href="/contact.html" class="hover:text-white">Contact</a>
      </div>
    </div>
  </footer>
</body>
</html>"""
    return normalize_html_links(rendered)


def youtube_tool_html(heading="h1"):
    body = """
    <section class="max-w-3xl mx-auto">
      <div class="inline-block px-3 py-1 rounded-full bg-sky-500/15 border border-sky-500/30 text-sky-300 text-xs font-bold mb-3">CREATOR REVENUE CALCULATOR</div>
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">YouTube AdSense &amp; RPM Earnings Calculator (2026)</h1>
      <p class="text-sm text-slate-400 mb-6">Estimate your daily, monthly, and annual YouTube ad income based on views, content niche RPM, and audience tier.</p>
      <div class="rounded-2xl bg-slate-900 border border-slate-800 p-5 space-y-5">
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1.5">Daily Views: <span id="yt-v-lbl" class="text-sky-400">10,000</span></label>
            <input id="yt-views" type="range" min="500" max="200000" step="500" value="10000" class="w-full accent-sky-400" />
          </div>
          <div>
            <label class="block text-xs font-bold text-slate-300 mb-1.5">Content Niche (Typical US/Tier-1 RPM)</label>
            <select id="yt-niche" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white">
              <option value="18">Personal Finance &amp; Investing ($18 RPM)</option>
              <option value="14">AI, Software &amp; B2B Tech ($14 RPM)</option>
              <option value="10" selected>Business, Productivity &amp; Career ($10 RPM)</option>
              <option value="5">Education &amp; Documentaries ($5 RPM)</option>
              <option value="2.5">Gaming &amp; Entertainment ($2.50 RPM)</option>
              <option value="0.08">YouTube Shorts ($0.08 RPM)</option>
            </select>
          </div>
        </div>
        <div class="grid grid-cols-3 gap-3 text-center">
          <div class="p-4 rounded-xl bg-slate-950 border border-slate-800"><div class="text-xs text-slate-400">Daily</div><div id="yt-day" class="text-xl sm:text-2xl font-black text-white mt-1">$100</div></div>
          <div class="p-4 rounded-xl bg-slate-950 border border-sky-500/40"><div class="text-xs text-sky-300 font-bold">Monthly</div><div id="yt-mo" class="text-xl sm:text-2xl font-black text-sky-400 mt-1">$3,000</div></div>
          <div class="p-4 rounded-xl bg-slate-950 border border-emerald-500/40"><div class="text-xs text-emerald-300 font-bold">Yearly</div><div id="yt-yr" class="text-xl sm:text-2xl font-black text-emerald-400 mt-1">$36,500</div></div>
        </div>
      </div>
    </section>
    <script>
      function calcYT() {
        const v = Number(document.getElementById('yt-views').value);
        const rpm = Number(document.getElementById('yt-niche').value);
        document.getElementById('yt-v-lbl').textContent = v.toLocaleString();
        const day = (v / 1000) * rpm;
        document.getElementById('yt-day').textContent = '$' + Math.round(day).toLocaleString();
        document.getElementById('yt-mo').textContent = '$' + Math.round(day * 30).toLocaleString();
        document.getElementById('yt-yr').textContent = '$' + Math.round(day * 365).toLocaleString();
      }
      document.getElementById('yt-views').addEventListener('input', calcYT);
      document.getElementById('yt-niche').addEventListener('change', calcYT);
      calcYT();
    </script>"""
    if heading != "h1":
        body = body.replace("<h1 ", f"<{heading} ", 1).replace("</h1>", f"</{heading}>", 1)
    return body


def ai_token_tool_html():
    return """
    <section class="max-w-3xl mx-auto">
      <div class="inline-block px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold mb-3">AI DEVELOPER COST TOOL</div>
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">AI API Token Cost Calculator (2026 Models)</h1>
      <p class="text-sm text-slate-400 mb-4">Calculate monthly and annual LLM API spend based on daily requests and average prompt/output token counts.</p>
      <p class="text-xs sm:text-sm text-amber-300 bg-amber-500/10 border border-amber-500/40 rounded-xl px-4 py-3 mb-6"><strong>Price change:</strong> Gemini 3.6 Flash rises from $0.75 / $3.75 to <strong>$1.50 / $7.50 per 1M input / output tokens on 1 January 2027</strong>. The Monthly column uses the rate in effect today; the Annual column covers the next 12 months and is prorated across the change, so a full year is never costed at the expiring rate.</p>
      <div class="rounded-2xl bg-slate-900 border border-slate-800 p-5 space-y-4">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Daily API Requests</label><input id="ai-req" type="number" min="1" value="500" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Avg Input Tokens</label><input id="ai-in" type="number" min="10" value="1500" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Avg Output Tokens</label><input id="ai-out" type="number" min="10" value="800" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2.5 text-sm text-white" /></div>
        </div>
        <div class="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950">
          <table class="w-full text-xs sm:text-sm">
            <thead class="bg-slate-900 text-sky-400"><tr><th class="p-3 text-left">Model Tier</th><th class="p-3 text-left">In / Out (1M)</th><th class="p-3 text-left">Monthly</th><th class="p-3 text-left">Annual</th></tr></thead>
            <tbody id="ai-tbody" class="divide-y divide-slate-800"></tbody>
          </table>
        </div>
      </div>
    </section>
    <script>
      // [name, input $/1M, output $/1M, future input, future output, effective date]
      const MODELS = [['Gemini 3.5 Flash-Lite', 0.30, 2.50], ['Gemini 3.6 Flash', 0.75, 3.75, 1.50, 7.50, '2027-01-01'], ['Frontier Flagship Tier', 2.00, 10.00], ['Heavy Reasoning Tier', 3.00, 15.00]];
      function calcAI() {
        const req = Math.max(0, Number(document.getElementById('ai-req').value) || 0);
        const inp = Math.max(0, Number(document.getElementById('ai-in').value) || 0);
        const out = Math.max(0, Number(document.getElementById('ai-out').value) || 0);
        const dayIn = (req * inp) / 1e6, dayOut = (req * out) / 1e6;  // 1M-token units per day
        const now = new Date();
        document.getElementById('ai-tbody').innerHTML = MODELS.map(([name, pi, po, fpi, fpo, eff]) => {
          const daily = (i, o) => dayIn * i + dayOut * o;
          let mo, annual, priceCell;
          if (eff) {
            const effDate = new Date(eff + 'T00:00:00');
            const horizonDays = 360;  // 12 months x 30 days, matching the Monthly column
            const oldDays = Math.min(horizonDays, Math.max(0, (effDate - now) / 86400000));
            mo = daily(now >= effDate ? fpi : pi, now >= effDate ? fpo : po) * 30;
            annual = daily(pi, po) * oldDays + daily(fpi, fpo) * (horizonDays - oldDays);
            priceCell = `$${pi.toFixed(2)} / $${po.toFixed(2)} &rarr; <span class="text-amber-300 font-bold">$${fpi.toFixed(2)} / $${fpo.toFixed(2)} from 1 Jan 2027</span>`;
          } else {
            mo = daily(pi, po) * 30;
            annual = mo * 12;
            priceCell = `$${pi.toFixed(2)} / $${po.toFixed(2)}`;
          }
          return `<tr><td class="p-3 font-bold text-white">${name}</td><td class="p-3 text-slate-400">${priceCell}</td><td class="p-3 text-emerald-400 font-bold">$${mo.toFixed(2)}</td><td class="p-3 text-sky-300 font-bold">$${annual.toFixed(2)}</td></tr>`;
        }).join('');
      }
      ['ai-req','ai-in','ai-out'].forEach(id => document.getElementById(id).addEventListener('input', calcAI));
      calcAI();
    </script>"""


def freelance_tool_html():
    return """
    <section class="max-w-3xl mx-auto">
      <div class="inline-block px-3 py-1 rounded-full bg-indigo-500/15 border border-indigo-500/30 text-indigo-300 text-xs font-bold mb-3">SOLO BUSINESS PRICING</div>
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">Freelance Hourly &amp; Day Rate Calculator</h1>
      <p class="text-sm text-slate-400 mb-6">Convert your target annual take-home income into an accurate hourly rate and day rate after taxes and non-billable hours.</p>
      <div class="rounded-2xl bg-slate-900 border border-slate-800 p-5 space-y-4">
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Target Net ($/yr)</label><input id="fl-inc" type="number" value="90000" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Billable Hrs/Wk</label><input id="fl-hrs" type="number" value="25" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Work Weeks/Yr</label><input id="fl-wks" type="number" value="46" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Tax + Overhead %</label><input id="fl-tax" type="number" value="30" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
        </div>
        <div class="grid grid-cols-3 gap-3 text-center">
          <div class="p-4 rounded-xl bg-slate-950 border border-sky-500/40"><div class="text-xs text-sky-300 font-bold">Hourly Rate</div><div id="fl-hr" class="text-2xl font-black text-sky-400 mt-1">$112</div></div>
          <div class="p-4 rounded-xl bg-slate-950 border border-emerald-500/40"><div class="text-xs text-emerald-300 font-bold">Day Rate (7h)</div><div id="fl-day" class="text-2xl font-black text-emerald-400 mt-1">$784</div></div>
          <div class="p-4 rounded-xl bg-slate-950 border border-slate-800"><div class="text-xs text-slate-400">Gross Needed</div><div id="fl-gross" class="text-2xl font-black text-white mt-1">$128,571</div></div>
        </div>
      </div>
    </section>
    <script>
      function calcFL() {
        const inc = Math.max(0, Number(document.getElementById('fl-inc').value) || 0);
        const hrs = Math.max(1, Number(document.getElementById('fl-hrs').value) || 1);
        const wks = Math.max(1, Number(document.getElementById('fl-wks').value) || 1);
        const tax = Math.min(80, Math.max(0, Number(document.getElementById('fl-tax').value) || 0)) / 100;
        const gross = inc / (1 - tax), hourly = gross / (hrs * wks);
        document.getElementById('fl-hr').textContent = '$' + Math.ceil(hourly).toLocaleString();
        document.getElementById('fl-day').textContent = '$' + Math.ceil(hourly * 7).toLocaleString();
        document.getElementById('fl-gross').textContent = '$' + Math.round(gross).toLocaleString();
      }
      ['fl-inc','fl-hrs','fl-wks','fl-tax'].forEach(id => document.getElementById(id).addEventListener('input', calcFL));
      calcFL();
    </script>"""


def saas_tool_html():
    return """
    <section class="max-w-3xl mx-auto">
      <div class="inline-block px-3 py-1 rounded-full bg-sky-500/15 border border-sky-500/30 text-sky-300 text-xs font-bold mb-3">SAAS &amp; INDIE HACKER TOOL</div>
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">SaaS MRR, LTV &amp; Break-Even Calculator</h1>
      <p class="text-sm text-slate-400 mb-6">Model subscription unit economics: customer lifetime value (LTV), LTV:CAC ratio, and paid users needed.</p>
      <div class="rounded-2xl bg-slate-900 border border-slate-800 p-5 space-y-4">
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Price ($/mo)</label><input id="sa-p" type="number" value="29" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Monthly Churn %</label><input id="sa-ch" type="number" step="0.5" value="5" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">CAC ($)</label><input id="sa-cac" type="number" value="120" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Goal MRR ($)</label><input id="sa-goal" type="number" value="5000" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
        </div>
        <div class="grid grid-cols-3 gap-3 text-center">
          <div class="p-4 rounded-xl bg-slate-950 border border-emerald-500/40"><div class="text-xs text-emerald-300 font-bold">Customer LTV</div><div id="sa-ltv" class="text-2xl font-black text-emerald-400 mt-1">$580</div></div>
          <div class="p-4 rounded-xl bg-slate-950 border border-sky-500/40"><div class="text-xs text-sky-300 font-bold">LTV : CAC</div><div id="sa-ratio" class="text-2xl font-black text-sky-400 mt-1">4.8x</div></div>
          <div class="p-4 rounded-xl bg-slate-950 border border-slate-800"><div class="text-xs text-slate-400">Paid Users Needed</div><div id="sa-users" class="text-2xl font-black text-white mt-1">173</div></div>
        </div>
      </div>
    </section>
    <script>
      function calcSA() {
        const p = Math.max(1, Number(document.getElementById('sa-p').value) || 1);
        const ch = Math.max(0.1, Number(document.getElementById('sa-ch').value) || 0.1) / 100;
        const cac = Math.max(1, Number(document.getElementById('sa-cac').value) || 1);
        const goal = Math.max(0, Number(document.getElementById('sa-goal').value) || 0);
        const ltv = p / ch;
        document.getElementById('sa-ltv').textContent = '$' + Math.round(ltv).toLocaleString();
        document.getElementById('sa-ratio').textContent = (ltv / cac).toFixed(1) + 'x';
        document.getElementById('sa-users').textContent = Math.ceil(goal / p).toLocaleString();
      }
      ['sa-p','sa-ch','sa-cac','sa-goal'].forEach(id => document.getElementById(id).addEventListener('input', calcSA));
      calcSA();
    </script>"""


def compound_tool_html():
    return """
    <section class="max-w-3xl mx-auto">
      <div class="inline-block px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold mb-3">PASSIVE INCOME PLANNER</div>
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">Creator Wealth &amp; Compound Growth Calculator</h1>
      <p class="text-sm text-slate-400 mb-6">Project long-term portfolio growth and 4%-rule monthly passive income from reinvesting side-hustle profits.</p>
      <div class="rounded-2xl bg-slate-900 border border-slate-800 p-5 space-y-4">
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Starting ($)</label><input id="cp-init" type="number" value="5000" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Monthly Add ($)</label><input id="cp-mo" type="number" value="500" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Annual Return %</label><input id="cp-r" type="number" step="0.5" value="8" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
          <div><label class="block text-xs font-bold text-slate-300 mb-1">Years</label><input id="cp-y" type="number" value="15" class="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white" /></div>
        </div>
        <div class="grid grid-cols-3 gap-3 text-center">
          <div class="p-4 rounded-xl bg-slate-950 border border-emerald-500/40"><div class="text-xs text-emerald-300 font-bold">Future Balance</div><div id="cp-bal" class="text-xl sm:text-2xl font-black text-emerald-400 mt-1">$189,538</div></div>
          <div class="p-4 rounded-xl bg-slate-950 border border-sky-500/40"><div class="text-xs text-sky-300 font-bold">Total Profit</div><div id="cp-prof" class="text-xl sm:text-2xl font-black text-sky-400 mt-1">$94,538</div></div>
          <div class="p-4 rounded-xl bg-slate-950 border border-slate-800"><div class="text-xs text-slate-400">4% Rule / Mo</div><div id="cp-pass" class="text-xl sm:text-2xl font-black text-white mt-1">$632</div></div>
        </div>
      </div>
    </section>
    <script>
      function calcCP() {
        const init = Math.max(0, Number(document.getElementById('cp-init').value) || 0);
        const mo = Math.max(0, Number(document.getElementById('cp-mo').value) || 0);
        const r = Math.max(0, Number(document.getElementById('cp-r').value) || 0) / 100 / 12;
        const n = Math.max(1, Number(document.getElementById('cp-y').value) || 1) * 12;
        const bal = r > 0 ? init * Math.pow(1 + r, n) + mo * ((Math.pow(1 + r, n) - 1) / r) : init + mo * n;
        const contrib = init + mo * n;
        document.getElementById('cp-bal').textContent = '$' + Math.round(bal).toLocaleString();
        document.getElementById('cp-prof').textContent = '$' + Math.round(bal - contrib).toLocaleString();
        document.getElementById('cp-pass').textContent = '$' + Math.round((bal * 0.04) / 12).toLocaleString();
      }
      ['cp-init','cp-mo','cp-r','cp-y'].forEach(id => document.getElementById(id).addEventListener('input', calcCP));
      calcCP();
    </script>"""


def build_rss(items):
    items = [{**it, "link": normalize_url(it["link"])} for it in items]
    now_rfc = email.utils.format_datetime(datetime.datetime.now(datetime.timezone.utc))
    item_xml = [
        f"    <item>\n"
        f"      <title>{html.escape(it['title'])}</title>\n"
        f"      <link>{it['link']}</link>\n"
        f"      <guid isPermaLink=\"true\">{it['link']}</guid>\n"
        f"      <pubDate>{it['pubDate']}</pubDate>\n"
        f"      <description>{html.escape(it['desc'])}</description>\n"
        f"      <enclosure url=\"{it['img_url']}\" length=\"{it['img_len']}\" type=\"image/png\" />\n"
        f"      <media:content url=\"{it['img_url']}\" medium=\"image\" type=\"image/png\" width=\"1000\" height=\"1500\" />\n"
        f"    </item>"
        for it in items
    ]
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">\n'
        "  <channel>\n"
        "    <title>AICreatorCalcs — Free AI, Creator &amp; Freelance Calculators</title>\n"
        f"    <link>{SITE_URL}/</link>\n"
        "    <description>Interactive YouTube RPM, AI API token cost, freelance rate, and SaaS unit economics calculators.</description>\n"
        f"    <lastBuildDate>{now_rfc}</lastBuildDate>\n"
        + "\n".join(item_xml)
        + "\n  </channel>\n</rss>\n"
    )



BENCHMARK_PAGES = [
    {
        "slug": "youtube-10k-views-earnings",
        "cluster": "YouTube RPM",
        "title": "How Much Does YouTube Pay for 10,000 Views? (2026 RPM Breakdown)",
        "desc": "Realistic 2026 YouTube AdSense payout for 10,000 long-form views across Finance, Tech, Gaming, and Entertainment niches.",
        "tool_slug": "youtube-money",
        "tool_name": "YouTube Money & RPM Calculator",
        "cards": [("Low Niche (Gaming)", "$15-$35"), ("Mid Niche (Tech/Edu)", "$45-$90"), ("High Niche (Finance)", "$120-$220")],
        "rows": [
            ("Personal Finance & Investing", "$12.00 – $22.00", "$120 – $220", "High US/UK advertiser bids"),
            ("AI, SaaS & Software Tutorials", "$8.00 – $15.00", "$80 – $150", "B2B software demand"),
            ("General Tech & Productivity", "$4.50 – $9.00", "$45 – $90", "Broad tier-1 audience"),
            ("Gaming & Entertainment", "$1.50 – $3.50", "$15 – $35", "Younger global demographics"),
        ],
        "cols": ("Content Niche", "Typical 2026 RPM", "Est. 10K Views Payout", "Primary Driver"),
        "takeaway": "10,000 views alone rarely replaces a paycheck via AdSense, but in high-intent niches like Finance or AI software, 10K targeted views can easily generate $150–$600+ when paired with a $15 digital template or affiliate link.",
        "faq_q": "Does YouTube pay for 10,000 views if my channel is not monetized yet?",
        "faq_a": "No. You must join the YouTube Partner Program (1,000 subscribers and 4,000 public watch hours in 12 months, or 10M valid Shorts views in 90 days) before AdSense revenue begins."
    },
    {
        "slug": "youtube-100k-views-earnings",
        "cluster": "YouTube RPM",
        "title": "How Much Does YouTube Pay for 100,000 Views in 2026?",
        "desc": "See how much 100,000 YouTube views earn in 2026 by audience geography (US, UK, Canada, India) and video length.",
        "tool_slug": "youtube-money",
        "tool_name": "YouTube Money & RPM Calculator",
        "cards": [("US/UK Finance 100K", "$1.2K-$2.2K"), ("US Tech/AI 100K", "$800-$1.5K"), ("Global Gaming 100K", "$150-$350")],
        "rows": [
            ("United States / Australia", "$8.00 – $20.00", "$800 – $2,000", "Highest ad auction density"),
            ("United Kingdom / Canada", "$6.00 – $14.00", "$600 – $1,400", "Strong English tier-1 RPM"),
            ("Western Europe (DE/FR/NL)", "$4.00 – $9.00", "$400 – $900", "Solid commercial CPM"),
            ("Developing Markets (Global Mix)", "$0.60 – $2.00", "$60 – $200", "Volume-driven monetization"),
        ],
        "cols": ("Primary Audience Region", "Typical RPM Range", "Est. 100K Views Payout", "Monetization Note"),
        "takeaway": "Geography changes YouTube AdSense payouts by up to 10x. Videos over 8 minutes unlock mid-roll ads, typically lifting RPM by 25%–45% compared to 4-minute uploads.",
        "faq_q": "How much tax should I set aside on $1,500 of YouTube income?",
        "faq_a": "For US solo creators (1099 self-employed), setting aside 25%–30% of net profit ($375–$450 on $1,500 profit) covers self-employment and estimated income taxes."
    },
    {
        "slug": "youtube-1m-views-earnings",
        "cluster": "YouTube RPM",
        "title": "How Much Does YouTube Pay for 1 Million Views in 2026?",
        "desc": "Complete 2026 breakdown of 1,000,000 YouTube views earnings: Long-form AdSense vs Shorts vs Brand Sponsorships.",
        "tool_slug": "youtube-money",
        "tool_name": "YouTube Money & RPM Calculator",
        "cards": [("Long-Form Average", "$3.5K-$8K"), ("High-RPM Finance", "$12K-$22K"), ("YouTube Shorts 1M", "$40-$120")],
        "rows": [
            ("Long-Form Finance / Business", "$12.00 – $22.00", "$12,000 – $22,000", "Top-tier AdSense + sponsors"),
            ("Long-Form Tech / Tutorials", "$6.00 – $12.00", "$6,000 – $12,000", "High search intent"),
            ("Long-Form Lifestyle / Vlogs", "$2.50 – $5.00", "$2,500 – $5,000", "Broad consumer ads"),
            ("YouTube Shorts (Vertical)", "$0.04 – $0.12", "$40 – $120", "Pooled Shorts feed revenue"),
        ],
        "cols": ("Format & Niche", "2026 RPM", "1M Views AdSense", "Notes"),
        "takeaway": "A single 1M-view long-form video in Finance or AI can fund an entire quarter of creator expenses—just remember YouTube does not withhold US taxes, so reserve your quarterly tax share immediately.",
        "faq_q": "Why does YouTube take 45% of ad revenue?",
        "faq_a": "For long-form watch-page ads, creators receive 55% of net ad revenue while YouTube keeps 45%. Your displayed RPM already reflects your 55% share."
    },
    {
        "slug": "youtube-shorts-1m-views-pay",
        "cluster": "YouTube RPM",
        "title": "YouTube Shorts 1 Million Views Payout: Real 2026 RPM Benchmarks",
        "desc": "Why 1M YouTube Shorts views pay $40–$120 in AdSense and how creators monetize Shorts traffic through funnels.",
        "tool_slug": "youtube-money",
        "tool_name": "YouTube Money & RPM Calculator",
        "cards": [("US Shorts RPM", "$0.08-$0.14"), ("Global Shorts RPM", "$0.03-$0.06"), ("1M Views Typical", "$50-$110")],
        "rows": [
            ("US / UK / CA Majority", "$0.08 – $0.14", "$80 – $140", "Highest Shorts pool share"),
            ("Mixed English Global", "$0.04 – $0.08", "$40 – $80", "Typical international channel"),
            ("Emerging Markets Heavy", "$0.01 – $0.03", "$10 – $30", "Low advertiser CPM"),
            ("Shorts + Digital Product Link", "0.01% conv.", "$1,500 (at $15)", "Direct product beats ad pool"),
        ],
        "cols": ("Traffic Profile", "Shorts RPM", "1M Views Revenue", "Strategy"),
        "takeaway": "Treat YouTube Shorts as free top-of-funnel discovery, not an AdSense engine. Converting even 0.05% of 1M Shorts viewers into a $15 toolkit yields $7,500—over 60x the Shorts ad payout.",
        "faq_q": "Why is Shorts RPM so much lower than long-form RPM?",
        "faq_a": "Ads appear between Shorts rather than on every video, and the shared Creator Pool allocates 45% to creators after music licensing deductions."
    },
    {
        "slug": "youtube-finance-vs-gaming-rpm",
        "cluster": "YouTube RPM",
        "title": "YouTube Finance vs Gaming vs Tech RPM: Which Niche Pays 6x More?",
        "desc": "Side-by-side 2026 RPM comparison showing how many monthly views you need to hit $3,000/month in each niche.",
        "tool_slug": "youtube-money",
        "tool_name": "YouTube Money & RPM Calculator",
        "cards": [("Finance $3K/mo", "~200K views"), ("AI/SaaS $3K/mo", "~300K views"), ("Gaming $3K/mo", "~1.2M views")],
        "rows": [
            ("Personal Finance / Taxes", "$15.00 avg", "200,000 views", "Credit cards, brokers, tax apps"),
            ("AI Tools & B2B Software", "$10.00 avg", "300,000 views", "SaaS trials & cloud credits"),
            ("Real Estate & Relocation", "$9.00 avg", "333,000 views", "Mortgages, FX, insurance"),
            ("Mobile Gaming & Esports", "$2.50 avg", "1,200,000 views", "High volume, lower CPM"),
        ],
        "cols": ("Niche Category", "Avg 2026 RPM", "Views for $3,000/mo", "Main Advertisers"),
        "takeaway": "Choosing a high-RPM niche reduces the traffic required to hit full-time income by 5x–6x, making solo content businesses far more sustainable.",
        "faq_q": "Can a gaming channel still make good money?",
        "faq_a": "Yes—gaming channels compensate for lower RPM with much higher view ceilings, live stream memberships, and gaming gear or ping-booster affiliate commissions."
    },
    {
        "slug": "gemini-3-5-flash-lite-pricing",
        "cluster": "AI API Costs",
        "title": "Gemini 3.5 Flash-Lite API Cost Calculator & Monthly Token Budget (2026)",
        "desc": "Calculate exact monthly API bills for Gemini 3.5 Flash-Lite ($0.30/1M input, $2.50/1M output) across real production workloads.",
        "tool_slug": "ai-token-cost",
        "tool_name": "AI API Token Cost Calculator",
        "cards": [("Input / 1M Tokens", "$0.30"), ("Output / 1M Tokens", "$2.50"), ("1,000 Articles Est.", "~$5.60 total")],
        "rows": [
            ("100 Daily SEO Articles (1K in / 2K out)", "100K / 200K tokens", "$0.53 / day", "$15.90 / month"),
            ("10,000 Support Replies (1.5K in / 400 out)", "15M / 4M tokens", "$14.50 / batch", "Great for SMB bots"),
            ("1,000 Document Summaries (5K in / 500 out)", "5M / 500K tokens", "$2.75 / batch", "Ultra-low batch cost"),
            ("Solo Site (1 Article/Day)", "30K / 60K monthly", "$0.16 / month", "Fits inside free tier"),
        ],
        "cols": ("Workload Scenario", "Token Volume", "Estimated Cost", "Notes"),
        "takeaway": "At $0.30 input and $2.50 output per million tokens, lightweight 2026 models let indie developers run automated publishing pipelines for pennies per month.",
        "faq_q": "How many English words equal 1,000 tokens?",
        "faq_a": "Roughly 750 English words equal 1,000 tokens. JSON formatting and system instructions add extra input tokens."
    },
    {
        "slug": "ai-chatbot-100k-messages-cost",
        "cluster": "AI API Costs",
        "title": "How Much Does 100,000 AI Chatbot Messages Cost per Month? (2026)",
        "desc": "Compare monthly LLM API spend for 100,000 customer support messages across lightweight, mid-tier, and flagship models.",
        "tool_slug": "ai-token-cost",
        "tool_name": "AI API Token Cost Calculator",
        "cards": [("Lightweight Tier", "$115-$160/mo"), ("Mid-Tier Model", "$330-$600/mo"), ("Flagship Tier", "$900-$2.5K/mo")],
        "rows": [
            ("Flash-Lite Class ($0.30 in / $2.50 out)", "150M in / 30M out", "$120 / month", "Best for FAQ & routing"),
            ("Standard Mid-Tier ($1.25 in / $5.00 out)", "150M in / 30M out", "$337 / month", "Balanced quality/cost"),
            ("Flagship Reasoning ($3.00 in / $15.00 out)", "150M in / 30M out", "$900 / month", "Complex multi-step tasks"),
            ("Hybrid Router (85% Lite + 15% Flagship)", "150M in / 30M out", "$237 / month", "Best margin strategy"),
        ],
        "cols": ("Model Architecture", "Monthly Tokens (1.5K in / 300 out)", "Monthly API Bill", "Recommendation"),
        "takeaway": "Routing 85% of routine messages to a Flash-Lite tier and escalating only 15% to a flagship model cuts AI SaaS COGS by over 70% without hurting user satisfaction.",
        "faq_q": "Why do multi-turn chat histories inflate token bills?",
        "faq_a": "Every new user turn resends the previous conversation history as input tokens unless you summarize older turns or enable prompt caching."
    },
    {
        "slug": "llm-api-cost-1m-tokens-compared",
        "cluster": "AI API Costs",
        "title": "1 Million Tokens Cost Comparison: Budget vs Flagship AI Models (2026)",
        "desc": "Understand the true blended cost of 1M input + 1M output tokens across modern LLM tiers so your SaaS stays profitable.",
        "tool_slug": "ai-token-cost",
        "tool_name": "AI API Token Cost Calculator",
        "cards": [("Output vs Input", "4x-8x pricier"), ("Budget Blended", "$1.40-$2.80"), ("Flagship Blended", "$15-$30+")],
        "rows": [
            ("Ultra-Light Extraction / Classification", "$0.10 – $0.30", "$0.40 – $2.50", "High-volume pipelines"),
            ("General Production Chat", "$0.50 – $1.50", "$2.00 – $6.00", "Customer-facing apps"),
            ("Deep Coding & Architecture", "$3.00 – $5.00", "$15.00 – $25.00", "Developer workflows"),
            ("Long-Context Research", "$2.50 – $10.00", "$10.00 – $30.00", "Heavy PDF/repo analysis"),
        ],
        "cols": ("Model Tier", "Input / 1M Tokens", "Output / 1M Tokens", "Best Use Case"),
        "takeaway": "Output tokens cost 4x to 8x more than input tokens on almost every provider. Enforcing concise structured JSON schemas is the fastest way to slash monthly API bills.",
        "faq_q": "Should I track AI API bills as a business tax deduction?",
        "faq_a": "Yes—API usage fees, cloud hosting, and developer software subscriptions are standard deductible business expenses for solo builders and creators."
    },
    {
        "slug": "ai-content-pipeline-monthly-cost",
        "cluster": "AI API Costs",
        "title": "Automated AI Content Site API Cost: 30 vs 300 Articles per Month",
        "desc": "Real infrastructure and token cost math for running an automated static site on GitHub Actions + Cloudflare Workers.",
        "tool_slug": "ai-token-cost",
        "tool_name": "AI API Token Cost Calculator",
        "cards": [("GitHub + Cloudflare", "$0 / month"), (".com Domain Cost", "~$0.93 / mo"), ("30 Articles API", "<$0.25 / mo")],
        "rows": [
            ("1 Article / Day (30/mo)", "45K in / 75K out", "$0.20 / month", "Fits free tier easily"),
            ("3 Sites x 1/Day (90/mo)", "135K in / 225K out", "$0.60 / month", "Under $1/mo total"),
            ("10 Articles / Day (300/mo)", "450K in / 750K out", "$2.01 / month", "High-scale niche network"),
            ("Static Hosting + CDN", "Cloudflare Workers", "$0.00 / month", "100K req/day free tier"),
        ],
        "cols": ("Publishing Cadence", "Monthly Tokens", "API Cost (Flash-Lite)", "Hosting Note"),
        "takeaway": "A 3-site automated static portfolio costs roughly $34/year in domain renewals and under $1/month in API usage—meaning just 3 sales of a $15 digital toolkit covers an entire year of overhead.",
        "faq_q": "Do I need a paid VPS server to run daily publishing scripts?",
        "faq_a": "No. GitHub Actions provides free scheduled cron minutes for public repositories, and Cloudflare Workers serves static HTML assets globally at zero monthly cost."
    },
    {
        "slug": "prompt-caching-savings-breakdown",
        "cluster": "AI API Costs",
        "title": "How Much Does Prompt Caching Save on High-Volume AI Workflows?",
        "desc": "See how 50%–75% cached input discounts reduce monthly costs for system prompts, RAG documents, and coding assistants.",
        "tool_slug": "ai-token-cost",
        "tool_name": "AI API Token Cost Calculator",
        "cards": [("Cache Discount", "50%-75% off"), ("Break-Even Hits", "2-3 calls"), ("Best Candidate", "Shared docs")],
        "rows": [
            ("10K System Prompt (1,000 calls/day)", "300M input/mo", "$90 -> $25 / mo", "72% input savings"),
            ("50K Knowledge Base RAG (500 calls/day)", "750M input/mo", "$225 -> $62 / mo", "Major SaaS margin boost"),
            ("Short 200-Token Prompts", "6M input/mo", "Minimal impact", "Below cache min size"),
            ("One-Off Batch Scripts", "Varies", "No repeat hits", "Use Batch API instead"),
        ],
        "cols": ("Workflow Pattern", "Monthly Input Tokens", "Uncached vs Cached", "Verdict"),
        "takeaway": "Prompt caching pays off dramatically whenever the same large instructions or reference files are reused across hundreds of user queries within the cache TTL window.",
        "faq_q": "Does prompt caching reduce output token costs?",
        "faq_a": "No—caching discounts apply only to repeated input prefix tokens. Output tokens are still billed at standard rates."
    },
    {
        "slug": "freelance-rate-for-100k-income",
        "cluster": "Freelance Pricing",
        "title": "What Hourly Rate Do You Need to Make $100,000/Year Freelancing?",
        "desc": "Stop dividing $100K by 2,000 hours. Account for non-billable time, vacation, business expenses, and 1099 self-employment tax.",
        "tool_slug": "freelance-rate",
        "tool_name": "Freelance Hourly Rate Calculator",
        "cards": [("Naive $50/hr Net", "~$58K/yr"), ("True $100K Net Rate", "$105-$125/hr"), ("Billable Hours/Yr", "1,100-1,300")],
        "rows": [
            ("Naive Math ($100K / 2,000 hrs)", "$50 / hr", "$100,000 gross", "~$58K after tax & gaps"),
            ("65% Billable (1,250 hrs) — Gross Target", "$80 / hr", "$100,000 gross", "~$65K net take-home"),
            ("True $100K Pre-Tax Profit (+$12K costs)", "$90 / hr", "$112,500 gross", "Covers software/health"),
            ("True $100K After-Tax Take-Home (30% tax)", "$124 / hr", "$155,000 gross", "Matches $130K W-2 job"),
        ],
        "cols": ("Pricing Model", "Required Hourly Rate", "Annual Gross Revenue", "Net Reality"),
        "takeaway": "Most solo freelancers can only bill 22–26 hours per week after sales, admin, and invoicing. Pricing at $50/hr leaves you far below a $100K corporate salary.",
        "faq_q": "Why can't freelancers bill 40 hours every week?",
        "faq_a": "Client outreach, proposals, bookkeeping, revisions, sick days, and unpaid holidays typically consume 30%–40% of a solo consultant's workweek."
    },
    {
        "slug": "freelance-rate-for-150k-income",
        "cluster": "Freelance Pricing",
        "title": "Freelance Hourly Rate Needed for $150,000 Net Income (2026 Tax Math)",
        "desc": "Exact billable hours, overhead, and quarterly tax reserve math to clear $150K as an independent consultant or developer.",
        "tool_slug": "freelance-rate",
        "tool_name": "Freelance Hourly Rate Calculator",
        "cards": [("Target Gross Rev", "$215K-$235K"), ("Hourly (1,250 hrs)", "$175-$190/hr"), ("Best Structure", "Retainers")],
        "rows": [
            ("1,000 Billable Hours / Year", "$225 / hr", "$225,000 gross", "High-leverage specialist"),
            ("1,250 Billable Hours / Year", "$180 / hr", "$225,000 gross", "Sustainable solo cap"),
            ("1,500 Billable Hours / Year", "$150 / hr", "$225,000 gross", "High burnout risk"),
            ("4 Retainer Clients @ $4,700/mo", "Value-based", "$225,600 gross", "Predictable cash flow"),
        ],
        "cols": ("Capacity Scenario", "Rate Needed", "Annual Gross", "Sustainability"),
        "takeaway": "Above $150/hr, clients push back on hourly timesheets. Packaging your work into fixed monthly retainers or productized sprints lets you earn $150K+ net while working fewer hours.",
        "faq_q": "At $150K net profit, should US freelancers consider an S-Corp?",
        "faq_a": "Many US solo earners consult a CPA around $80K–$100K+ net profit to evaluate whether an S-Corp election reduces self-employment tax after payroll costs."
    },
    {
        "slug": "us-1099-quarterly-tax-breakdown",
        "cluster": "Freelance Pricing",
        "title": "US 1099 Creator Quarterly Tax Reserve: Exact Breakdown ($50K–$200K)",
        "desc": "How much solo creators and 1099 contractors should transfer to a tax savings account every quarter to avoid April shocks.",
        "tool_slug": "freelance-rate",
        "tool_name": "Freelance Hourly Rate Calculator",
        "cards": [("SE Tax Baseline", "15.3%"), ("Safe Reserve Rule", "28%-32% Net"), ("IRS Deadlines", "Apr/Jun/Sep/Jan")],
        "rows": [
            ("$40,000 Annual Net Profit", "~25% reserve", "$2,500 / quarter", "$10,000 / year"),
            ("$75,000 Annual Net Profit", "~28% reserve", "$5,250 / quarter", "$21,000 / year"),
            ("$120,000 Annual Net Profit", "~31% reserve", "$9,300 / quarter", "$37,200 / year"),
            ("$200,000 Annual Net Profit", "~34% reserve", "$17,000 / quarter", "$68,000 / year"),
        ],
        "cols": ("Annual Net Profit", "Suggested Reserve %", "Quarterly Set-Aside", "Annual Reserve"),
        "takeaway": "Never calculate tax reserves on gross revenue—log every legitimate software, gear, and home-office deduction first so you only reserve taxes on true net profit.",
        "faq_q": "What happens if I miss a quarterly estimated tax payment?",
        "faq_a": "The IRS can assess an underpayment penalty plus interest if you owe $1,000 or more at filing and did not meet safe-harbor withholding rules."
    },
    {
        "slug": "w2-salary-vs-1099-contractor-rate",
        "cluster": "Freelance Pricing",
        "title": "W-2 Salary vs 1099 Contractor Rate: The 1.35x–1.5x Conversion Formula",
        "desc": "Before leaving a full-time W-2 job for a 1099 contract, compare employer payroll taxes, health insurance, 401(k) match, and PTO.",
        "tool_slug": "freelance-rate",
        "tool_name": "Freelance Hourly Rate Calculator",
        "cards": [("Employer FICA Gap", "+7.65%"), ("Unpaid PTO Value", "+8%-10%"), ("Min Multiplier", "1.35x-1.50x")],
        "rows": [
            ("$80,000 W-2 Salary ($38.5/hr)", "$54 – $60 / hr", "$108K – $120K", "Break-even 1099 rate"),
            ("$100,000 W-2 Salary ($48.1/hr)", "$68 – $75 / hr", "$135K – $150K", "Break-even 1099 rate"),
            ("$130,000 W-2 Salary ($62.5/hr)", "$88 – $98 / hr", "$175K – $195K", "Break-even 1099 rate"),
            ("$160,000 W-2 Salary ($76.9/hr)", "$108 – $120 / hr", "$216K – $240K", "Break-even 1099 rate"),
        ],
        "cols": ("Current W-2 Compensation", "Equivalent 1099 Hourly", "Equivalent 1099 Gross", "Benchmark"),
        "takeaway": "A $60/hr 1099 contract does NOT pay more than a $100K W-2 job with health insurance, 401(k) matching, and 20 days of PTO. Always multiply your target W-2 equivalent by at least 1.35x.",
        "faq_q": "What is the biggest hidden cost of switching from W-2 to 1099?",
        "faq_a": "Paying both halves of FICA (15.3% self-employment tax instead of 7.65%) plus full out-of-pocket health insurance premiums."
    },
    {
        "slug": "creator-sponsorship-pricing-guide",
        "cluster": "Freelance Pricing",
        "title": "YouTube & Newsletter Sponsorship Rates: 2026 CPM Benchmarks",
        "desc": "How much to charge brands for 60-second YouTube integrations and newsletter ads from 10,000 to 500,000 average views.",
        "tool_slug": "youtube-money",
        "tool_name": "YouTube Money & RPM Calculator",
        "cards": [("General Niche CPM", "$15-$25"), ("Tech / AI CPM", "$35-$65"), ("Finance / SaaS", "$50-$90")],
        "rows": [
            ("10,000 Avg Views / Video", "$200 – $300", "$400 – $650", "Starter brand deals"),
            ("25,000 Avg Views / Video", "$500 – $750", "$1,000 – $1,600", "Consistent monthly deals"),
            ("100,000 Avg Views / Video", "$2,000 – $3,000", "$4,000 – $6,500", "Full-time creator tier"),
            ("Newsletter (10K Subs, 45% Open)", "$250 – $400", "$500 – $900", "Dedicated or primary slot"),
        ],
        "cols": ("Channel / List Size", "Broad Niche Rate", "B2B / Finance Rate", "Deal Stage"),
        "takeaway": "Track every invoiced brand deal separately from paid deposits—net-30 and net-60 sponsor invoices frequently slip across quarters, distorting your cash flow and tax estimates.",
        "faq_q": "Should I charge extra for usage rights or whitelisting?",
        "faq_a": "Yes. Standard sponsorship fees cover organic placement only; paid-ad usage rights or exclusivity typically add 25%–100% per 30–90 days."
    },
    {
        "slug": "micro-saas-10k-mrr-math",
        "cluster": "SaaS & Wealth",
        "title": "How Many Paid Users Do You Need to Reach $10,000 MRR?",
        "desc": "Compare pricing tiers ($9 vs $29 vs $99/mo), free-trial conversion rates, and traffic needed to build a $10K MRR micro-SaaS.",
        "tool_slug": "saas-roi",
        "tool_name": "SaaS LTV, CAC & MRR Calculator",
        "cards": [("At $19/mo Plan", "527 users"), ("At $49/mo Plan", "205 users"), ("At $99/mo Plan", "102 users")],
        "rows": [
            ("$9 / month (Consumer)", "1,112 users", "~55,600 trials (2% conv.)", "High support burden"),
            ("$29 / month (Prosumer)", "345 users", "~11,500 trials (3% conv.)", "Sweet spot for solo devs"),
            ("$79 / month (Small B2B)", "127 users", "~3,175 trials (4% conv.)", "Lowest churn & best LTV"),
            ("$199 / month (Agency)", "51 users", "~1,020 demos (5% conv.)", "Fastest path to $10K MRR"),
        ],
        "cols": ("Monthly Price Point", "Users for $10K MRR", "Estimated Funnel Volume", "Solo Founder Fit"),
        "takeaway": "Raising price from $9/mo to $29/mo cuts the customer count required for $10K MRR by 69% and dramatically reduces customer support load.",
        "faq_q": "What is a healthy LTV:CAC ratio for a bootstrapped micro-SaaS?",
        "faq_a": "Aim for an LTV:CAC ratio of 3:1 or higher, with CAC payback under 6 months so growth stays self-funded."
    },
    {
        "slug": "saas-churn-impact-on-ltv",
        "cluster": "SaaS & Wealth",
        "title": "How 2% vs 5% vs 8% Monthly Churn Changes Your SaaS LTV",
        "desc": "See why cutting monthly churn from 8% to 3% more than doubles Customer Lifetime Value without spending $1 more on ads.",
        "tool_slug": "saas-roi",
        "tool_name": "SaaS LTV, CAC & MRR Calculator",
        "cards": [("8% Churn Life", "12.5 months"), ("5% Churn Life", "20.0 months"), ("2% Churn Life", "50.0 months")],
        "rows": [
            ("2% Monthly Churn (Elite B2B)", "50.0 months", "$2,450 LTV (at $49/mo)", "Compounds rapidly"),
            ("4% Monthly Churn (Healthy SMB)", "25.0 months", "$1,225 LTV (at $49/mo)", "Solid bootstrapped norm"),
            ("6% Monthly Churn (Warning)", "16.7 months", "$817 LTV (at $49/mo)", "Fix onboarding fast"),
            ("10% Monthly Churn (Leaky Bucket)", "10.0 months", "$490 LTV (at $49/mo)", "Hard to scale past $5K MRR"),
        ],
        "cols": ("Monthly Churn Rate", "Avg Customer Lifespan", "LTV at $49/mo ARPU", "Growth Impact"),
        "takeaway": "LTV equals ARPU divided by monthly churn (adjusted for gross margin). Reducing churn by just 2 percentage points often delivers more profit than doubling top-of-funnel ad spend.",
        "faq_q": "How do annual plans reduce SaaS churn?",
        "faq_a": "Offering 2 months free on annual billing locks in 12 months of upfront cash flow and cuts voluntary monthly cancellation spikes in half."
    },
    {
        "slug": "creator-1000-per-month-roadmap",
        "cluster": "SaaS & Wealth",
        "title": "How to Make $1,000/Month as a Creator in 2026: Views & Sales Needed",
        "desc": "Four realistic paths to your first $1,000/month in 2026, with exact numbers: 100K views at a $10 RPM, 67 sales of a $15 digital product, or 40 affiliate signups at $25.",
        "tool_slug": "compound-income",
        "tool_name": "Creator Wealth & Compound Calculator",
        "cards": [("AdSense ($10 RPM)", "100K views/mo"), ("$15 Digital Product", "67 sales/mo"), ("$25 Affiliate CPA", "40 signups/mo")],
        "rows": [
            ("Display Ads Only ($10 RPM)", "100,000 monthly views", "Passive, slowest ramp", "Needs high SEO volume"),
            ("Own $15 Digital Product (1% conv.)", "6,700 targeted visitors", "67 sales = $1,005 gross", "15x faster than AdSense"),
            ("High-CPA Affiliate ($25/signup)", "4,000 targeted visitors", "40 conversions = $1,000", "Great for tool sites"),
            ("Hybrid (Ads + Product + Affiliate)", "4,000–6,000 visitors", "$1,000+ combined", "Highest resilience"),
        ],
        "cols": ("Monetization Model", "Monthly Traffic Needed", "Unit Economics", "Verdict"),
        "takeaway": "Combining free interactive calculators (for SEO trust) with a $15 Excel/PDF companion product lets a small niche site hit $1,000/month with 15x less traffic than AdSense alone.",
        "faq_q": "Should I wait for AdSense approval before launching a digital product?",
        "faq_a": "No. Platforms like Gumroad let you sell digital downloads from day one with zero minimum traffic requirement."
    },
    {
        "slug": "digital-products-vs-adsense-math",
        "cluster": "SaaS & Wealth",
        "title": "$15 Digital Product vs Google AdSense: Revenue per 1,000 Visitors",
        "desc": "Exact RPM math comparing display ads against selling a $15 spreadsheet or PDF guide on a niche utility website.",
        "tool_slug": "compound-income",
        "tool_name": "Creator Wealth & Compound Calculator",
        "cards": [("AdSense Avg RPM", "$8-$18 / 1K"), ("$15 @ 0.5% Conv.", "$75 / 1K"), ("$15 @ 1.5% Conv.", "$225 / 1K")],
        "rows": [
            ("AdSense Only (Tech/Finance)", "$12.00 / 1K", "$36 / month", "Baseline passive floor"),
            ("$15 Toolkit @ 0.5% Conversion", "$75.00 / 1K", "$225 / month", "6.2x AdSense RPM"),
            ("$15 Toolkit @ 1.0% Conversion", "$150.00 / 1K", "$450 / month", "12.5x AdSense RPM"),
            ("AdSense + $15 Toolkit Combined", "$87–$162 / 1K", "$261–$486 / mo", "Best total yield"),
        ],
        "cols": ("Revenue Stack", "Effective RPM (per 1K)", "At 3,000 Visits/Mo", "Comparison"),
        "takeaway": "Even a conservative 0.5% buyer conversion rate on a $15 template yields $75 per 1,000 visitors—over 6x what display ads pay on the exact same traffic.",
        "faq_q": "Do digital product banners hurt Google AdSense approval?",
        "faq_a": "No—linking to your own original helpful toolkit or template is completely compliant with AdSense policies as long as your site provides substantial free value."
    },
    {
        "slug": "solo-creator-tax-deduction-savings",
        "cluster": "SaaS & Wealth",
        "title": "How $5,000–$15,000 in Creator Write-Offs Lower Your Tax Bill (2026)",
        "desc": "See how tracking gear, AI tools, home office, and contractor receipts saves US solo creators $1,500–$4,800 every tax year.",
        "tool_slug": "freelance-rate",
        "tool_name": "Freelance Hourly Rate Calculator",
        "cards": [("$5K Write-Offs", "~$1.5K saved"), ("$10K Write-Offs", "~$3.0K saved"), ("$15K Write-Offs", "~$4.5K saved")],
        "rows": [
            ("$3,000 (Software, Domains, AI APIs)", "$900 – $1,000", "Zero-effort receipt log", "Most commonly missed"),
            ("$6,000 (+ Camera, Mic, Laptop)", "$1,800 – $2,000", "Keep vendor invoices", "High first-year impact"),
            ("$10,000 (+ Home Office & Internet)", "$3,000 – $3,300", "Document workspace sq ft", "Recurring annual savings"),
            ("$15,000 (+ Editors & Contractors)", "$4,500 – $4,950", "Collect W-9 before $600+", "Major scaling deduction"),
        ],
        "cols": ("Annual Legitimate Deductions", "Est. Tax Saved (~30–33%)", "Documentation Rule", "Impact"),
        "takeaway": "Every $1,000 of missed business receipts costs a US 1099 creator roughly $300 in unnecessary taxes. A 15-minute monthly expense log pays for itself 100x over.",
        "faq_q": "Can I deduct expenses if I did not form an LLC yet?",
        "faq_a": "Yes. In the US, sole proprietors report business income and ordinary, necessary business expenses on Schedule C without needing an LLC."
    },
]


# Unique per-benchmark editorial notes (A4 template-page enrichment, 2026-12-22).
# Each entry: heading, two paragraphs, three driver bullets. All figures are
# arithmetic on the ranges already shown in the page table -- modelled
# estimates, not measured earnings or vendor quotes.
BENCHMARK_NOTES = {
    "youtube-10k-views-earnings": (
        "Why the same 10,000 views can pay $25 or $170",
        "Take the midpoint of each range in the table. A gaming video at a $2.50 RPM earns about $25 from 10,000 views, while a personal-finance video at a $17 RPM earns about $170 -- roughly seven times as much for identical view counts. Nothing about the view count changed; the advertisers bidding for that audience changed. Finance viewers are being sold credit cards, brokerage accounts and tax software, so each thousand of them is worth far more at auction than a thousand viewers being sold games and snacks.",
        "Two reading rules prevent most misestimates at this scale. First, RPM is already the creator's share after YouTube's cut, so do not multiply the result by 55% a second time. Second, never borrow a US finance RPM for a global entertainment audience: geography and niche stack, and applying the top row of this table to the bottom row overstates income by an order of magnitude. At 10,000 views, treat AdSense as a signal of niche value, not as a salary.",
        [
            ("Advertiser intent", "search-driven finance and software topics attract buyers, not just viewers, and bids follow purchase intent."),
            ("Audience geography", "a mostly US/UK audience can double or triple RPM versus a mostly emerging-market audience in the same niche."),
            ("Season", "fourth-quarter advertiser budgets usually lift RPM; January budgets usually cut it, so the same video earns differently by month."),
        ],
    ),
    "youtube-100k-views-earnings": (
        "Geography, not effort, is the 10x lever at 100,000 views",
        "At 100,000 views the table's midpoints run from about $130 for a developing-market audience ($1.30 RPM) to about $1,400 for a US/Australia audience ($14 RPM). The creator did the same work in both cases. What differs is where the viewers live and therefore which advertisers compete for them, which is why two channels with identical view graphs can report incomes that look like different businesses.",
        "To estimate your own figure, weight the rows by your actual audience split instead of picking one row. If 60% of views come from a $12 RPM region and 40% from a $2 RPM region, the blended RPM is 0.6 x $12 + 0.4 x $2 = $8, so 100,000 views pay about $800. Video length then moves that blended number: uploads over eight minutes can carry mid-roll ads, which is the main reason longer tutorials out-earn short uploads at equal views.",
        [
            ("Viewer location", "RPM follows the viewer's country and language, not the creator's -- check the geography report before forecasting."),
            ("Mid-roll eligibility", "videos over eight minutes can add ad breaks, lifting revenue per view without extra traffic."),
            ("Niche overlay", "geography multiplies the niche effect from the 10K benchmark; a US finance audience sits at the top of both scales."),
        ],
    ),
    "youtube-1m-views-earnings": (
        "A million views is a format question before it is a money question",
        "The spread in this table is the widest on the site: a million long-form finance views at a $17 midpoint RPM pay about $17,000, while a million Shorts views at a $0.08 midpoint RPM pay about $80. That is a difference of more than 200x for the same headline view count, which is why 'a million views' means almost nothing until the format and niche are named.",
        "A viral spike also tends to earn at the low end of its row. Sudden traffic usually arrives from broader, less targeted audiences than a channel's regular search traffic, so the realised RPM on a breakout video is often below the channel average. Sponsorships are deliberately excluded from the table: a brand deal on a million-view video can exceed the AdSense figure, but it depends on negotiation, category exclusivity and usage rights, so adding a guessed sponsor fee to an AdSense estimate mixes two different kinds of money.",
        [
            ("Format", "long-form watch-page ads and the pooled Shorts feed are different revenue systems; never average them together."),
            ("Traffic source", "search and suggested traffic from loyal viewers usually monetises better than a one-off viral surge."),
            ("Tax reserve", "a single large payout is still self-employment income; reserving the tax share immediately avoids an April surprise."),
        ],
    ),
    "youtube-shorts-1m-views-pay": (
        "Shorts pay in audience; the cash has to come from somewhere else",
        "Shorts revenue comes from a shared pool: ads run between Shorts rather than on a specific video, music licensing is deducted, and creators receive a share of what remains. That structure is why a million Shorts views typically produce $50-$110 while a million long-form views produce thousands. The format is built for discovery, and its economics only make sense when the discovered audience is led somewhere that pays better.",
        "The conversion arithmetic shows how little funnel performance is needed to beat the ad pool. If just 0.01% of a million viewers -- 100 people -- buy a $15 toolkit, that is $1,500, already more than ten times the typical Shorts payout. At 0.05% conversion, 500 buyers produce $7,500. The practical bottleneck is not the percentage; it is whether the Short gives viewers a concrete next step and whether the product matches the exact problem the Short raised.",
        [
            ("Pool mechanics", "revenue is allocated from a shared feed pool after licensing deductions, so per-view pay stays in cents."),
            ("Audience region", "US/UK/CA-heavy Shorts traffic earns several times the RPM of emerging-market-heavy traffic."),
            ("Funnel fit", "a product or long-form video that continues the Short's topic converts; a generic link in the bio usually does not."),
        ],
    ),
    "youtube-finance-vs-gaming-rpm": (
        "Views needed is just $3,000 divided by RPM -- the hard part is everything else",
        "The table is simple inverse arithmetic: at a $15 RPM, $3,000 a month needs 200,000 views; at a $2.50 gaming RPM it needs 1,200,000. Choosing a high-RPM niche therefore cuts the required audience by about six times. What the arithmetic hides is that finance and B2B software audiences are harder to win: the topics demand credibility, the competition includes established channels and institutions, and a wrong claim carries reputational or regulatory risk that a gameplay video does not.",
        "Gaming's low RPM is partly offset by a much higher view ceiling and by revenue lines this table excludes -- memberships, live-stream support and gear affiliates. The realistic reading is not 'finance always wins' but that the two niches are different businesses: one monetises a small, valuable audience, the other monetises scale and community. Hybrid topics, such as the business of gaming or software for creators, sometimes capture part of both advantages.",
        [
            ("Credibility cost", "high-RPM niches require expertise viewers can verify; faking it collapses trust and sponsor value."),
            ("View ceiling", "entertainment topics can reach audiences finance never will, compensating for low per-view pay."),
            ("Revenue mix", "sponsors and affiliates usually matter more than AdSense in finance, and memberships matter more in gaming."),
        ],
    ),
    "gemini-3-5-flash-lite-pricing": (
        "Output tokens are 94% of the bill -- shorten answers before switching models",
        "Work through one article at the listed prices: 1,000 input tokens cost $0.0003 and 2,000 output tokens cost $0.005, for a total of about $0.0053. The output side is roughly 94% of that cost, because output is priced at $2.50 per million against $0.30 for input. The same pattern holds across the table: whoever controls answer length controls the bill.",
        "That makes output caps, structured formats and 'answer in under 300 words' instructions the highest-value cost controls, ahead of model shopping. Two multipliers are easy to forget in a budget: retries and regenerations. A pipeline that rejects and rewrites 30% of drafts does not cost the table figure; it costs about 1.3 times the table figure. Prices also change without much notice, so confirm the current vendor rate before committing a production budget to these numbers.",
        [
            ("Output length", "capping or structuring responses cuts the dominant cost term directly."),
            ("Retry rate", "failed generations, validation loops and rewrites multiply token spend beyond the single-pass estimate."),
            ("Context stuffing", "sending whole documents on every call inflates input; retrieval or caching usually beats brute-force context."),
        ],
    ),
    "ai-chatbot-100k-messages-cost": (
        "Routing, not model choice, is where the margin is",
        "At 100,000 messages a month with 1,500 input and 300 output tokens each, the lightweight tier costs about $120 -- $0.0012 per message -- while the flagship tier costs about $900, or $0.009 per message. The hybrid row shows why architecture beats allegiance to one model: sending 85% of routine traffic to the light tier and escalating 15% costs about $237, close to the light tier's price with flagship quality where it matters.",
        "The estimate is most sensitive to two assumptions. First, conversation history: if resending history doubles average input from 1,500 to 3,000 tokens, the light tier's input cost doubles from $45 to $90 and the monthly total rises from $120 to about $165. Second, the escalation rate: if 30% of messages need the flagship instead of 15%, the hybrid bill rises to roughly $354. Measure both on real traffic before pricing a support product around this table.",
        [
            ("Escalation rate", "the share of messages that truly need a flagship model decides whether hybrid routing saves 70% or 30%."),
            ("History growth", "multi-turn chats resend prior turns as input unless older turns are summarised or cached."),
            ("Deflection value", "cost per message only matters against the human support cost each resolved message replaces."),
        ],
    ),
    "llm-api-cost-1m-tokens-compared": (
        "'A million tokens' is ambiguous until the input/output mix is stated",
        "Headline token prices hide the mix. Take the general production chat tier at midpoints of $1.00 input and $4.00 output per million. One million tokens split 750,000 input and 250,000 output costs $0.75 + $1.00 = $1.75. The same tier processing one million input plus one million output -- two million tokens in total -- costs $5.00. Both can be described as 'a million tokens', yet one bill is nearly three times the other.",
        "Because output is priced four to eight times higher than input, the cheapest optimisation is usually asking for less text: structured JSON instead of prose, diffs instead of whole files, summaries instead of transcripts. The second cheapest is matching tier to task -- classification and extraction rarely need a flagship, while architecture and long-context research often justify one. Budget from your measured input/output ratio, not from a blended headline rate.",
        [
            ("Mix ratio", "a chat workload, a document pipeline and a code generator have very different input/output splits."),
            ("Output discipline", "format constraints and length caps attack the most expensive token class first."),
            ("Tier matching", "routing easy calls to light models saves more than negotiating small discounts on a flagship."),
        ],
    ),
    "ai-content-pipeline-monthly-cost": (
        "The API bill is trivial; editing time and content quality are the real costs",
        "The token arithmetic is almost comically small: 300 articles a month at the listed volumes cost about $2.01 in API fees, and static hosting can be free. The binding constraints sit elsewhere. If a human spends just ten minutes reviewing each of those 300 articles, that is 50 hours of editorial time -- at any reasonable hourly value, hundreds of times the API bill. A pipeline budget that counts tokens but not review time is measuring the cheapest input and ignoring the expensive one.",
        "Quality is the other real cost. Search engines and ad networks both penalise thin, duplicated, mass-produced pages, so publishing 300 unreviewed articles can damage the domain that hosts them. The sustainable version of this model uses automation for drafting and formatting while keeping human judgment on topic choice, accuracy and whether a page deserves to exist. On that basis the table's message stands: infrastructure will not be what stops a small content site.",
        [
            ("Review time", "ten minutes of human checking per article outweighs the entire monthly API spend."),
            ("Indexing risk", "low-value bulk pages can suppress a whole domain's search and ad eligibility."),
            ("Domain renewal", "at roughly $34 a year for three domains, renewals -- not tokens -- are the largest cash cost."),
        ],
    ),
    "prompt-caching-savings-breakdown": (
        "Caching discounts repetition, so design prompts with a stable prefix",
        "The worked example: a 10,000-token system prompt sent 1,000 times a day is 300 million input tokens a month, costing $90 uncached at $0.30 per million. With a cached-prefix discount the same traffic falls to about $25. Nothing about the model's answers changed; the saving comes entirely from not paying full price to re-read identical instructions.",
        "Three conditions decide whether you see that saving. The repeated text must sit at the start of the prompt, with variable user content after it, or the prefix will not match. Calls must arrive within the cache's lifetime, so sporadic traffic gets few hits -- at a 50% hit rate the saving roughly halves. And the discount applies to input only: output tokens are billed as usual, so caching cannot fix a bill dominated by long answers. Short prompts and one-off batches gain little; shared knowledge bases and long system prompts gain the most.",
        [
            ("Prefix stability", "put fixed instructions and documents first; put the changing user request last."),
            ("Hit rate", "savings scale with how often calls repeat inside the cache window; measure hits, not hopes."),
            ("Output share", "if long answers dominate the bill, output caps save more than input caching."),
        ],
    ),
    "freelance-rate-for-100k-income": (
        "'$100K' means three different rates depending on what is left after tax",
        "This table separates targets that are often confused. Billing $100,000 gross at $80 an hour over 1,250 billable hours leaves roughly $65,000 after tax and gaps. Clearing $100,000 of pre-tax profit after $12,000 of costs needs about $90 an hour. Taking home $100,000 after a 30% tax load needs roughly $155,000 of gross revenue, or about $124 an hour at the same utilisation. Quoting a rate before deciding which $100K you mean is how freelancers underprice by a third.",
        "Utilisation is the other silent variable. The same $155,000 gross target at 1,000 billable hours instead of 1,250 requires $155 an hour, not $124. Sales calls, proposals, bookkeeping, revisions and holidays all come out of the billable pool, so the honest denominator is the hours clients actually pay for. Retainers help precisely because they convert uncertain utilisation into contracted hours.",
        [
            ("Target definition", "gross revenue, pre-tax profit and after-tax take-home are three different goals with three different rates."),
            ("Billable share", "most solo operators bill 22-26 hours a week; pricing on 40 guarantees a shortfall."),
            ("Payment lag", "net-30 or net-60 terms mean the rate must also finance the gap between work and cash."),
        ],
    ),
    "freelance-rate-for-150k-income": (
        "At $150K net, the constraint is client concentration, not arithmetic",
        "The arithmetic is straightforward: about $225,000 of gross revenue, which is $180 an hour at 1,250 billable hours or four retainer clients at $4,700 a month. The risk profile is not straightforward. Four clients means losing one removes a quarter of revenue overnight, and at $180 an hour clients scrutinise timesheets in a way they do not at $80. That is why the retainer row matters: fixed monthly fees shift the conversation from hours watched to outcomes delivered.",
        "Sensitivity cuts both ways. If expenses or the effective tax rate come in higher than modelled, the gross target rises above $225,000 and every hourly figure in the table rises with it. If a productised offer lets the same work be sold repeatedly, the hours denominator stops being the limit altogether. Entity choice also enters at this level -- many US solo earners ask a CPA whether an S-Corp election beats sole-proprietor taxation after payroll costs -- but that is individual tax advice, not a table lookup.",
        [
            ("Concentration", "four retainers is efficient and fragile; one churn event is a 25% revenue cut."),
            ("Rate ceiling", "above roughly $150 an hour, packaging and positioning matter more than the hourly number."),
            ("Tax structure", "entity elections can move the net figure materially and need professional advice at this income."),
        ],
    ),
    "us-1099-quarterly-tax-breakdown": (
        "Reserve on net profit, and expect the percentage to rise with income",
        "The reserve percentages in this table climb from about 25% at $40,000 of net profit to about 34% at $200,000, because self-employment tax applies from the first dollar while income-tax brackets bite harder as profit grows. A single flat rule such as 'save 25%' therefore under-reserves exactly when the bill gets large. The quarterly figures are simply the annual reserve divided by four; uneven income should be annualised rather than divided evenly.",
        "Two omissions to add for your own situation: state income tax, which this federal-focused table does not include, and the effect of deductions, which reduce the net-profit base before any percentage is applied. Reserving 30% of gross revenue over-saves and starves cash flow; reserving 30% of true net profit is the intended habit. A separate savings account, funded on every payout, turns the quarterly deadline into a transfer rather than a shock.",
        [
            ("Net, not gross", "deduct legitimate expenses first; the reserve percentage applies to profit."),
            ("State tax", "add your state's rate on top of the federal reserve shown here."),
            ("Uneven quarters", "a large fourth quarter needs a larger January payment, not an average one."),
        ],
    ),
    "w2-salary-vs-1099-contractor-rate": (
        "The multiplier is right, but check which hours it multiplies",
        "The 1.35x-1.5x conversion exists because a W-2 salary quietly includes the employer's half of payroll tax, health insurance, retirement matching, paid leave and equipment. A $100,000 salary therefore needs roughly $135,000-$150,000 of 1099 gross to break even, or $68-$75 an hour across 2,000 paid hours. The catch is in that denominator: contractors rarely bill 2,000 hours. At 1,250 billable hours, the same $135,000 requires $108 an hour, not $68.",
        "So use the table in two steps. First convert the salary to an equivalent gross using the multiplier. Then divide by realistic billable hours, not by 2,080. The value of benefits also varies by person: employer health coverage is worth far more to someone with dependants than to someone already covered by a partner's plan, and a generous 401(k) match can add several percent on its own. Adjust the multiplier to the actual package being left behind.",
        [
            ("Billable denominator", "divide the equivalent gross by hours clients pay for, not by full-time hours."),
            ("Benefits value", "health cover, retirement match and paid leave differ by employer and household; price your own."),
            ("Risk premium", "contract income can stop without notice; the multiplier compensates for that insecurity too."),
        ],
    ),
    "creator-sponsorship-pricing-guide": (
        "Brands buy average views and audience fit, not subscriber counts",
        "Sponsorship pricing runs on expected views: a channel averaging 25,000 views per video at a $20 broad-niche CPM commands about $500, while the same audience in B2B or finance at a $50 CPM commands about $1,250. Subscriber count enters only as weak evidence of future views. Creators who quote from their best video rather than their recent average usually end up renegotiating or delivering make-good placements.",
        "The newsletter row works the same way once opens replace views: 10,000 subscribers at a 45% open rate is 4,500 opens, so a $250-$400 placement is roughly $56-$89 per thousand opens -- expensive per impression, justified only by audience trust and intent. Separately, the base fee buys organic placement only. Paid-ad usage rights, whitelisting and category exclusivity are additional inventory and should be priced as such, as should slow payment terms.",
        [
            ("Average, not peak", "quote from recent median views; brands check, and shortfalls trigger make-goods."),
            ("Audience fit", "a small audience of buyers outprices a large audience of browsers in B2B categories."),
            ("Rights and exclusivity", "usage rights and competitor lockouts are separate products with separate prices."),
        ],
    ),
    "micro-saas-10k-mrr-math": (
        "Price decides how many customers you must find -- and replace",
        "The user counts are simple division: $10,000 a month needs 1,112 users at $9, 345 at $29, or 51 at $199. The less obvious number is replacement. At 5% monthly churn, a 345-user product loses about 17 users every month just standing still, so growth requires acquiring those 17 before adding a single net new customer. Higher prices shrink both the acquisition target and the support queue that comes with it.",
        "Trial conversion assumptions deserve the same scrutiny as price. The table's funnel volumes assume 2-5% of trials convert; halve the conversion rate and the required trial volume doubles, which for a solo founder usually means paid acquisition or a much longer timeline. Annual plans change cash timing rather than the user math: they collect a year upfront and reduce cancellation opportunities, but the monthly recurring figure still depends on how many customers renew.",
        [
            ("Churn replacement", "at 5% monthly churn you must replace a twentieth of the base every month before growing."),
            ("Conversion realism", "funnel volume doubles if trial conversion halves; measure before committing to a price tier."),
            ("Support load", "a thousand $9 users generate far more tickets than fifty $199 users for the same revenue."),
        ],
    ),
    "saas-churn-impact-on-ltv": (
        "LTV is ARPU divided by churn -- then adjusted for margin",
        "The table's lifespans come from inverting churn: 2% monthly churn implies an average life of 50 months, 5% implies 20 months, and 10% implies 10 months. Multiply by $49 ARPU and the gross lifetime values are $2,450, $980 and $490. Note that the table's 4% row shows $1,225, which is the gross figure before costs. At an 80% gross margin the economically relevant LTV for that row is about $980, and acquisition spending should be judged against the margin-adjusted number.",
        "Churn measured on a small base is noisy: with 100 customers, two extra cancellations move monthly churn by two percentage points and swing the LTV estimate wildly. Cohort views -- how each month's signups retain over time -- separate onboarding problems from product-value problems better than a single blended rate. Expansion revenue also bends the formula: if surviving customers spend more over time, realised LTV exceeds the simple ARPU-over-churn estimate.",
        [
            ("Margin adjustment", "multiply gross LTV by gross margin before comparing it with acquisition cost."),
            ("Small-sample noise", "below a few hundred customers, monthly churn swings are mostly luck; use cohorts."),
            ("Expansion revenue", "upsells and seat growth raise realised LTV above the static formula."),
        ],
    ),
    "creator-1000-per-month-roadmap": (
        "Four paths to $1,000 differ mainly in how much traffic they demand",
        "At a $10 RPM, display ads alone need 100,000 monthly views for $1,000. A $15 digital product needs 67 sales, which at 1% conversion means about 6,700 targeted visitors. A $25 affiliate commission needs 40 signups. The traffic requirement falls by more than ten times between the first and second path, but the second path demands something ads do not: a product worth buying and visitors with the specific problem it solves.",
        "Gross figures also need haircuts before they become income. Product revenue loses payment and platform fees, refunds and tax; affiliate revenue depends on approval, cookie windows and the merchant's continued programme; ad revenue depends on approval and traffic quality. The hybrid row is the resilient option precisely because no single platform decision can zero it. For a small site, the practical sequence is usually product or affiliate first, ads as a later floor under the same traffic.",
        [
            ("Traffic quality", "6,700 visitors with a problem out-earn 100,000 casual viewers; intent beats volume."),
            ("Fees and refunds", "net product revenue is the sticker price minus platform fees, refunds and tax."),
            ("Platform dependence", "ads, affiliates and marketplaces can each change terms; a hybrid stack survives any one change."),
        ],
    ),
    "digital-products-vs-adsense-math": (
        "Revenue per thousand visitors is the fair comparison -- and it is not close",
        "Display ads at a $12 RPM pay $12 per thousand visitors. A $15 product converting at 0.5% sells five copies per thousand visitors and pays $75 -- more than six times as much on identical traffic. Even after a haircut for fees and refunds, say $13 net per sale, the figure is $65 per thousand. The gap exists because an advertiser rents attention cheaply, while a buyer pays for a solved problem.",
        "Conversion rate is where this comparison can mislead. Half a percent assumes visitors arrived with the relevant problem, typically from search or a tool page; cold social traffic may convert at a tenth of that, which would put product revenue near ad revenue. Price is the other lever: a $25 product converting at 0.4% yields $100 per thousand, beating a $15 product at 0.5%. Test price and conversion together, and keep ads running underneath -- the combined row shows they stack rather than compete.",
        [
            ("Visitor intent", "search and tool traffic converts; casual feed traffic mostly does not."),
            ("Net per sale", "use revenue after fees and refunds, not the sticker price, in the per-thousand math."),
            ("Price testing", "a higher price at slightly lower conversion often wins; measure both, not one."),
        ],
    ),
    "solo-creator-tax-deduction-savings": (
        "A deduction saves your marginal rate, not the full amount",
        "The table's savings follow one rule: tax saved equals the deduction multiplied by the marginal rate. At roughly 30%, $10,000 of legitimate write-offs saves about $3,000 -- valuable, but not $10,000. This is also why the same expense is worth more in a high-income year than a low-income one, and why buying equipment purely 'for the deduction' still costs about 70 cents of every dollar spent.",
        "Documentation decides whether the saving survives scrutiny. Software, domains and API fees need invoices; a home office needs a defensible workspace calculation and, under US rules, regular and exclusive business use; payments to contractors need the right forms collected before thresholds are crossed. Some equipment costs may have to be spread over years rather than deducted at once, depending on the rules that apply. Keep a monthly expense log while receipts are fresh, and treat this page as arithmetic, not tax advice.",
        [
            ("Marginal rate", "savings scale with your tax bracket; the same receipt is worth less in a lean year."),
            ("Paper trail", "invoices, workspace measurements and contractor forms turn claims into deductions."),
            ("Timing", "when an expense is deductible can matter as much as whether it is; check before large purchases."),
        ],
    ),
}

# Targeted internal links (2026-12-29): push the two pages closest to page 1
# in Search Console (Shorts vs long-form article, $1,000/month roadmap) from
# related high-traffic pages, with search-intent anchor text.
SHORTS_ARTICLE_PATH = "/articles/youtube-shorts-vs-long-form-revenue-1000-month-2026-12-08.html"
ROADMAP_PATH = "/benchmarks/creator-1000-per-month-roadmap.html"
FINANCE_RPM_PATH = "/benchmarks/youtube-finance-vs-gaming-rpm.html"
BENCHMARK_EXTRA_LINKS = {
    "youtube-1m-views-earnings": [
        (SHORTS_ARTICLE_PATH, "YouTube Shorts vs long-form revenue: views needed to make $1,000/month"),
        (ROADMAP_PATH, "how many views or sales you need to make $1,000/month as a creator"),
    ],
    "youtube-100k-views-earnings": [
        (ROADMAP_PATH, "how to make $1,000/month as a creator: views and sales needed"),
    ],
    "youtube-shorts-1m-views-pay": [
        (SHORTS_ARTICLE_PATH, "YouTube Shorts vs long-form revenue compared, with exact $1,000/month view counts"),
    ],
    "youtube-finance-vs-gaming-rpm": [
        (SHORTS_ARTICLE_PATH, "Shorts vs long-form RPM: why format matters as much as niche"),
        (ROADMAP_PATH, "turning RPM into a $1,000/month creator income plan"),
    ],
    "creator-1000-per-month-roadmap": [
        (SHORTS_ARTICLE_PATH, "YouTube Shorts vs long-form revenue: which format reaches $1,000/month first"),
    ],
}
ARTICLE_EXTRA_LINKS = {
    "youtube-shorts-vs-long-form-revenue-1000-month-2026-12-08": [
        (ROADMAP_PATH, "how to make $1,000/month as a creator: views and sales needed"),
        (FINANCE_RPM_PATH, "YouTube finance vs gaming RPM: which niche pays more per view"),
    ],
}

def extra_links_html(links):
    if not links:
        return ""
    items = "".join(
        f'<li class="text-sm text-slate-300 leading-relaxed"><a href="{href}" class="text-sky-400 hover:underline font-semibold">{html.escape(anchor)}</a></li>'
        for href, anchor in links
    )
    return f'<div class="mt-8"><h3 class="text-sm font-extrabold text-slate-400 uppercase tracking-wider mb-3">Keep Going</h3><ul class="list-disc pl-5 space-y-2">{items}</ul></div>'


def build():
    articles = json.loads(DATA_FILE.read_text(encoding="utf-8")) if DATA_FILE.exists() else []
    for d in [DIST, DIST / "tools", DIST / "articles", DIST / "pins", DIST / "benchmarks"]:
        d.mkdir(parents=True, exist_ok=True)

    urls = [f"{SITE_URL}/", f"{SITE_URL}/guides.html", f"{SITE_URL}/benchmarks.html", f"{SITE_URL}/methodology.html", f"{SITE_URL}/about.html", f"{SITE_URL}/privacy.html", f"{SITE_URL}/terms.html", f"{SITE_URL}/disclaimer.html", f"{SITE_URL}/contact.html"]
    rss_items = []
    now_dt = datetime.datetime.now(datetime.timezone.utc)

    tool_renderers = {
        "youtube-money": youtube_tool_html(),
        "ai-token-cost": ai_token_tool_html(),
        "freelance-rate": freelance_tool_html(),
        "saas-roi": saas_tool_html(),
        "compound-income": compound_tool_html(),
    }

    for idx, t in enumerate(TOOLS):
        path = f"/tools/{t['slug']}.html"
        pin_url = f"{SITE_URL}/pins/{t['slug']}.png"
        img_len = generate_pin_image(DIST / "pins" / f"{t['slug']}.png", f"AICreatorCalcs · {t['badge']}", t["title"], t["desc"], t["pin_cards"])
        urls.append(f"{SITE_URL}{path}")
        (DIST / f"tools/{t['slug']}.html").write_text(render_page(t["title"], t["desc"], tool_renderers[t["slug"]] + GUMROAD_CTA_HTML, path, og_image=pin_url), encoding="utf-8")
        rss_items.append({"title": t["title"], "link": f"{SITE_URL}{path}", "pubDate": email.utils.format_datetime(now_dt - datetime.timedelta(hours=idx)), "desc": t["desc"], "img_url": pin_url, "img_len": img_len})

    article_cards = []
    for a in articles:
        if not isinstance(a, dict):
            continue
        slug = str(a.get("id", "guide"))
        title = str(a.get("title", "Creator Guide"))
        excerpt = str(a.get("excerpt", ""))
        intro = str(a.get("intro", ""))
        date_str = str(a.get("date", datetime.date.today().isoformat()))
        cat = str(a.get("category", "Guide"))
        path = f"/articles/{slug}.html"
        pin_url = f"{SITE_URL}/pins/{slug}.png"
        img_len = generate_pin_image(
            DIST / "pins" / f"{slug}.png",
            f"AICreatorCalcs · {cat}",
            title,
            excerpt,
            [("2026 Creator Benchmark", cat, f"Published {date_str}"), ("5 Free Pro Tools", "YouTube / AI / SaaS", "Run exact numbers in your browser"), ("Zero Login Needed", "AICreatorCalcs.com", "Save this guide for later")],
        )
        urls.append(f"{SITE_URL}{path}")
        rss_items.insert(0, {"title": title, "link": f"{SITE_URL}{path}", "pubDate": email.utils.format_datetime(now_dt), "desc": excerpt, "img_url": pin_url, "img_len": img_len})

        article_cards.append(f"""
        <article class="rounded-2xl bg-slate-900 border border-slate-800 hover:border-sky-400/50 p-5 flex flex-col justify-between transition-all">
          <div>
            <div class="flex items-center justify-between text-[11px] mb-2">
              <span class="px-2 py-0.5 rounded bg-sky-500/15 text-sky-400 font-bold">{html.escape(cat)}</span>
              <span class="text-slate-500">{html.escape(date_str)}</span>
            </div>
            <h2 class="text-base sm:text-lg font-extrabold text-white mb-2"><a href="{path}" class="hover:text-sky-400">{html.escape(title)}</a></h2>
            <p class="text-xs sm:text-sm text-slate-400 leading-relaxed">{html.escape(excerpt)}</p>
          </div>
          <a href="{path}" class="mt-4 text-xs font-extrabold text-sky-400 hover:underline">Read Full Breakdown →</a>
        </article>""")

        sec_parts = []
        for s in a.get("sections", []):
            if isinstance(s, dict):
                h, b = str(s.get("heading") or s.get("title") or ""), str(s.get("body") or s.get("content") or "")
            elif isinstance(s, (list, tuple)) and len(s) >= 2:
                h, b = str(s[0]), str(s[1])
            else:
                h, b = "", str(s)
            if h:
                sec_parts.append(f'<h2 class="text-lg sm:text-xl font-extrabold text-sky-400 mt-6 mb-2">{html.escape(h)}</h2>')
            if b:
                sec_parts.append(f'<p class="text-sm sm:text-base text-slate-300 leading-relaxed">{html.escape(b)}</p>')

        faq_parts = []
        for f in a.get("faqs", []):
            if isinstance(f, dict):
                q, ans = str(f.get("q") or f.get("question") or ""), str(f.get("a") or f.get("answer") or "")
            elif isinstance(f, (list, tuple)) and len(f) >= 2:
                q, ans = str(f[0]), str(f[1])
            else:
                continue
            if q and ans:
                faq_parts.append(f'<div class="p-4 rounded-xl bg-slate-900 border border-slate-800"><div class="font-bold text-white text-sm mb-1">{html.escape(q)}</div><div class="text-xs sm:text-sm text-slate-300">{html.escape(ans)}</div></div>')

        updated_str = effective_updated(date_str, a.get("updated", ""))
        schema = {"@context": "https://schema.org", "@type": "Article", "headline": title, "datePublished": date_str, "dateModified": updated_str, "author": {"@type": "Organization", "name": EDITORIAL_TEAM}, "publisher": {"@type": "Organization", "name": "AICreatorCalcs"}}
        art_body = f"""
        <article class="max-w-3xl mx-auto">
          <div class="text-xs text-sky-400 font-bold mb-2">{html.escape(cat)} · {html.escape(date_str)}</div>
          <h1 class="text-2xl sm:text-4xl font-black text-white leading-tight mb-4">{html.escape(title)}</h1>
          {byline_html(date_str, updated_str)}
          <p class="text-sm sm:text-base text-slate-300 leading-relaxed mb-5">{html.escape(intro)}</p>
          {"".join(sec_parts)}
          <h3 class="text-lg font-extrabold text-white mt-8 mb-3">Frequently Asked Questions</h3>
          <div class="space-y-3">{"".join(faq_parts)}</div>
          {extra_links_html(ARTICLE_EXTRA_LINKS.get(slug, []))}{sources_html(SLUG_SOURCES.get(slug, SOURCE_LINKS.get(cat, [])))}
        </article>"""
        (DIST / f"articles/{slug}.html").write_text(render_page(title, excerpt, art_body + GUMROAD_CTA_HTML, path, schema, og_image=pin_url), encoding="utf-8")


    benchmark_cards = []
    for idx_b, b in enumerate(BENCHMARK_PAGES):
        b_path = f"/benchmarks/{b['slug']}.html"
        urls.append(f"{SITE_URL}{b_path}")
        b_pin_url = None
        if idx_b < 8:
            b_pin_file = DIST / "pins" / f"bench-{b['slug']}.png"
            b_img_len = generate_pin_image(b_pin_file, f"2026 {b['cluster'].upper()}", b["title"], b["desc"], [(lbl, val, b["cluster"]) for lbl, val in b["cards"]])
            b_pin_url = f"{SITE_URL}/pins/bench-{b['slug']}.png"
            rss_items.append({
                "title": b["title"],
                "link": f"{SITE_URL}{b_path}",
                "pubDate": email.utils.format_datetime(now_dt - datetime.timedelta(hours=idx_b + 6)),
                "desc": b["desc"],
                "img_url": b_pin_url,
                "img_len": b_img_len,
            })

        kpi_html = "".join(
            f'<div class="rounded-xl bg-slate-900 border border-slate-800 p-4"><div class="text-xs text-slate-400 font-bold mb-1">{html.escape(lbl)}</div><div class="text-lg sm:text-xl font-black text-emerald-400">{html.escape(val)}</div></div>'
            for lbl, val in b["cards"]
        )
        rows_html = "".join(
            f'<tr class="border-b border-slate-800"><td class="py-3 px-4 font-semibold text-white">{html.escape(r[0])}</td><td class="py-3 px-4 text-sky-300 font-bold">{html.escape(r[1])}</td><td class="py-3 px-4 text-emerald-400 font-bold">{html.escape(r[2])}</td><td class="py-3 px-4 text-slate-400">{html.escape(r[3])}</td></tr>'
            for r in b["rows"]
        )
        related_links = "".join(
            f'<a href="/benchmarks/{ob["slug"]}.html" class="px-3 py-2 rounded-lg bg-slate-900 border border-slate-800 hover:border-sky-400 text-xs text-slate-300 hover:text-white transition-all">{html.escape(ob["title"])}</a>'
            for ob in BENCHMARK_PAGES if ob["slug"] != b["slug"] and ob["cluster"] == b["cluster"]
        )
        b_schema = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": b["faq_q"], "acceptedAnswer": {"@type": "Answer", "text": b["faq_a"]}}]
        }
        note = BENCHMARK_NOTES.get(b["slug"])
        if note:
            note_heading, note_p1, note_p2, note_drivers = note
            drivers_html = "".join(
                f'<li class="text-sm text-slate-300 leading-relaxed"><span class="font-bold text-white">{html.escape(lbl)}:</span> {html.escape(txt)}</li>'
                for lbl, txt in note_drivers
            )
            notes_html = f"""
          <div class="rounded-2xl bg-slate-900/60 border border-slate-800 p-5 sm:p-6 mb-8">
            <h2 class="text-lg font-extrabold text-white mb-3">{html.escape(note_heading)}</h2>
            <p class="text-sm text-slate-300 leading-relaxed mb-4">{html.escape(note_p1)}</p>
            <p class="text-sm text-slate-300 leading-relaxed mb-4">{html.escape(note_p2)}</p>
            <ul class="list-disc pl-5 space-y-2">{drivers_html}</ul>
          </div>"""
        else:
            notes_html = ""
        b_body = f"""
        <article class="max-w-4xl mx-auto">
          <div class="text-xs font-extrabold text-sky-400 uppercase tracking-wider mb-2">{html.escape(b['cluster'])} · 2026 Benchmark</div>
          <h1 class="text-2xl sm:text-4xl font-black text-white leading-tight mb-3">{html.escape(b['title'])}</h1>
          <p class="text-sm sm:text-base text-slate-300 leading-relaxed mb-6">{html.escape(b['desc'])}</p>
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">{kpi_html}</div>
          <div class="overflow-x-auto rounded-2xl border border-slate-800 bg-slate-950/60 mb-8">
            <table class="w-full text-left text-xs sm:text-sm">
              <thead class="bg-slate-900 text-slate-300 uppercase text-[11px]">
                <tr><th class="py-3 px-4">{html.escape(b['cols'][0])}</th><th class="py-3 px-4">{html.escape(b['cols'][1])}</th><th class="py-3 px-4">{html.escape(b['cols'][2])}</th><th class="py-3 px-4">{html.escape(b['cols'][3])}</th></tr>
              </thead>
              <tbody>{rows_html}</tbody>
            </table>
          </div>
          {notes_html}
          <div class="rounded-2xl bg-slate-900/90 border border-slate-800 p-5 sm:p-6 mb-8">
            <h2 class="text-lg font-extrabold text-white mb-2">Key Takeaway &amp; Next Step</h2>
            <p class="text-sm text-slate-300 leading-relaxed mb-4">{html.escape(b['takeaway'])}</p>
            <a href="/tools/{b['tool_slug']}.html" class="inline-flex items-center px-5 py-2.5 rounded-xl bg-sky-400 hover:bg-sky-300 text-slate-950 font-extrabold text-sm transition-all">Run Your Own Numbers in the {html.escape(b['tool_name'])} →</a>
          </div>
          <div class="rounded-2xl bg-slate-900 border border-slate-800 p-5 mb-8">
            <h3 class="text-base font-extrabold text-white mb-2">{html.escape(b['faq_q'])}</h3>
            <p class="text-sm text-slate-300 leading-relaxed">{html.escape(b['faq_a'])}</p>
          </div>
          {GUMROAD_CTA_HTML}
          <p class="text-xs sm:text-sm text-slate-400 mt-6">Prepared by the {EDITORIAL_TEAM} · Page updated {BENCHMARK_UPDATED} · Modelled estimates, not measured earnings.</p>
          {sources_html(BENCHMARK_SOURCES.get(b['cluster'], []))}
          {extra_links_html(BENCHMARK_EXTRA_LINKS.get(b['slug'], []))}<div class="mt-8">
            <h3 class="text-sm font-extrabold text-slate-400 uppercase tracking-wider mb-3">Related {html.escape(b['cluster'])} Benchmarks</h3>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">{related_links}</div>
          </div>
        </article>"""
        (DIST / f"benchmarks/{b['slug']}.html").write_text(render_page(b["title"], b["desc"], b_body, b_path, b_schema, og_image=b_pin_url), encoding="utf-8")
        benchmark_cards.append(f"""
          <a href="{b_path}" class="rounded-xl bg-slate-900/80 border border-slate-800 hover:border-emerald-400/60 p-4 transition-all block">
            <div class="text-[11px] font-bold text-emerald-400 mb-1">{html.escape(b['cluster'])}</div>
            <div class="text-sm font-bold text-white leading-snug">{html.escape(b['title'])}</div>
          </a>""")

    tool_cards = "".join(f"""
      <a href="/tools/{t['slug']}.html" class="group rounded-2xl bg-slate-900 border border-slate-800 hover:border-sky-400/60 p-5 flex flex-col justify-between transition-all">
        <div>
          <span class="inline-block px-2.5 py-0.5 rounded bg-sky-500/15 text-sky-400 text-[11px] font-bold mb-2.5">{t['badge']}</span>
          <h2 class="text-base sm:text-lg font-extrabold text-white group-hover:text-sky-400 mb-2">{t['title']}</h2>
          <p class="text-xs sm:text-sm text-slate-400 leading-relaxed">{t['desc']}</p>
        </div>
        <span class="mt-4 text-xs font-extrabold text-emerald-400">Open Calculator →</span>
      </a>""" for t in TOOLS if t["slug"] != "youtube-money")

    featured_benchmark_slugs = {
        "youtube-100k-views-earnings", "youtube-finance-vs-gaming-rpm",
        "llm-api-cost-1m-tokens-compared", "gemini-3-5-flash-lite-pricing",
        "freelance-rate-for-100k-income", "creator-sponsorship-pricing-guide",
        "micro-saas-10k-mrr-math", "creator-1000-per-month-roadmap",
    }
    featured_benchmark_cards = [card for b, card in zip(BENCHMARK_PAGES, benchmark_cards) if b["slug"] in featured_benchmark_slugs]

    home_body = f"""
    <section class="rounded-3xl bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 border border-slate-800 p-6 sm:p-10 mb-8">
      <div class="inline-block px-3 py-1 rounded-full bg-sky-500/15 border border-sky-500/30 text-sky-300 text-xs font-bold mb-3">100% Free · Instant Client-Side Calculators</div>
      <h1 class="text-3xl sm:text-5xl font-black text-white leading-tight mb-3">Smart Calculators for <span class="accent-grad">AI Builders &amp; Creators</span></h1>
      <p class="text-sm sm:text-base text-slate-300 max-w-2xl">Estimate YouTube RPM income, compare 2026 AI API token costs, price your freelance services, and model SaaS growth in seconds.</p>
    </section>
    <section class="mb-10">{youtube_tool_html("h2")}<p class="text-center mt-4"><a href="/tools/youtube-money.html" class="text-xs font-bold text-sky-400 hover:underline">Open the full YouTube RPM calculator page →</a></p></section>
    <section class="mb-10"><h2 class="text-xl sm:text-2xl font-black text-white mb-5">More Interactive Calculators</h2><div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">{tool_cards}</div></section>
    <section class="mb-10"><div class="flex items-center justify-between mb-5"><h2 class="text-xl sm:text-2xl font-black text-white">Latest Monetization &amp; AI Cost Guides</h2><a href="/guides.html" class="text-xs font-bold text-sky-400 hover:underline">View All →</a></div><div class="grid grid-cols-1 md:grid-cols-2 gap-5">{"".join(article_cards[:4])}</div></section>
    {GUMROAD_CTA_HTML}
    <section><div class="flex items-center justify-between mb-4"><h2 class="text-xl sm:text-2xl font-black text-white">2026 Creator, AI &amp; 1099 Tax Benchmarks</h2><a href="/benchmarks.html" class="text-xs font-bold text-sky-400 hover:underline whitespace-nowrap ml-4">View all 20 →</a></div><div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">{"".join(featured_benchmark_cards)}</div><p class="text-sm text-slate-400 mt-5">Shorts or long-form? See the exact math in <a href="/articles/youtube-shorts-vs-long-form-revenue-1000-month-2026-12-08.html" class="text-sky-400 hover:underline font-semibold">YouTube Shorts vs long-form revenue: views needed to make $1,000/month</a>.</p></section>"""

    (DIST / "index.html").write_text(render_page("Free AI, Creator & Freelance Calculators", "Interactive calculators for YouTube RPM, AI API token costs, freelance pricing, and SaaS unit economics.", home_body, "/"), encoding="utf-8")
    (DIST / "guides.html").write_text(render_page("Creator & AI Monetization Guides", "Actionable data-driven guides for creators, freelancers, and AI builders.", f'<h1 class="text-3xl font-black text-white mb-6">All Guides</h1><div class="grid grid-cols-1 md:grid-cols-2 gap-5">{"".join(article_cards)}</div>', "/guides.html"), encoding="utf-8")

    benchmark_index_sections = []
    for cluster in dict.fromkeys(b["cluster"] for b in BENCHMARK_PAGES):
        cluster_cards = "".join(f"""
          <a href="/benchmarks/{b['slug']}.html" class="rounded-xl bg-slate-900/80 border border-slate-800 hover:border-emerald-400/60 p-4 transition-all block">
            <div class="text-sm font-bold text-white leading-snug mb-1.5">{html.escape(b['title'])}</div>
            <p class="text-xs text-slate-400 leading-relaxed">{html.escape(b['desc'])}</p>
          </a>""" for b in BENCHMARK_PAGES if b["cluster"] == cluster)
        benchmark_index_sections.append(f'<section class="mb-10"><h2 class="text-xl sm:text-2xl font-black text-white mb-4">{html.escape(cluster)}</h2><div class="grid grid-cols-1 sm:grid-cols-2 gap-3.5">{cluster_cards}</div></section>')
    benchmarks_body = f"""
    <h1 class="text-3xl sm:text-4xl font-black text-white mb-3">2026 Creator, AI &amp; 1099 Tax Benchmarks</h1>
    <p class="text-sm sm:text-base text-slate-300 leading-relaxed max-w-3xl mb-10">All {len(BENCHMARK_PAGES)} benchmark guides: modelled 2026 ranges for YouTube RPM earnings, AI API costs, freelance pricing, and SaaS unit economics. Each guide shows its assumptions and links to the matching calculator so you can run your own numbers.</p>
    {"".join(benchmark_index_sections)}"""
    (DIST / "benchmarks.html").write_text(render_page("2026 Creator, AI & 1099 Tax Benchmarks", "All 20 benchmark guides on YouTube RPM earnings, AI API costs, freelance pricing, and SaaS unit economics, with assumptions and matching calculators.", benchmarks_body, "/benchmarks.html"), encoding="utf-8")

    legal = {
        'methodology.html': ('Methodology & Data Sources', 'How AICreatorCalcs calculators and benchmarks are prepared, which official sources they check against, and how dates and corrections are handled.', methodology_body()),
        'about.html': ('About AICreatorCalcs', 'Who operates AICreatorCalcs, what its calculators cover, and how its creator and AI cost benchmarks are prepared.', "<h1 class='text-3xl sm:text-4xl font-black text-white mb-4'>About AICreatorCalcs</h1><p class='text-slate-300 leading-relaxed mb-4'>AICreatorCalcs is an independent, editor-operated reference site for creators, freelancers, and small AI product teams who need a quick sense-check before committing time or money. It brings together browser-based calculators for YouTube revenue, AI API usage, freelance pricing, SaaS unit economics, and compound growth, alongside practical guides that explain the assumptions behind the numbers.</p><p class='text-slate-300 leading-relaxed mb-4'>The site was created because creator income and AI running costs are often discussed with headline figures that hide the variables that matter: audience geography, watch format, token mix, billable hours, churn, taxes, and overhead. Our tools expose those inputs instead of presenting a single supposedly universal answer.</p><h2 class='text-xl font-extrabold text-white mt-8 mb-3'>How the numbers are prepared</h2><p class='text-slate-300 leading-relaxed mb-4'>Benchmarks are modelled from publicly available platform and vendor information, commonly reported creator revenue ranges, published API price schedules, and worked examples created for this site. Where a platform does not publish a fixed rate—YouTube RPM is the clearest example—we present planning ranges rather than pretending that a precise rate exists. API prices and model names can change quickly, so readers should confirm the current vendor price before signing a contract or setting a production budget.</p><p class='text-slate-300 leading-relaxed mb-4'>Guides are reviewed for arithmetic consistency and for whether the stated assumptions match the calculator being discussed. A benchmark is a starting point for a decision, not a promise of earnings, savings, or investment performance.</p><h2 class='text-xl font-extrabold text-white mt-8 mb-3'>Editorial independence</h2><p class='text-slate-300 leading-relaxed mb-4'>AICreatorCalcs is not operated by YouTube, Google, OpenAI, Anthropic, or any model provider mentioned in its guides. Some outbound links may be affiliate links or links to digital products; those relationships are disclosed on the relevant page and do not change the arithmetic in a calculator.</p><p class='text-slate-300 leading-relaxed mb-4'>Corrections are welcome, particularly when a vendor changes pricing or a platform changes its monetisation rules. Please use the contact page and include the page address and the source for the correction.</p>"),
        'privacy.html': ('Privacy Policy', 'How AICreatorCalcs handles calculator inputs, hosting logs, cookies, affiliate links, and possible future advertising.', '<h1 class=\'text-3xl sm:text-4xl font-black text-white mb-4\'>Privacy Policy</h1><p class=\'text-slate-300 leading-relaxed mb-4\'><strong>Last updated: 30 December 2026.</strong> This policy explains what information AICreatorCalcs collects, what it does not collect, and the choices available to visitors.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Calculator inputs</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>The calculators on this site run in your browser. Figures you type into a YouTube, token-cost, freelance-rate, SaaS, or compound-growth tool are used to produce the result on your device and are not submitted to an AICreatorCalcs account or database. We do not ask visitors to create an account to use the free tools.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Hosting and technical logs</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>Like most websites, our hosting and content-delivery providers may process technical information needed to deliver and protect the site, such as IP address, browser type, requested page, referring page, and the time of a request. This information may be used for security, abuse prevention, troubleshooting, and aggregate traffic measurement. We do not sell personal information.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Cookies and future advertising</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>Advertising, including Google AdSense, is not currently enabled on this site. AICreatorCalcs may apply to display advertising, including Google AdSense, to support the free calculators. If ads are enabled in the future, third-party vendors, including Google, may use cookies or similar technologies (including advertising cookies) to serve and measure ads based on a visitor’s prior visits to this or other websites, and Google and other advertising partners may collect data such as IP address, device and browser information, and pages visited for ad serving, measurement, and fraud prevention. We would update this policy before or when such advertising is switched on.</p><p class=\'text-slate-300 leading-relaxed mb-4\'>If personalised advertising is enabled, visitors will be able to opt out of personalised advertising and manage Google ad personalisation through <a class="text-sky-400 hover:underline" href="https://adssettings.google.com/" rel="noopener noreferrer">Google Ad Settings</a>, and may also be able to opt out of some third-party vendors’ use of cookies for personalised advertising at <a class="text-sky-400 hover:underline" href="https://www.aboutads.info/choices/" rel="noopener noreferrer">aboutads.info</a>. Information about how Google uses data from partner sites is available in <a class="text-sky-400 hover:underline" href="https://policies.google.com/technologies/partner-sites" rel="noopener noreferrer">Google’s partner-sites policy</a>. You can also block or delete cookies in your browser, although some site features may then behave differently.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>External and affiliate links</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>Some pages link to software, marketplaces, or digital products. When you follow an external link, that provider’s privacy policy applies. Affiliate links may allow the destination to recognise that a visit came from AICreatorCalcs so that a commission can be attributed; they do not give us your payment-card details.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Email, retention, and your choices</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>If you email us, we use your address and message to respond and to maintain a record of corrections or support requests. Please do not send passwords, payment-card numbers, tax documents, or other sensitive records. Depending on where you live, you may have rights to request access to, correction of, or deletion of personal information we hold. Contact <a class="text-sky-400 hover:underline" href="mailto:contact@aicreatorcalcs.com">contact@aicreatorcalcs.com</a> to make a request.</p><p class=\'text-slate-300 leading-relaxed mb-4\'>We may update this policy when the site’s tools, advertising, or legal obligations change. The date at the top will be revised when a material update is published.</p>'),
        'terms.html': ('Terms of Service', 'Terms for using AICreatorCalcs calculators, benchmarks, and guides.', '<h1 class=\'text-3xl sm:text-4xl font-black text-white mb-4\'>Terms of Service</h1><p class=\'text-slate-300 leading-relaxed mb-4\'><strong>Last updated: 20 December 2026.</strong> By using AICreatorCalcs, you agree to these terms. If you do not agree, please do not use the site.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Estimates, not professional advice</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>Calculator results and benchmark figures are educational estimates based on the inputs and assumptions shown. They are not financial, investment, accounting, legal, or tax advice, and they do not guarantee creator revenue, API costs, client demand, or business profitability. Confirm current platform rules and vendor prices, and consult a qualified professional before making a material financial or tax decision.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Acceptable use</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>You may use the calculators and read the guides for personal or internal business planning. You must not attempt to disrupt the site, bypass security controls, scrape it in a way that imposes unreasonable load, misrepresent its results as audited figures, or use its content to create a misleading competing copy. Brief quotations with clear attribution and a link back are welcome.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Third-party services</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>Links to platforms, software providers, marketplaces, and digital products are provided for convenience. We do not control those services and are not responsible for their pricing, availability, content, or policies. A link or affiliate relationship is not an endorsement of every claim made by the destination.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Availability and liability</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>We aim to keep the tools accurate and available, but the site is provided “as is” without warranties that every figure is current or error-free. To the extent permitted by law, AICreatorCalcs is not liable for losses arising from reliance on an estimate or from temporary unavailability. Nothing in these terms limits liability that cannot legally be limited.</p><h2 class=\'text-xl font-extrabold text-white mt-8 mb-3\'>Changes</h2><p class=\'text-slate-300 leading-relaxed mb-4\'>We may revise tools, benchmarks, and these terms as platforms and prices change. Continued use after an update means the revised terms apply to that later use. Questions can be sent to <a class="text-sky-400 hover:underline" href="mailto:contact@aicreatorcalcs.com">contact@aicreatorcalcs.com</a>.</p>'),
        'disclaimer.html': ('Affiliate Disclosure', 'How affiliate links and digital-product recommendations work on AICreatorCalcs.', "<h1 class='text-3xl sm:text-4xl font-black text-white mb-4'>Affiliate Disclosure</h1><p class='text-slate-300 leading-relaxed mb-4'>Some links on AICreatorCalcs may be affiliate links to software, marketplaces, or creator tools, and some may lead to digital products sold by the site operator. If you buy through an affiliate link, we may earn a commission at no additional cost to you.</p><p class='text-slate-300 leading-relaxed mb-4'>Affiliate relationships do not determine calculator formulas or benchmark ranges. Readers should compare alternatives, check current pricing and renewal terms, and decide based on their own workflow rather than on a commission relationship. Prices and product features can change after a guide is published.</p>"),
        'contact.html': ('Contact Us', 'Contact AICreatorCalcs about calculator corrections, pricing updates, and tool requests.', '<h1 class=\'text-3xl sm:text-4xl font-black text-white mb-4\'>Contact Us</h1><p class=\'text-slate-300 leading-relaxed mb-4\'>For corrections, updated vendor pricing, broken links, or requests for a new calculator, email <a class="text-sky-400 hover:underline" href="mailto:contact@aicreatorcalcs.com"><strong>contact@aicreatorcalcs.com</strong></a>.</p><p class=\'text-slate-300 leading-relaxed mb-4\'>Please include the page address, the figure or statement you believe is wrong, and a source we can verify. That helps us distinguish a genuine pricing change from a difference in assumptions.</p><p class=\'text-slate-300 leading-relaxed mb-4\'>We read correction requests, but we cannot provide personalised tax, investment, or business advice by email. Please do not send passwords, payment details, identity documents, or confidential client data.</p>'),
    }
    for fname, (lt, ld, lb) in legal.items():
        (DIST / fname).write_text(render_page(lt, ld, f"<div class='max-w-3xl mx-auto'>{lb}</div>", f"/{fname}"), encoding="utf-8")

    write_site_infrastructure()
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (DIST / "ads.txt").write_text("# Paste your Google AdSense pub-XXXXXXXXXXXXXXXX line here once approved\n", encoding="utf-8")
    (DIST / "rss.xml").write_text(build_rss(rss_items), encoding="utf-8")
    sitemap_items = "\n".join(f"  <url><loc>{u}</loc></url>" for u in sorted({normalize_url(u) for u in urls}))
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n', encoding="utf-8")
    print(f"Built 5 calculators + {len(BENCHMARK_PAGES)} benchmarks + {len(articles)} guides + {len(rss_items)} Pin PNGs + rss.xml into dist/")


if __name__ == "__main__":
    build()