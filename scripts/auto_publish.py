import datetime
import json
import os
import re
import time
from pathlib import Path

from google import genai
from google.genai import types

DATA_FILE = Path("data/articles.json")
SUMMARY_FILE = Path("data/last_zh_summary.txt")

# Expanded 24-topic evergreen pool for US/UK high-RPM ($12-$25) creator & AI builder SEO
HIGH_RPM_TOPICS = [
    {"category": "YouTube Monetization", "topic": "Highest Paying YouTube Niches by RPM in 2026: Finance vs AI vs Gaming Breakdown"},
    {"category": "AI API Costs", "topic": "How to Cut LLM API Bills by 70% Using Flash-Lite Models and Prompt Caching"},
    {"category": "Freelance Pricing", "topic": "How to Set Your Freelance Hourly Rate in 2026 Without Undercharging for Taxes"},
    {"category": "SaaS Economics", "topic": "LTV to CAC Ratio Explained: How Many Paid Users Does a Micro-SaaS Need to Reach $5K MRR?"},
    {"category": "Creator Finance", "topic": "YouTube Shorts vs Long-Form Video Revenue: Exact Views Needed to Make $1,000/Month"},
    {"category": "AI Builders", "topic": "Building Zero-Server Automated Websites on GitHub Actions and Cloudflare: Real Cost Breakdown"},
    {"category": "Freelance Pricing", "topic": "Hourly Rate vs Value-Based Retainers: Which Makes More Money for Solo Consultants?"},
    {"category": "Creator Wealth", "topic": "Reinvesting AdSense and Affiliate Profits: How the 4% Rule Works for Digital Creators"},
    {"category": "AI API Costs", "topic": "Estimating Monthly Token Costs for AI Customer Support Bots and Content Pipelines"},
    {"category": "YouTube Monetization", "topic": "US vs Global Audience RPM: Why Geography Changes Your AdSense Income by 8x"},
    {"category": "Creator Taxes", "topic": "Quarterly Estimated Taxes for 1099 Creators & YouTubers: Exact Safe-Harbor Formula"},
    {"category": "Sponsorship Pricing", "topic": "How Much to Charge for a 60-Second YouTube Brand Integration in 2026 (CPM Benchmarks)"},
    {"category": "AI API Costs", "topic": "Batch API vs Real-Time Inference Pricing: Cutting Nightly AI Pipeline Spend in Half"},
    {"category": "Creator Finance", "topic": "LLC vs S-Corp for Solo Creators: The Exact Profit Threshold Where S-Corp Saves Tax"},
    {"category": "Digital Products", "topic": "Gumroad vs Lemon Squeezy vs Stripe Fees: Net Profit Math on $15 to $49 Templates"},
    {"category": "SaaS Economics", "topic": "Churn Rate Math for Bootstrapped Micro-SaaS: Why 8% Monthly Churn Caps Your MRR"},
    {"category": "Newsletter Business", "topic": "Substack vs Beehiiv Monetization Math: Sponsorships vs Paid Subscriptions at 10K Readers"},
    {"category": "Creator Taxes", "topic": "Home Office, Camera Gear & Software Write-Offs: What Solo Creators Can Legally Deduct"},
    {"category": "AI Builders", "topic": "Voice AI & Text-to-Speech API Unit Economics: Cost Per 10-Minute Podcast or Video"},
    {"category": "Freelance Pricing", "topic": "How to Price Fixed-Scope AI Automation Projects Without Scope Creep Eating Your Margin"},
    {"category": "YouTube Monetization", "topic": "Faceless YouTube Channels in 2026: Real Production Cost vs RPM Break-Even Analysis"},
    {"category": "Affiliate Marketing", "topic": "Recurring SaaS Affiliates vs One-Time Amazon Links: 12-Month Earnings Comparison"},
    {"category": "Creator Wealth", "topic": "Solo 401(k) vs SEP IRA for Self-Employed Creators: Maxing Tax-Deferred Contributions"},
    {"category": "AI API Costs", "topic": "Context Window Cost Traps: Why Long Chat Histories Quietly 5x Your Monthly API Bill"},
]

STOPWORDS = {
    "the", "and", "for", "with", "from", "into", "your", "that", "this", "what",
    "why", "how", "best", "top", "real", "full", "guide", "breakdown", "explained",
    "2025", "2026", "2027", "vs", "update", "new", "free", "complete", "ultimate",
    "in", "on", "to", "of", "a", "an", "is", "are", "do", "does", "you", "by", "or",
}


def normalize_tokens(text):
    cleaned = re.sub(r"[^a-z0-9\s]", " ", str(text).lower())
    return {w for w in cleaned.split() if len(w) > 1 and w not in STOPWORDS}


def is_duplicate_topic(candidate_title, existing_titles, threshold=0.5):
    cand_tokens = normalize_tokens(candidate_title)
    if not cand_tokens:
        return False
    for existing in existing_titles:
        ex_tokens = normalize_tokens(existing)
        if not ex_tokens:
            continue
        overlap = len(cand_tokens & ex_tokens)
        ratio = overlap / min(len(cand_tokens), len(ex_tokens))
        if ratio >= threshold:
            return True
    return False


def load_articles():
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY in GitHub Secrets.")

    articles = load_articles()
    existing_titles = [str(a.get("title", "")) for a in articles if isinstance(a, dict)]

    chosen = None
    for item in HIGH_RPM_TOPICS:
        if not is_duplicate_topic(item["topic"], existing_titles, threshold=0.45):
            chosen = item
            break

    today = datetime.date.today().isoformat()
    topic_hint = chosen["topic"] if chosen else f"A fresh, previously uncovered 2026 creator finance, sponsorship pricing, 1099 tax, or AI API unit-economics guide ({today})"
    category = chosen["category"] if chosen else "Creator Finance"
    recent_block = "\n".join(f"- {t}" for t in existing_titles[:35]) or "- (none yet)"

    client = genai.Client(api_key=api_key)
    prompt = f"""
You are the Editor-in-Chief of AICreatorCalcs.com, an authoritative English-language calculators and guides site for US/UK creators, freelancers, and AI developers.

Today's date: {today}
Category: {category}
Target Topic: {topic_hint}

Already Published Articles (STRICTLY DO NOT repeat, rephrase, or overlap with any of these):
{recent_block}

Write a deeply practical, original, AdSense-safe guide (800+ words total across sections) with realistic benchmarks and step-by-step formulas.
Return STRICT JSON:
{{
  "id": "seo-slug-{today}",
  "category": "{category}",
  "date": "{today}",
  "title": "High-CTR English SEO title (distinct from all already-published titles)",
  "excerpt": "2-sentence compelling meta description",
  "intro": "120+ word data-driven introduction",
  "sections": [
    {{"heading": "H2 Section 1", "body": "180+ word practical breakdown with concrete numbers"}},
    {{"heading": "H2 Section 2", "body": "180+ word worked example or comparison"}},
    {{"heading": "H2 Section 3", "body": "150+ word actionable mistakes to avoid & optimization steps"}}
  ],
  "faqs": [
    {{"q": "FAQ 1", "a": "Concise expert answer 1"}},
    {{"q": "FAQ 2", "a": "Concise expert answer 2"}},
    {{"q": "FAQ 3", "a": "Concise expert answer 3"}}
  ],
  "zh_summary": "120字内中文审核摘要"
}}
"""
    resp = None
    for attempt in range(1, 4):
        try:
            resp = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            break
        except Exception as e:
            err_msg = str(e)
            if "503" in err_msg or "UNAVAILABLE" in err_msg or "429" in err_msg:
                wait_s = attempt * 6
                print(f"[Attempt {attempt}/3] Gemini API busy ({err_msg[:120]}). Retrying in {wait_s}s...")
                time.sleep(wait_s)
            else:
                raise
    if resp is None:
        print("Gemini API temporarily unavailable after 3 attempts. Skipping today's new article so build_site.py can still deploy cleanly.")
        return

    new_art = json.loads(resp.text)
    if any(isinstance(a, dict) and a.get("id") == new_art.get("id") for a in articles):
        print("Duplicate slug skipped.")
        return
    if is_duplicate_topic(new_art.get("title", ""), existing_titles, threshold=0.55):
        print(f"Duplicate topic blocked: {new_art.get('title', '')}")
        return

    articles.insert(0, new_art)
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(articles, ensure_ascii=False, indent=2), encoding="utf-8")
    SUMMARY_FILE.write_text(f"### 新文章：{new_art['title']}\n\n{new_art['zh_summary']}\n", encoding="utf-8")
    print(f"Generated article: {new_art['id']}")


if __name__ == "__main__":
    main()