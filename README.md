# 🎯 LeadHunter AI

**Autonomous AI specialized in finding high-quality web design & web development leads from Google Maps and publicly available business information.**

Think like both a sales expert and a UX/UI consultant. Never invent information – only use publicly available data.

---

## 🚀 Mission

Discover businesses that are likely to need a new website or website redesign and rank them by probability of becoming paying clients.

### Ideal For Web Agencies Selling:
- Website Design / Redesign
- Landing Pages, E-commerce, Booking Systems
- SEO & Google Business Optimization
- Brand Identity, Hosting, Maintenance
- CRM Integration, AI Chatbot, Lead Generation

---

## ✨ Features (Full Spec Implementation)

### 🔍 Search & Filters
- **Business Type:** Restaurants, Hotels, Dentists, Lawyers, Real Estate, Gyms, etc. (any Google Maps category)
- **Location:** Country, Region/State, City, Postal Code, lat/lng + Radius 1-100km
- **Number of Leads:** 10 to 500
- **Quality Filters:** Min rating, min reviews, has website (yes/no/doesn't matter), only outdated, only verified
- **AI Natural Language:** e.g. `"Restaurants in Paris with outdated websites"`, `"Dentists in Tunisia without websites"`, `"Hotels in Dubai with more than 200 reviews"`

### 📦 For Each Business Collect
- Business Name, Category, Google Rating, Review Count
- Address, Phone (public), Email (only if publicly available on website), Website URL, Google Maps URL, Lat/Lng
- Opening Hours, Years in Business, Owner Name (if public)
- Social Media: Facebook, Instagram, LinkedIn, TikTok
- Business Description, Latest Google Review
- Source labeling (Google Places API / OpenStreetMap)

### 🔎 Website Analysis (Score 0-100)
Evaluates: Design, Modern UI, Responsive, Loading Speed, Animations, Branding, SEO, Accessibility, Security, Mobile Experience, CTA, Forms, Navigation, Images, Typography, Color Palette, Performance, Technical Quality, Trust Signals, SSL, Analytics
- Sub-scores: design, SEO, performance, accessibility, security, mobile, branding, content
- Checks: responsive, SSL, favicon, meta description, analytics, social links, contact form, booking system, CTA, sitemap, privacy policy
- Tech detection: WordPress, Shopify, Wix, React, Vue, Bootstrap, GA, etc.

### 🚩 Red Flags Detection
Old design, broken links, 404, No SSL, very slow, not mobile friendly, No CTA, No booking, No contact form, Poor SEO, No meta, No favicon, Missing privacy, No Analytics, No social, Poor branding

### 📈 AI Sales Score
- **Lead Score (0-100)** – weighted: no website (+40), poor website, reviews, rating, growth, urgency
- **Probability:** Low / Medium / High / Very High
- **Urgency Score, Website Quality Score, Growth Potential**
- **Estimated Budget:** $ (<1k), $$ (1k-3k), $$$ (3k-10k), $$$$ (10k+)
- Prioritization: No website > Poor website > Many reviews > High rating > Premium market

### 💡 AI Insights (Personalized, Not Generic)
- "This restaurant has over 800 reviews but still uses a website built over 10 years ago."
- "The bakery ranks #2 in Google Maps but lacks online ordering."
- "This hotel has excellent reviews but no direct booking system."

### 🛠 AI Recommendations
Website Redesign, Landing Page, SEO, Google Business Optimization, Booking System, Online Ordering, E-commerce, Performance Optimization, Brand Identity, Hosting, Maintenance, CRM Integration, AI Chatbot, Lead Generation

### 💬 Contact Strategy
Generates for each lead:
- Cold Email (subject + body)
- LinkedIn Message
- Phone Script with objection handling
- SMS, WhatsApp Message, Instagram DM
- Personalized sales message using Business Name, Type, City, Website Issues, Reviews

### 📊 Dashboard Metrics
Businesses Found, Qualified Leads, Avg Website Score, Avg Lead Score, Without Websites, Needing Redesign, Avg Rating, Top Categories, Top Cities, Pipeline Value

### 📤 Export Options
CSV, Excel (2 sheets: overview + detailed), JSON, PDF Report (with metrics + top 20 analysis), Markdown, Google Sheets (via CSV)

---

## 🏗 Architecture

```
Lead.AI/
├── app/
│   ├── config.py              # Settings + OSM mapping
│   ├── models.py              # Pydantic models (BusinessLead, WebsiteAnalysis, LeadScore...)
│   ├── search/
│   │   ├── google_maps.py     # Google Places API (New) – if GOOGLE_PLACES_API_KEY set
│   │   ├── osm.py             # OpenStreetMap Overpass fallback – FREE, no key
│   │   ├── web_enrichment.py  # Email/social extraction from public website (respects robots.txt)
│   │   └── natural_language_filter.py # Parses "Restaurants in Paris with..."
│   ├── analysis/
│   │   ├── website_analyzer.py # Full site audit 0-100
│   │   ├── red_flags.py
│   │   └── scoring.py         # Lead scoring + budget estimation
│   ├── insights/
│   │   ├── generator.py       # AI insights, services, personalized message
│   │   └── contact_strategy.py# Email, LinkedIn, phone, WhatsApp...
│   ├── export/exporters.py    # csv, excel, json, pdf, md
│   ├── dashboard/
│   │   ├── metrics.py
│   │   └── app.py             # Streamlit dashboard
│   └── cli.py                 # CLI
├── api/main.py                # FastAPI backend
├── frontend/index.html + style.css + app.js # Static frontend
├── examples/sample_search.py
├── requirements.txt
├── .env.example
└── run.py
```

**Data Sources Priority:**
1. Google Places API (New) if `GOOGLE_PLACES_API_KEY` exists – official, ToS compliant
2. OpenStreetMap Overpass + Nominatim – free, open data, no key, respects usage policy
3. Website fetching for analysis – public HTML only, respects robots.txt basic check, no fabrication

---

## ⚡ Quickstart

### 1. Install
```bash
pip install -r requirements.txt
# or
pip install -e .
```

### 2. Configure (optional but recommended for Google Maps)
```bash
cp .env.example .env
# Edit .env:
# GOOGLE_PLACES_API_KEY=your_key_from_google_cloud_console
# See https://developers.google.com/maps/documentation/places/web-service/overview
```

**Without Google key:** System automatically uses OpenStreetMap (free) – works immediately.

### 3. Run CLI

Natural language:
```bash
python -m app.cli --query "Restaurants in Paris with outdated websites" --num 25 --export csv
```

Manual filters:
```bash
python -m app.cli --business-type "Dentists" --city Sousse --country Tunisia --radius 10 --num 50 --has-website no --export all
```

Examples:
```bash
python -m app.cli --business-type "Hotels" --city Dubai --country "United Arab Emirates" --min-reviews 200 --num 25
python -m app.cli --business-type "Bakeries" --city "Sousse" --radius 5 --num 25 --export excel --output bakeries_sousse.xlsx
```

### 4. Run API
```bash
uvicorn api.main:app --reload --port 8000
# Docs: http://localhost:8000/docs
```

Endpoints:
- `POST /search` – manual filters
- `POST /search/natural` – `{ "query": "Restaurants in Paris..." }`
- `GET /export/{search_id}?format=csv`
- `GET /business-types`

Example curl:
```bash
curl -X POST http://localhost:8000/search/natural \
  -H "Content-Type: application/json" \
  -d '{"query":"Restaurants in Paris with outdated websites","num_leads":10}'
```

### 5. Run Dashboard (Streamlit)
```bash
streamlit run app/dashboard/app.py --server.port 8501
# Open http://localhost:8501
```
Features: AI search box, filters, metrics, sortable table, detail view, outreach tabs, export buttons.

### 6. Run Static Frontend
Just open `frontend/index.html` in browser (expects API at localhost:8000) OR serve:
```bash
python -m http.server 3000 --directory frontend
# http://localhost:3000?demo
```

---

## 🧠 Scoring Logic Explained

**Lead Score (0-100):**
- **No website:** +40 base (highest opportunity)
- **Poor website (<50):** + (35 - quality*0.35) +10 bonus
- **Reviews:** 30+ reviews +5, 100+ +10, 200+ +15, 500+ +20
- **Rating:** 4.0+ +4, 4.3+ +7, 4.7+ +10
- **Growth potential (0-100):** based on reviews, rating, category, verified → adds 0-15
- **Urgency (0-100):** no site +60, score<20 +50, <40 +35, critical flags +10, hospitality no booking +15 → adds 0-25

**Budget:**
- Premium category (hotel, lawyer, dentist, construction, real estate...) + high reviews → $$$$ (10k+)
- Premium or 200+ reviews → $$$ (3k-10k)
- 50+ reviews → $$ (1k-3k)
- Small → $ (<1k)

**Priority:**
- >=85 Very High, >=65 High, >=40 Medium, else Low

---

## 📋 Output Table Columns
Business | Category | Location | Rating | Reviews | Website | Website Score | Lead Score | Priority | Recommended Service | Email | Phone | Google Maps | Notes (AI Insight)

---

## 🛡 Rules & Compliance
- Only publicly available information – no private data
- Never fabricate emails/phones – if not found, shows N/A
- Clearly distinguishes unavailable data
- Deduplicates by name+address
- Respects robots.txt (basic check) and OSM/Google ToS – uses official APIs only
- Emails extracted only from public website HTML if present
- No scraping of Google Maps against ToS – uses Places API or OSM

---

## 🧪 Testing
```bash
python tests/test_models.py
python examples/sample_search.py
```

---

## 🔧 Configuration Reference – `.env`

| Key | Purpose | Required |
|-----|---------|----------|
| `GOOGLE_PLACES_API_KEY` | Google Places API (New) – for richer results | No, fallback to OSM |
| `SERPAPI_KEY` | Future: SerpAPI alternative | No |
| `OPENAI_API_KEY` | Optional: enhance insights with LLM | No, uses templates |
| `OVERPASS_URL` | Overpass API endpoint | Default ok |
| `NOMINATIM_URL` | Geocoding endpoint | Default ok |

---

## 📌 Roadmap / Extensions
- [ ] Integrate SerpAPI for more Google Maps data (if user provides key)
- [ ] Lighthouse via Chrome headless for deeper perf scores
- [ ] Google Sheets direct push via API
- [ ] CRM integrations (HubSpot, Pipedrive)
- [ ] Automated email sequencing
- [ ] Screenshot of website for visual QA
- [ ] Competitor gap analysis

---

## 📄 License
MIT – Use for your agency freely. Provide your own Google API key for production.

---

## 💬 Generate Your First Leads Now

```bash
python -m app.cli --query "Restaurants in Paris without websites" --num 10
```

> **Sales Tip:** Start with businesses with 100+ reviews and no website – they have revenue, trust, but leak online customers daily. Your pitch writes itself.

Built with ❤️ for web agencies that hate cold calling unqualified leads.
