# B2B Lead Discovery - Crawler Config

# Seed URLs to start crawling
SEED_URLS = [
    "https://stripe.com/", # Sample Fintech
]

# Keywords for scoring page text
KEYWORDS = ["inventory", "logistics", "warehouse", "ai"]

# Crawl limits
MAX_PAGES = 2     # Max total pages to crawl before stopping
TOP_K_LINKS = 2   # Max links to pick from each page (K=3-5)

# Scorer Agent Logistics
POSITIVE_URL_KEYWORDS = ["company", "about", "product"]
NEGATIVE_URL_KEYWORDS = ["blog", "privacy", "login"]

COMPANY_TERMS = ["company", "inc", "ltd"]

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
]

CRAWL_DELAY = 0.5 # Delay in seconds to avoid rate limits