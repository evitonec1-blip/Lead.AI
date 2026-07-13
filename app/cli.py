"""
CLI for LeadHunter AI

Usage:
  python -m app.cli --business-type "Restaurants" --city Paris --country France --radius 5 --num 25 --export csv
  python -m app.cli --query "Restaurants in Paris with outdated websites" --num 25
"""
import argparse
import sys
import os
from typing import List
from .models import SearchFilters
from .search import GoogleMapsSearcher, OSMSearcher, parse_query
from .search.web_enrichment import enrich_leads
from .analysis import WebsiteAnalyzer, LeadScorer
from .insights import InsightGenerator, ContactStrategyGenerator
from .dashboard.metrics import calculate_metrics
from .export import Exporter
from .config import settings

def orchestrate_search(filters: SearchFilters, enrich: bool = True, analyze_websites: bool = True) -> List:
    print(f"🔍 Searching: {filters.business_type} in {filters.get_location_query()} radius {filters.radius_km}km, limit {filters.num_leads}")
    
    leads = []
    
    # Try Google Maps API first if available
    gmaps = GoogleMapsSearcher()
    if gmaps.is_available():
        print("→ Using Google Places API")
        leads = gmaps.search(filters)
    else:
        print("→ Google API key not set, using OpenStreetMap Overpass (free)")
    
    # Fallback / supplement with OSM if not enough
    if len(leads) < filters.num_leads:
        osm = OSMSearcher()
        remaining = filters.num_leads - len(leads)
        # Temporarily adjust num_leads
        orig_num = filters.num_leads
        filters.num_leads = remaining
        osm_leads = osm.search(filters)
        filters.num_leads = orig_num
        
        # Merge deduplicate by name+address
        existing_keys = {(l.business_name.lower(), (l.address or "").lower()[:30]) for l in leads}
        for ol in osm_leads:
            key = (ol.business_name.lower(), (ol.address or "").lower()[:30])
            if key not in existing_keys:
                leads.append(ol)
                existing_keys.add(key)
    
    print(f"✓ Found {len(leads)} raw businesses")
    
    # Enrichment
    if enrich and leads:
        print(f"→ Enriching top {min(10,len(leads))} websites for emails/socials...")
        leads = enrich_leads(leads, max_enrich=10)
    
    # Website analysis
    if analyze_websites and leads:
        print(f"→ Analyzing websites (this may take a moment)...")
        analyzer = WebsiteAnalyzer(timeout=10)
        scorer = LeadScorer()
        insight_gen = InsightGenerator()
        contact_gen = ContactStrategyGenerator()
        
        for i, lead in enumerate(leads):
            print(f"  [{i+1}/{len(leads)}] {lead.business_name} – {lead.website_url or 'No Website'}")
            # Analyze
            wa = analyzer.analyze(lead.website_url)
            lead.website_analysis = wa
            # Score
            lead.lead_score = scorer.score(lead)
            # Insights
            insight_gen.enrich_lead(lead)
            contact_gen.enrich_lead(lead)
    
    # Sort by lead score descending
    leads.sort(key=lambda x: x.lead_score.total_score if x.lead_score else 0, reverse=True)
    
    return leads

def main():
    parser = argparse.ArgumentParser(description="LeadHunter AI - Find web design leads")
    parser.add_argument("--query", type=str, help='Natural language query e.g. "Restaurants in Paris with outdated websites"')
    parser.add_argument("--business-type", type=str, default="Restaurants", help="Business type")
    parser.add_argument("--country", type=str, default=None, help="Country")
    parser.add_argument("--region", type=str, default=None, help="Region/State")
    parser.add_argument("--city", type=str, default=None, help="City")
    parser.add_argument("--postal-code", type=str, default=None, help="Postal code")
    parser.add_argument("--radius", type=int, default=5, help="Radius in km (1-100)")
    parser.add_argument("--num", type=int, default=25, help="Number of leads (1-500)")
    parser.add_argument("--min-rating", type=float, default=None, help="Minimum Google rating")
    parser.add_argument("--min-reviews", type=int, default=None, help="Minimum reviews")
    parser.add_argument("--has-website", type=str, choices=["yes","no","doesnt_matter"], default="doesnt_matter", help="Website filter")
    parser.add_argument("--only-outdated", action="store_true", help="Only outdated websites")
    parser.add_argument("--export", type=str, choices=["csv","json","excel","md","pdf","all"], default=None, help="Export format")
    parser.add_argument("--output", type=str, default=None, help="Output file/path prefix")
    parser.add_argument("--no-enrich", action="store_true", help="Skip enrichment")
    parser.add_argument("--no-analysis", action="store_true", help="Skip website analysis (faster)")
    
    args = parser.parse_args()
    
    # Build filters
    if args.query:
        filters = parse_query(args.query)
        # Override num if provided explicitly
        if args.num != 25:  # user overrode
            filters.num_leads = args.num
        if args.radius != 5:
            filters.radius_km = args.radius
    else:
        filters = SearchFilters(
            business_type=args.business_type,
            country=args.country,
            region=args.region,
            city=args.city,
            postal_code=args.postal_code,
            radius_km=args.radius,
            num_leads=args.num,
            min_rating=args.min_rating,
            min_reviews=args.min_reviews,
            has_website=args.has_website,
            only_outdated=args.only_outdated
        )
    
    print(f"Filters: {filters.model_dump()}")
    
    leads = orchestrate_search(filters, enrich=not args.no_enrich, analyze_websites=not args.no_analysis)
    
    # Metrics
    metrics = calculate_metrics(leads)
    print("\n" + "="*60)
    print("📊 DASHBOARD METRICS")
    print("="*60)
    print(f"Businesses Found: {metrics.businesses_found}")
    print(f"Qualified Leads (>60): {metrics.qualified_leads}")
    print(f"Avg Website Score: {metrics.average_website_score}")
    print(f"Avg Lead Score: {metrics.average_lead_score}")
    print(f"Without Websites: {metrics.businesses_without_websites}")
    print(f"Needing Redesign: {metrics.businesses_needing_redesign}")
    print(f"Avg Google Rating: {metrics.average_google_rating}")
    print(f"Very High Priority: {metrics.total_very_high_priority}")
    print(f"Estimated Total Value: {metrics.estimated_total_value}")
    print(f"Top Categories: {metrics.top_categories}")
    print(f"Top Cities: {metrics.top_cities}")
    
    # Table output
    print("\n" + "="*60)
    print("📋 LEADS (sorted by Lead Score)")
    print("="*60)
    # Simple table print
    header = f"{'Business':<25} {'Cat':<15} {'Rating':<6} {'Reviews':<7} {'WebScore':<8} {'Lead':<4} {'Prio':<10} {'Service'}"
    print(header)
    print("-"*len(header))
    for lead in leads[:50]:
        ws = lead.website_analysis.score if lead.website_analysis else 0
        ls = lead.lead_score.total_score if lead.lead_score else 0
        prio = lead.lead_score.priority.value if lead.lead_score else "Low"
        service = (lead.recommended_services[0] if lead.recommended_services else "")[:25]
        print(f"{lead.business_name[:24]:<25} {lead.category[:14]:<15} {str(lead.google_rating or 0):<6} {str(lead.review_count or 0):<7} {ws:<8} {ls:<4} {prio:<10} {service}")
    
    # Detailed insights
    print("\n" + "="*60)
    print("💡 TOP 3 INSIGHTS")
    for lead in leads[:3]:
        print(f"\n- {lead.business_name}: {lead.ai_insight}")
        print(f"  Recommended: {', '.join(lead.recommended_services[:3])}")
        print(f"  Budget: {lead.lead_score.estimated_budget.value} – {lead.lead_score.budget_reasoning}")
    
    # Export
    if args.export:
        out_prefix = args.output or f"leads_{filters.business_type.lower().replace(' ','_')}_{filters.city or 'world'}"
        if args.export == "all":
            # Export all formats
            formats = [("csv", ".csv"), ("json", ".json"), ("md", ".md"), ("excel", ".xlsx"), ("pdf", ".pdf")]
            for fmt, ext in formats:
                path = out_prefix + ext
                print(f"\n→ Exporting {fmt} to {path}")
                try:
                    Exporter.to_csv(leads) if fmt=="csv" else None
                    if fmt == "csv":
                        with open(path, "w", encoding="utf-8") as f:
                            f.write(Exporter.to_csv(leads))
                    elif fmt == "json":
                        with open(path, "w", encoding="utf-8") as f:
                            f.write(Exporter.to_json(leads))
                    elif fmt == "md":
                        with open(path, "w", encoding="utf-8") as f:
                            f.write(Exporter.to_markdown(leads))
                    elif fmt == "excel":
                        Exporter.to_excel(leads, path)
                    elif fmt == "pdf":
                        from .models import SearchResult
                        sr = SearchResult(leads=leads, metrics=metrics, filters=filters)
                        Exporter.to_pdf(leads, path, sr)
                    print(f"✓ Exported {path}")
                except Exception as e:
                    print(f"✗ Failed {fmt}: {e}")
        else:
            path = args.output or f"leads_{filters.business_type.lower().replace(' ','_')}.{args.export if args.export!='excel' else 'xlsx'}"
            if args.export == "pdf" and not path.endswith(".pdf"):
                path += ".pdf"
            print(f"\n→ Exporting {args.export} to {path}")
            try:
                if args.export == "csv":
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(Exporter.to_csv(leads))
                elif args.export == "json":
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(Exporter.to_json(leads))
                elif args.export == "md":
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(Exporter.to_markdown(leads))
                elif args.export == "excel":
                    Exporter.to_excel(leads, path)
                elif args.export == "pdf":
                    from .models import SearchResult
                    sr = SearchResult(leads=leads, metrics=metrics, filters=filters)
                    Exporter.to_pdf(leads, path, sr)
                print(f"✓ Exported {path}")
            except Exception as e:
                print(f"✗ Export failed: {e}")
    
    print("\n✅ Done")

if __name__ == "__main__":
    main()
