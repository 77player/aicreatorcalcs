import datetime
import email.utils
import html
import json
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


def generate_pin_image(out_path, badge, headline, subline, cards):
    W, H = 1000, 1500
    img = Image.new("RGB", (W, H), (11, 15, 25))
    draw = ImageDraw.Draw(img)

    draw.rectangle([(0, 0), (W, 18)], fill=(56, 189, 248))

    f_pill = load_font(28, bold=True)
    draw.rounded_rectangle([(80, 75), (700, 140)], radius=32, fill=(14, 34, 56), outline=(56, 189, 248), width=3)
    draw.text((112, 92), badge.upper()[:34], fill=(56, 189, 248), font=f_pill)

    f_h1 = load_font(64, bold=True)
    y = 185
    for line in textwrap.wrap(headline, width=20)[:3]:
        draw.text((80, y), line, fill=(255, 255, 255), font=f_h1)
        y += 80

    f_sub = load_font(32, bold=False)
    y += 14
    for line in textwrap.wrap(subline, width=40)[:2]:
        draw.text((80, y), line, fill=(148, 163, 184), font=f_sub)
        y += 44

    f_lbl = load_font(30, bold=True)
    f_val = load_font(52, bold=True)
    f_note = load_font(26, bold=False)
    cy = max(y + 42, 565)
    palette = [(56, 189, 248), (52, 211, 153), (129, 140, 248)]

    for idx, (label, val, note) in enumerate(cards[:3]):
        accent = palette[idx % len(palette)]
        draw.rounded_rectangle([(80, cy), (W - 80, cy + 210)], radius=28, fill=(19, 27, 44), outline=accent, width=3)
        draw.text((120, cy + 26), label[:36], fill=accent, font=f_lbl)
        draw.text((120, cy + 74), val[:26], fill=(255, 255, 255), font=f_val)
        draw.text((120, cy + 148), note[:46], fill=(148, 163, 184), font=f_note)
        cy += 240

    draw.rounded_rectangle([(80, H - 175), (W - 80, H - 75)], radius=24, fill=(56, 189, 248))
    f_cta = load_font(30, bold=True)
    cta_text = "Free Calculator -> AICreatorCalcs.com"
    bbox = draw.textbbox((0, 0), cta_text, font=f_cta)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((W - tw) // 2, H - 125 - th // 2 - 4), cta_text, fill=(11, 15, 25), font=f_cta)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    return out_path.stat().st_size


def render_page(title, desc, body_html, canonical_path="/", schema_json=None, og_image=None):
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
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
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


def youtube_tool_html():
    return """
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


def ai_token_tool_html():
    return """
    <section class="max-w-3xl mx-auto">
      <div class="inline-block px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold mb-3">AI DEVELOPER COST TOOL</div>
      <h1 class="text-2xl sm:text-4xl font-black text-white mb-2">AI API Token Cost Calculator (2026 Models)</h1>
      <p class="text-sm text-slate-400 mb-6">Calculate monthly and annual LLM API spend based on daily requests and average prompt/output token counts.</p>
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
      const MODELS = [['Gemini 3.5 Flash-Lite', 0.30, 2.50], ['Gemini 3.6 Flash', 0.75, 3.75], ['Frontier Flagship Tier', 2.00, 10.00], ['Heavy Reasoning Tier', 3.00, 15.00]];
      function calcAI() {
        const req = Math.max(0, Number(document.getElementById('ai-req').value) || 0);
        const inp = Math.max(0, Number(document.getElementById('ai-in').value) || 0);
        const out = Math.max(0, Number(document.getElementById('ai-out').value) || 0);
        const moIn = (req * inp * 30) / 1e6, moOut = (req * out * 30) / 1e6;
        document.getElementById('ai-tbody').innerHTML = MODELS.map(([name, pi, po]) => {
          const mo = moIn * pi + moOut * po;
          return `<tr><td class="p-3 font-bold text-white">${name}</td><td class="p-3 text-slate-400">$${pi.toFixed(2)} / $${po.toFixed(2)}</td><td class="p-3 text-emerald-400 font-bold">$${mo.toFixed(2)}</td><td class="p-3 text-sky-300 font-bold">$${(mo*12).toFixed(2)}</td></tr>`;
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


def build():
    articles = json.loads(DATA_FILE.read_text(encoding="utf-8")) if DATA_FILE.exists() else []
    for d in [DIST, DIST / "tools", DIST / "articles", DIST / "pins"]:
        d.mkdir(parents=True, exist_ok=True)

    urls = [f"{SITE_URL}/", f"{SITE_URL}/guides.html", f"{SITE_URL}/about.html", f"{SITE_URL}/privacy.html", f"{SITE_URL}/terms.html", f"{SITE_URL}/disclaimer.html", f"{SITE_URL}/contact.html"]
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
            title[:50],
            excerpt[:90],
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

        schema = {"@context": "https://schema.org", "@type": "Article", "headline": title, "datePublished": date_str, "author": {"@type": "Organization", "name": "AICreatorCalcs"}}
        art_body = f"""
        <article class="max-w-3xl mx-auto">
          <div class="text-xs text-sky-400 font-bold mb-2">{html.escape(cat)} · {html.escape(date_str)}</div>
          <h1 class="text-2xl sm:text-4xl font-black text-white leading-tight mb-4">{html.escape(title)}</h1>
          <p class="text-sm sm:text-base text-slate-300 leading-relaxed mb-5">{html.escape(intro)}</p>
          {"".join(sec_parts)}
          <h3 class="text-lg font-extrabold text-white mt-8 mb-3">Frequently Asked Questions</h3>
          <div class="space-y-3">{"".join(faq_parts)}</div>
        </article>"""
        (DIST / f"articles/{slug}.html").write_text(render_page(title, excerpt, art_body + GUMROAD_CTA_HTML, path, schema, og_image=pin_url), encoding="utf-8")

    tool_cards = "".join(f"""
      <a href="/tools/{t['slug']}.html" class="group rounded-2xl bg-slate-900 border border-slate-800 hover:border-sky-400/60 p-5 flex flex-col justify-between transition-all">
        <div>
          <span class="inline-block px-2.5 py-0.5 rounded bg-sky-500/15 text-sky-400 text-[11px] font-bold mb-2.5">{t['badge']}</span>
          <h2 class="text-base sm:text-lg font-extrabold text-white group-hover:text-sky-400 mb-2">{t['title']}</h2>
          <p class="text-xs sm:text-sm text-slate-400 leading-relaxed">{t['desc']}</p>
        </div>
        <span class="mt-4 text-xs font-extrabold text-emerald-400">Open Calculator →</span>
      </a>""" for t in TOOLS)

    home_body = f"""
    <section class="rounded-3xl bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 border border-slate-800 p-6 sm:p-10 mb-8">
      <div class="inline-block px-3 py-1 rounded-full bg-sky-500/15 border border-sky-500/30 text-sky-300 text-xs font-bold mb-3">100% Free · Instant Client-Side Calculators</div>
      <h1 class="text-3xl sm:text-5xl font-black text-white leading-tight mb-3">Smart Calculators for <span class="accent-grad">AI Builders &amp; Creators</span></h1>
      <p class="text-sm sm:text-base text-slate-300 max-w-2xl">Estimate YouTube RPM income, compare 2026 AI API token costs, price your freelance services, and model SaaS growth in seconds.</p>
    </section>
    <section class="mb-10"><h2 class="text-xl sm:text-2xl font-black text-white mb-5">Interactive Calculators</h2><div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">{tool_cards}</div></section>
    {GUMROAD_CTA_HTML}
    <section><div class="flex items-center justify-between mb-5"><h2 class="text-xl sm:text-2xl font-black text-white">Latest Monetization &amp; AI Cost Guides</h2><a href="/guides.html" class="text-xs font-bold text-sky-400 hover:underline">View All →</a></div><div class="grid grid-cols-1 md:grid-cols-2 gap-5">{"".join(article_cards[:4])}</div></section>"""

    (DIST / "index.html").write_text(render_page("Free AI, Creator & Freelance Calculators", "Interactive calculators for YouTube RPM, AI API token costs, freelance pricing, and SaaS unit economics.", home_body, "/"), encoding="utf-8")
    (DIST / "guides.html").write_text(render_page("Creator & AI Monetization Guides", "Actionable data-driven guides for creators, freelancers, and AI builders.", f'<h1 class="text-3xl font-black text-white mb-6">All Guides</h1><div class="grid grid-cols-1 md:grid-cols-2 gap-5">{"".join(article_cards)}</div>', "/guides.html"), encoding="utf-8")

    legal = {
        "about.html": ("About AICreatorCalcs", "<h1 class='text-2xl font-black mb-4'>About AICreatorCalcs</h1><p class='text-slate-300'>AICreatorCalcs provides free, transparent calculators and benchmarks for digital creators, freelancers, and AI developers worldwide.</p>"),
        "privacy.html": ("Privacy Policy", "<h1 class='text-2xl font-black mb-4'>Privacy Policy</h1><p class='text-slate-300'>All calculator inputs run locally in your browser. We use cookies and Google AdSense to fund free tools. You can manage personalized ads via Google Ad Settings.</p>"),
        "terms.html": ("Terms of Service", "<h1 class='text-2xl font-black mb-4'>Terms of Service</h1><p class='text-slate-300'>All calculator outputs are estimates for educational and planning purposes, not financial or tax advice.</p>"),
        "disclaimer.html": ("Affiliate Disclosure", "<h1 class='text-2xl font-black mb-4'>Affiliate Disclosure</h1><p class='text-slate-300'>Some links on AICreatorCalcs may be affiliate links to software or creator tools. We may earn a commission at no extra cost to you.</p>"),
        "contact.html": ("Contact Us", "<h1 class='text-2xl font-black mb-4'>Contact Us</h1><p class='text-slate-300'>Questions or tool requests? Email <strong>contact@aicreatorcalcs.com</strong>.</p>"),
    }
    for fname, (lt, lb) in legal.items():
        (DIST / fname).write_text(render_page(lt, lt, f"<div class='max-w-3xl mx-auto'>{lb}</div>", f"/{fname}"), encoding="utf-8")

    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (DIST / "ads.txt").write_text("# Paste your Google AdSense pub-XXXXXXXXXXXXXXXX line here once approved\n", encoding="utf-8")
    (DIST / "rss.xml").write_text(build_rss(rss_items), encoding="utf-8")
    sitemap_items = "\n".join(f"  <url><loc>{u}</loc></url>" for u in sorted(set(urls)))
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n', encoding="utf-8")
    print(f"Built 5 calculators + {len(articles)} guides + {len(rss_items)} Pin PNGs + rss.xml into dist/")


if __name__ == "__main__":
    build()