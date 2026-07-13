"""
Example usage of LeadHunter AI
"""
from app.models import SearchFilters
from app.search import parse_query, OSMSearcher, GoogleMapsSearcher
from app.search.web_enrichment import enrich_leads
from app.analysis import WebsiteAnalyzer, LeadScorer
from app.insights import InsightGenerator, ContactStrategyGenerator
from app.dashboard.metrics import calculate_metrics

# Example 1: Natural language
filters = parse_query("Restaurants in Paris with outdated websites")
print("Parsed filters:", filters)

# Example 2: Manual filters
filters = SearchFilters(
    business_type="Restaurants",
    city="Paris",
    country="France",
    radius_km=5,
    num_leads=10,
    min_rating=4.0,
    min_reviews=10
)

print(f"Searching {filters.business_type} in {filters.get_location_query()}...")

# Try Google API if key present, else OSM
searcher = GoogleMapsSearcher()
leads = []
if searcher.is_available():
    leads = searcher.search(filters)

if len(leads) < filters.num_leads:
    osm = OSMSearcher()
    osm_leads = osm.search(filters)
    leads.extend(osm_leads)

leads = leads[:filters.num_leads]

# Enrich + Analyze
leads = enrich_leads(leads, max_enrich=5)

analyzer = WebsiteAnalyzer()
scorer = LeadScorer()
insight_gen = InsightGenerator()
contact_gen = ContactStrategyGenerator()

for lead in leads:
    lead.website_analysis = analyzer.analyze(lead.website_url)
    lead.lead_score = scorer.score(lead)
    insight_gen.enrich_lead(lead)
    contact_gen.enrich_lead(lead)

leads.sort(key=lambda x: x.lead_score.total_score if x.lead_score else 0, reverse=True)

metrics = calculate_metrics(leads)
print(metrics)

for lead in leads[:3]:
    print(f"\n=== {lead.business_name} ===")
    print(f"Score: {lead.lead_score.total_score} Priority: {lead.lead_score.priority}")
    print(f"Insight: {lead.ai_insight}")
    print(f"Recommended: {lead.recommended_services}")
    print(f"Email: {lead.contact_strategy.cold_email[:200]}...")
