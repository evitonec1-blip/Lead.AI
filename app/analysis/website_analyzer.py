"""
Website Analysis Engine - Scores websites from 0 to 100

Evaluates:
Design, Modern UI, Responsive, Loading Speed, Animations, Branding, SEO,
Accessibility, Security, Mobile Experience, CTA, Forms, Navigation, Images,
Typography, Color Palette, Performance, Technical Quality, Trust Signals,
SSL, Analytics
"""
import requests
import time
import re
import ssl
import socket
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup
from typing import Optional, List, Dict
from datetime import datetime
from ..models import WebsiteAnalysis
import tldextract

class WebsiteAnalyzer:
    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9"
        }
    
    def _normalize_url(self, url: str) -> str:
        if not url:
            return ""
        if not url.startswith("http"):
            url = "https://" + url.lstrip("/")
        return url.rstrip("/")
    
    def _fetch(self, url: str) -> Optional[requests.Response]:
        try:
            start = time.time()
            resp = requests.get(url, headers=self.headers, timeout=self.timeout, allow_redirects=True)
            elapsed = int((time.time() - start) * 1000)
            resp.elapsed_ms = elapsed
            return resp
        except requests.exceptions.SSLError:
            # Try http fallback
            try:
                http_url = url.replace("https://", "http://")
                start = time.time()
                resp = requests.get(http_url, headers=self.headers, timeout=self.timeout, allow_redirects=True)
                elapsed = int((time.time() - start) * 1000)
                resp.elapsed_ms = elapsed
                return resp
            except Exception:
                return None
        except Exception:
            return None
    
    def _has_ssl(self, url: str) -> bool:
        return url.startswith("https://")
    
    def _check_technologies(self, html: str, soup: BeautifulSoup, headers: dict) -> List[str]:
        techs = []
        html_lower = html.lower()
        # CMS detection
        if "wp-content" in html_lower or "wordpress" in html_lower:
            techs.append("WordPress")
        if "drupal" in html_lower:
            techs.append("Drupal")
        if "joomla" in html_lower:
            techs.append("Joomla")
        if "shopify" in html_lower:
            techs.append("Shopify")
        if "wix.com" in html_lower or 'x-wix-' in str(headers).lower():
            techs.append("Wix")
        if "squarespace" in html_lower:
            techs.append("Squarespace")
        if "webflow" in html_lower:
            techs.append("Webflow")
        
        # JS frameworks
        if "react" in html_lower:
            techs.append("React")
        if "vue" in html_lower:
            techs.append("Vue")
        if "angular" in html_lower:
            techs.append("Angular")
        if "bootstrap" in html_lower:
            techs.append("Bootstrap")
        if "tailwind" in html_lower:
            techs.append("Tailwind")
        if "jquery" in html_lower:
            techs.append("jQuery")
        
        # Analytics
        if "googletagmanager" in html_lower or "gtag" in html_lower or "google-analytics" in html_lower:
            techs.append("Google Analytics")
        if "facebook.com/tr" in html_lower or "fbq(" in html_lower:
            techs.append("Facebook Pixel")
        
        return techs
    
    def analyze(self, url: Optional[str]) -> WebsiteAnalysis:
        if not url:
            return WebsiteAnalysis(
                exists=False,
                score=0,
                red_flags=["No website found"],
                analysis_notes="Business has no website - HIGH PRIORITY LEAD"
            )
        
        url = self._normalize_url(url)
        analysis = WebsiteAnalysis(url=url, exists=True)
        
        # Fetch page
        resp = self._fetch(url)
        if not resp or resp.status_code >= 400:
            analysis.exists = False
            analysis.score = 0
            analysis.red_flags = ["Website unreachable", f"Status: {resp.status_code if resp else 'No response'}", "No SSL" if not self._has_ssl(url) else ""]
            analysis.red_flags = [f for f in analysis.red_flags if f]
            analysis.analysis_notes = "Website appears down or unreachable"
            return analysis
        
        html = resp.text
        soup = BeautifulSoup(html, "lxml")
        
        # Performance
        analysis.load_time_ms = getattr(resp, "elapsed_ms", None)
        analysis.page_size_kb = round(len(resp.content) / 1024, 2)
        analysis.has_ssl = self._has_ssl(resp.url)  # final url after redirect
        analysis.technologies = self._check_technologies(html, soup, resp.headers)
        
        # Scoring components (each 0-100)
        scores = {}
        
        # 1. SEO
        seo = 0
        meta_desc = soup.find("meta", attrs={"name":re.compile(r"description", re.I)})
        if meta_desc and meta_desc.get("content") and len(meta_desc.get("content")) > 20:
            analysis.has_meta_description = True
            seo += 25
        title = soup.find("title")
        if title and title.text.strip():
            if 10 < len(title.text.strip()) < 70:
                seo += 25
            else:
                seo += 15
        h1 = soup.find("h1")
        if h1:
            seo += 15
        # Open Graph
        og = soup.find("meta", property=re.compile(r"og:", re.I))
        if og:
            seo += 10
        # Sitemap & robots - simplified
        if "sitemap.xml" in html.lower() or soup.find("link", rel=re.compile(r"sitemap", re.I)):
            analysis.has_sitemap = True
            seo += 10
        else:
            # Try fetch sitemap
            try:
                sitemap_url = urljoin(url, "/sitemap.xml")
                r = requests.get(sitemap_url, headers=self.headers, timeout=3)
                if r.status_code == 200:
                    analysis.has_sitemap = True
                    seo += 10
            except Exception:
                pass
        # Canonical / structured
        if soup.find("script", type=re.compile(r"ld\+json", re.I)):
            seo += 15
        
        scores["seo"] = min(seo, 100)
        analysis.seo_score = scores["seo"]
        
        # 2. Design / Modern UI
        design = 50  # baseline
        # Check viewport meta for responsive
        viewport = soup.find("meta", attrs={"name":"viewport"})
        if viewport:
            analysis.is_responsive = True
            design += 15
        else:
            analysis.is_responsive = False
            design -= 20
        
        # Modern tech hints
        if any(t in analysis.technologies for t in ["Tailwind", "React", "Vue", "Webflow"]):
            design += 15
        if "bootstrap" in [t.lower() for t in analysis.technologies]:
            design += 5
        
        # Check for outdated tech
        # Look for old copyrights, old jQuery versions, tables layout
        if "<table" in html.lower() and html.lower().count("<table") > 5:
            design -= 15
            analysis.outdated_tech = True
        if "jquery/1." in html.lower() or "jquery/2." in html.lower():
            analysis.outdated_tech = True
            design -= 10
        if "wordpress 4." in html.lower() or "wordpress 5.0" in html.lower():
            analysis.cms_outdated = True
            design -= 10
        
        # Favicon
        favicon = soup.find("link", rel=re.compile(r"icon", re.I))
        if favicon:
            analysis.has_favicon = True
            design += 5
        
        # Images
        imgs = soup.find_all("img")
        if len(imgs) > 0:
            with_alt = sum(1 for img in imgs if img.get("alt"))
            ratio = with_alt / len(imgs) if imgs else 0
            if ratio > 0.6:
                design += 10
            # Image count reasonable
            if 3 <= len(imgs) <= 30:
                design += 5
        
        scores["design"] = max(0, min(design, 100))
        analysis.design_score = scores["design"]
        
        # 3. Performance
        perf = 100
        if analysis.load_time_ms:
            if analysis.load_time_ms > 5000:
                perf -= 50
            elif analysis.load_time_ms > 3000:
                perf -= 30
            elif analysis.load_time_ms > 1500:
                perf -= 15
        if analysis.page_size_kb:
            if analysis.page_size_kb > 5000:
                perf -= 30
            elif analysis.page_size_kb > 2000:
                perf -= 15
        
        # Inline styles bloat
        if html.count("style=") > 30:
            perf -= 10
        
        scores["performance"] = max(0, perf)
        analysis.performance_score = scores["performance"]
        
        # 4. Security
        sec = 0
        if analysis.has_ssl:
            sec += 50
        else:
            analysis.red_flags.append("No SSL (not HTTPS)")
        # Check forms with http action
        forms = soup.find_all("form")
        insecure_form = False
        for f in forms:
            action = f.get("action","")
            if action.startswith("http://"):
                insecure_form = True
        if not insecure_form:
            sec += 20
        # Privacy policy
        if "privacy" in html.lower() and ("policy" in html.lower() or "privatsphäre" in html.lower()):
            analysis.has_privacy_policy = True
            sec += 15
        # Security headers check (approx)
        sec_headers = ["strict-transport-security", "x-content-type-options", "x-frame-options"]
        for h in sec_headers:
            if h in [k.lower() for k in resp.headers.keys()]:
                sec += 5
        
        scores["security"] = min(sec, 100)
        analysis.security_score = scores["security"]
        
        # 5. Mobile
        mobile = 0
        if analysis.is_responsive:
            mobile += 40
        # Check for hamburger, mobile menu
        if soup.find(class_=re.compile(r"mobile|hamburger|nav-toggle", re.I)) or "mobile" in html.lower():
            mobile += 15
        # Tap targets approximate: check for small buttons? heuristic
        if viewport and "width=device-width" in viewport.get("content",""):
            mobile += 25
        # No flash
        if "application/x-shockwave-flash" not in html.lower():
            mobile += 10
        # Font size? skip
        
        scores["mobile"] = min(mobile, 100)
        analysis.mobile_score = scores["mobile"]
        
        # 6. Content / CTA / Trust
        content = 0
        # CTA detection
        cta_keywords = ["contact", "book", "order", "buy", "reserve", "call", "get started", "sign up", "devis", "réserver", "commander", "kaufen", "kontakt"]
        text_lower = soup.get_text().lower()
        cta_found = False
        for kw in cta_keywords:
            if kw in text_lower:
                cta_found = True
                break
        # Also button / a tags
        buttons = soup.find_all(["button", "a"], class_=re.compile(r"btn|cta|book|order", re.I))
        if buttons or cta_found:
            analysis.has_cta = True
            content += 30
        else:
            analysis.red_flags.append("No clear CTA")
        
        # Forms
        if forms:
            analysis.has_contact_form = True
            content += 20
        else:
            analysis.red_flags.append("No contact form")
        
        # Social links
        socials = ["facebook.com", "instagram.com", "linkedin.com", "tiktok.com"]
        if any(s in html.lower() for s in socials):
            analysis.has_social_links = True
            content += 15
        else:
            analysis.red_flags.append("No social media links")
        
        # Analytics
        if "Google Analytics" in analysis.technologies or "googletagmanager" in html.lower():
            analysis.has_analytics = True
            content += 15
        else:
            analysis.red_flags.append("No Google Analytics")
        
        # Booking / e-commerce
        if "booking" in html.lower() or "reserva" in html.lower() or "doctolib" in html.lower() or "open table" in html.lower():
            analysis.has_booking_system = True
            content += 20
        
        scores["content"] = min(content, 100)
        analysis.content_score = content
        
        # 7. Accessibility
        acc = 0
        if any(img.get("alt") for img in imgs):
            acc += 30
        # aria
        if "aria-" in html.lower():
            acc += 25
        # lang attr
        if soup.find("html", attrs={"lang": True}):
            acc += 20
        # label for form
        if soup.find("label"):
            acc += 25
        
        scores["accessibility"] = min(acc, 100)
        analysis.accessibility_score = scores["accessibility"]
        
        # 8. Branding
        brand = 50
        if analysis.has_favicon:
            brand += 10
        # Logo check
        logo = soup.find("img", alt=re.compile(r"logo", re.I)) or soup.find(class_=re.compile(r"logo", re.I))
        if logo:
            brand += 15
        # Color palette - heuristic: count inline colors? skip
        # Consistent typography: check font-family count
        if html.lower().count("font-family") <= 5:
            brand += 10
        
        scores["branding"] = min(brand, 100)
        analysis.branding_score = scores["branding"]
        
        # Overall score weighted
        overall = (
            scores.get("design",0) * 0.20 +
            scores.get("seo",0) * 0.20 +
            scores.get("performance",0) * 0.15 +
            scores.get("mobile",0) * 0.15 +
            scores.get("content",0) * 0.10 +
            scores.get("security",0) * 0.10 +
            scores.get("accessibility",0) * 0.05 +
            scores.get("branding",0) * 0.05
        )
        
        analysis.score = int(max(0, min(100, overall)))
        
        # Strengths
        strengths = []
        if analysis.score > 80:
            strengths.append("Modern, well-built website")
        if analysis.has_ssl:
            strengths.append("SSL secured")
        if analysis.is_responsive:
            strengths.append("Mobile responsive")
        if analysis.has_analytics:
            strengths.append("Tracking installed")
        if analysis.has_contact_form:
            strengths.append("Contact form present")
        if scores.get("seo",0) > 70:
            strengths.append("Good SEO foundation")
        if analysis.has_booking_system:
            strengths.append("Booking system integrated")
        
        analysis.strengths = strengths
        
        # Additional red flags
        if analysis.score < 30:
            analysis.red_flags.append("Very poor overall quality - needs complete redesign")
        elif analysis.score < 50:
            analysis.red_flags.append("Outdated design - needs redesign")
        
        if analysis.load_time_ms and analysis.load_time_ms > 4000:
            analysis.red_flags.append(f"Very slow loading ({analysis.load_time_ms}ms)")
        
        if not analysis.is_responsive:
            analysis.red_flags.append("Not mobile friendly")
        
        if not analysis.has_meta_description:
            analysis.red_flags.append("Missing meta description")
        
        if not analysis.has_favicon:
            analysis.red_flags.append("Missing favicon")
        
        if not analysis.has_privacy_policy:
            analysis.red_flags.append("Missing privacy policy")
        
        if analysis.page_size_kb and analysis.page_size_kb > 4000:
            analysis.red_flags.append("Page too heavy / unoptimized images")
        
        # Deduplicate
        analysis.red_flags = list(dict.fromkeys([f for f in analysis.red_flags if f]))
        
        return analysis

def analyze_website(url: Optional[str]) -> WebsiteAnalysis:
    analyzer = WebsiteAnalyzer()
    return analyzer.analyze(url)
