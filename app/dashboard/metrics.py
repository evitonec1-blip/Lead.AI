from typing import List, Dict
from collections import Counter
from ..models import BusinessLead, DashboardMetrics

def calculate_metrics(leads: List[BusinessLead]) -> DashboardMetrics:
    total = len(leads)
    if total == 0:
        return DashboardMetrics(
            businesses_found=0,
            qualified_leads=0,
            average_website_score=0,
            average_lead_score=0,
            businesses_without_websites=0,
            businesses_needing_redesign=0,
            average_google_rating=0,
            top_categories={},
            top_cities={},
            total_very_high_priority=0
        )
    
    qualified = sum(1 for l in leads if l.lead_score and l.lead_score.total_score >= 60)
    avg_website = sum((l.website_analysis.score if l.website_analysis else 0) for l in leads) / total
    avg_lead = sum((l.lead_score.total_score if l.lead_score else 0) for l in leads) / total
    without_website = sum(1 for l in leads if not l.website_url or (l.website_analysis and not l.website_analysis.exists))
    need_redesign = sum(1 for l in leads if l.website_analysis and l.website_analysis.exists and l.website_analysis.score < 50)
    avg_rating = sum((l.google_rating or 0) for l in leads) / total
    
    categories = Counter(l.category for l in leads)
    # Extract city from address
    cities = []
    for l in leads:
        if l.address:
            parts = l.address.split(",")
            if len(parts) >= 2:
                city = parts[-2].strip() if len(parts) > 2 else parts[0].strip()
                cities.append(city)
            else:
                cities.append(parts[0][:30])
    top_cities = dict(Counter(cities).most_common(5))
    top_cats = dict(categories.most_common(5))
    
    very_high = sum(1 for l in leads if l.lead_score and l.lead_score.priority.value == "Very High")
    
    # Estimated total value (rough)
    # $ = 500, $$=2000, $$$=6500, $$$$=15000 avg
    value_map = {"$":500, "$$":2000, "$$$":6500, "$$$$":15000}
    total_value = sum(value_map.get(l.lead_score.estimated_budget.value, 0) for l in leads if l.lead_score)
    if total_value >= 1000:
        est_value_str = f"${total_value/1000:.1f}k potential"
    else:
        est_value_str = f"${total_value} potential"
    
    return DashboardMetrics(
        businesses_found=total,
        qualified_leads=qualified,
        average_website_score=round(avg_website,1),
        average_lead_score=round(avg_lead,1),
        businesses_without_websites=without_website,
        businesses_needing_redesign=need_redesign,
        average_google_rating=round(avg_rating,2),
        top_categories=top_cats,
        top_cities=top_cities,
        total_very_high_priority=very_high,
        estimated_total_value=est_value_str
    )
