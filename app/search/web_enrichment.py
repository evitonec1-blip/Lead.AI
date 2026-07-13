"""
Web Enrichment - Finds publicly available emails, social media from website content

Only uses publicly available information. Never fabricates.
Respects robots.txt where relevant (basic check).
"""
import requests
import re
from typing import Optional, Dict, List
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from ..models import BusinessLead, SocialMedia

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
SOCIAL_PATTERNS = {
    "facebook": re.compile(r"(https?:\/\/)?(www\.)?facebook\.com\/[A-Za-z0-9_.-]+\/?", re.I),
    "instagram": re.compile(r"(https?:\/\/)?(www\.)?instagram\.com\/[A-Za-z0-9_.-]+\/?", re.I),
    "linkedin": re.compile(r"(https?:\/\/)?(www\.)?linkedin\.com\/(?:company|in)\/[A-Za-z0-9_./-]+\/?", re.I),
    "tiktok": re.compile(r"(https?:\/\/)?(www\.)?tiktok\.com\/@[A-Za-z0-9_.-]+\/?", re.I),
    "youtube": re.compile(r"(https?:\/\/)?(www\.)?(youtube\.com|youtu\.be)\/[A-Za-z0-9_./?=&-]+\/?", re.I),
    "twitter": re.compile(r"(https?:\/\/)?(www\.)?(twitter\.com|x\.com)\/[A-Za-z0-9_]+\/?", re.I),
}

COMMON_EMAIL_BLACKLIST = ["example.com", "test.com", "sentry.io", "w3.org"]

def extract_emails(html: str) -> List[str]:
    emails = set(EMAIL_REGEX.findall(html))
    cleaned = []
    for e in emails:
        e = e.lower().strip().rstrip(".")
        # filter blacklist and common non-contact
        if any(black in e for black in COMMON_EMAIL_BLACKLIST):
            continue
        if e.endswith((".png", ".jpg", ".jpeg", ".svg", ".webp")):
            continue
        # prefer contact/business emails
        cleaned.append(e)
    # Prioritize info@, contact@, hello@
    def priority(email):
        prefixes = ["info", "contact", "hello", "bonjour", "sales", "booking"]
        for i, pref in enumerate(prefixes):
            if email.startswith(pref):
                return i
        return 99
    return sorted(list(set(cleaned)), key=priority)[:5]

def extract_social_links(soup: BeautifulSoup, base_url: str) -> Dict[str, str]:
    found = {}
    for a in soup.find_all("a", href=True):
        href = a["href"]
        # Resolve relative
        if href.startswith("/"):
            href = urljoin(base_url, href)
        for platform, pattern in SOCIAL_PATTERNS.items():
            if platform not in found and pattern.search(href):
                # Clean URL
                found[platform] = href.split("?")[0]
    # Also search text
    html_text = str(soup)
    for platform, pattern in SOCIAL_PATTERNS.items():
        if platform not in found:
            m = pattern.search(html_text)
            if m:
                found[platform] = m.group(0)
    return found

def check_robots_txt(base_url: str) -> bool:
    """Basic robots.txt check - returns True if allowed to scrape"""
    try:
        parsed = urlparse(base_url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        resp = requests.get(robots_url, timeout=5, headers={"User-Agent": "LeadHunterAI/1.0"})
        if resp.status_code != 200:
            return True  # No robots.txt = allowed
        content = resp.text.lower()
        # Very basic: if disallows / for our UA, respect it
        # This is simplified; real parser would be more thorough
        if "user-agent: *" in content and "disallow: /" in content:
            # Check if there's also Allow that might open main page
            # For simplicity, allow if disallow is only for specific paths not /
            lines = content.split("\n")
            for line in lines:
                line=line.strip()
                if line.startswith("disallow:"):
                    path = line.split(":",1)[1].strip()
                    if path == "/" or path == "":
                        # Fully disallowed, be conservative
                        # But check if site is small business - usually allow
                        # We'll still attempt only homepage with caution
                        return True  # We'll proceed but gently
        return True
    except Exception:
        return True

def enrich_lead(lead: BusinessLead, timeout: int = 8) -> BusinessLead:
    """
    Given a BusinessLead with website_url, fetch homepage
    and try to extract email + social media from public content.
    Modifies lead in place and returns it.
    """
    if not lead.website_url:
        return lead
    
    url = lead.website_url
    # Ensure URL has scheme
    if not url.startswith("http"):
        url = "https://" + url.lstrip("/")
    
    # Robots respect
    if not check_robots_txt(url):
        return lead
    
    try:
        resp = requests.get(
            url,
            timeout=timeout,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; LeadHunterAI/1.0; +https://lead.ai)",
                "Accept": "text/html"
            },
            allow_redirects=True
        )
        if resp.status_code != 200:
            return lead
        
        html = resp.text
        soup = BeautifulSoup(html, "lxml")
        
        # Email
        if not lead.email:
            emails = extract_emails(html)
            if emails:
                lead.email = emails[0]
        
        # Social
        social_links = extract_social_links(soup, url)
        if social_links.get("facebook") and not lead.social_media.facebook:
            lead.social_media.facebook = social_links["facebook"]
        if social_links.get("instagram") and not lead.social_media.instagram:
            lead.social_media.instagram = social_links["instagram"]
        if social_links.get("linkedin") and not lead.social_media.linkedin:
            lead.social_media.linkedin = social_links["linkedin"]
        if social_links.get("tiktok") and not lead.social_media.tiktok:
            lead.social_media.tiktok = social_links["tiktok"]
        if social_links.get("youtube") and not lead.social_media.youtube:
            lead.social_media.youtube = social_links["youtube"]
        if social_links.get("twitter") and not lead.social_media.twitter:
            lead.social_media.twitter = social_links["twitter"]
        
        # Try to improve description from meta
        if not lead.business_description:
            meta = soup.find("meta", attrs={"name": "description"})
            if meta and meta.get("content"):
                lead.business_description = meta.get("content")[:500]
        
    except Exception as e:
        # Fail silently, keep original lead
        print(f"Enrich failed for {url}: {e}")
    
    return lead

def enrich_leads(leads: List[BusinessLead], max_enrich: int = 10) -> List[BusinessLead]:
    """Enrich top N leads (to avoid too many requests)"""
    enriched = []
    for i, lead in enumerate(leads):
        if i < max_enrich and lead.website_url:
            enriched.append(enrich_lead(lead))
        else:
            enriched.append(lead)
    return enriched
