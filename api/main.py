"""
FastAPI Backend for LeadHunter AI
"""
from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
import io
import os
from datetime import datetime

from app.models import SearchFilters, BusinessLead, DashboardMetrics, SearchResult
from app.search import GoogleMapsSearcher, OSMSearcher, parse_query
from app.search.web_enrichment import enrich_leads
from app.analysis import WebsiteAnalyzer, LeadScorer
from app.insights import InsightGenerator, ContactStrategyGenerator
from app.dashboard.metrics import calculate_metrics
from app.export import Exporter

app = FastAPI(
    title="LeadHunter AI API",
    description="Autonomous AI for finding high-quality web design leads from Google Maps + public data",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for demo (in production use DB)
search_cache = {}

class NaturalSearchRequest(BaseModel):
    query: str
    radius_km: int = 5
    num_leads: int = 25
    analyze: bool = True

class SearchRequest(BaseModel):
    business_type: str = "Restaurants"
    country: Optional[str] = None
    region: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    address: Optional[str] = None
    radius_km: int = 5
    num_leads: int = 25
    min_rating: Optional[float] = None
    min_reviews: Optional[int] = None
    has_website: str = "doesnt_matter"
    only_outdated: bool = False
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    analyze: bool = True
    enrich: bool = True

def orchestrate(filters: SearchFilters, analyze=True, enrich=True) -> SearchResult:
    leads: List[BusinessLead] = []
    
    # Search
    gmaps = GoogleMapsSearcher()
    if gmaps.is_available():
        leads = gmaps.search(filters)
    
    if len(leads) < filters.num_leads:
        osm = OSMSearcher()
        remaining = filters.num_leads - len(leads)
        orig = filters.num_leads
        filters.num_leads = remaining
        osm_leads = osm.search(filters)
        filters.num_leads = orig
        
        existing = {(l.business_name.lower(), (l.address or "")[:30].lower()) for l in leads}
        for ol in osm_leads:
            key = (ol.business_name.lower(), (ol.address or "")[:30].lower())
            if key not in existing:
                leads.append(ol)
    
    if enrich and leads:
        leads = enrich_leads(leads, max_enrich=10)
    
    if analyze and leads:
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
    
    result = SearchResult(leads=leads, metrics=metrics, filters=filters)
    search_cache[result.search_id] = result
    return result

@app.get("/")
def root():
    return {
        "name": "LeadHunter AI API",
        "version": "1.0.0",
        "endpoints": [
            "/search",
            "/search/natural",
            "/analyze",
            "/export/{search_id}?format=csv|json|md",
            "/dashboard/metrics",
            "/health"
        ],
        "docs": "/docs"
    }

@app.get("/health")
def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}

@app.post("/search", response_model=SearchResult)
def search(req: SearchRequest):
    filters = SearchFilters(
        business_type=req.business_type,
        country=req.country,
        region=req.region,
        city=req.city,
        postal_code=req.postal_code,
        address=req.address,
        radius_km=req.radius_km,
        num_leads=req.num_leads,
        min_rating=req.min_rating,
        min_reviews=req.min_reviews,
        has_website=req.has_website,
        only_outdated=req.only_outdated,
        latitude=req.latitude,
        longitude=req.longitude
    )
    try:
        result = orchestrate(filters, analyze=req.analyze, enrich=req.enrich)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/search/natural", response_model=SearchResult)
def natural_search(req: NaturalSearchRequest):
    filters = parse_query(req.query)
    filters.radius_km = req.radius_km
    filters.num_leads = req.num_leads
    try:
        result = orchestrate(filters, analyze=req.analyze, enrich=True)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/search/{search_id}", response_model=SearchResult)
def get_search(search_id: str):
    if search_id not in search_cache:
        raise HTTPException(status_code=404, detail="Search ID not found")
    return search_cache[search_id]

@app.post("/analyze")
def analyze_website(url: str):
    analyzer = WebsiteAnalyzer()
    result = analyzer.analyze(url)
    return result

@app.get("/export/{search_id}")
def export_search(search_id: str, format: str = Query(default="csv", enum=["csv","json","md","markdown","excel","xlsx","pdf"])):
    if search_id not in search_cache:
        raise HTTPException(status_code=404, detail="Search ID not found")
    result = search_cache[search_id]
    leads = result.leads
    
    if format in ["csv"]:
        content = Exporter.to_csv(leads)
        return StreamingResponse(
            io.StringIO(content),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=leads_{search_id}.csv"}
        )
    elif format in ["json"]:
        content = Exporter.to_json(leads)
        return StreamingResponse(
            io.StringIO(content),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=leads_{search_id}.json"}
        )
    elif format in ["md","markdown"]:
        content = Exporter.to_markdown(leads)
        return StreamingResponse(
            io.StringIO(content),
            media_type="text/markdown",
            headers={"Content-Disposition": f"attachment; filename=leads_{search_id}.md"}
        )
    elif format in ["excel","xlsx"]:
        import tempfile
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
        tmp.close()
        Exporter.to_excel(leads, tmp.name)
        return FileResponse(tmp.name, filename=f"leads_{search_id}.xlsx", media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    elif format in ["pdf"]:
        import tempfile
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        tmp.close()
        Exporter.to_pdf(leads, tmp.name, result)
        return FileResponse(tmp.name, filename=f"leads_{search_id}.pdf", media_type="application/pdf")
    else:
        raise HTTPException(status_code=400, detail="Unsupported format")

@app.get("/dashboard/metrics")
def dashboard_examples():
    # Return sample metrics structure
    return {
        "message": "Use POST /search to get metrics",
        "sample_metrics": {
            "businesses_found": 25,
            "qualified_leads": 18,
            "average_website_score": 32.5,
            "average_lead_score": 72.3,
            "businesses_without_websites": 8,
            "businesses_needing_redesign": 12,
            "average_google_rating": 4.3,
            "top_categories": {"Restaurants": 10, "Hotels": 5},
            "top_cities": {"Paris": 15},
            "total_very_high_priority": 5
        }
    }

@app.get("/business-types")
def business_types():
    return {
        "types": [
            "Restaurants", "Bakeries", "Hotels", "Dentists", "Doctors", "Lawyers",
            "Car Rental", "Car Dealerships", "Real Estate Agencies", "Construction Companies",
            "Insurance Agencies", "Gyms", "Hair Salons", "Beauty Centers", "Medical Clinics",
            "Schools", "Universities", "Coffee Shops", "Furniture Stores", "Pharmacies",
            "Veterinarians", "Architects", "Travel Agencies", "Logistics Companies",
            "Accounting Firms", "Marketing Agencies", "Manufacturers", "Resorts"
        ]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
