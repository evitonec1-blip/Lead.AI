"""
Natural Language Search Parser for LeadHunter AI

Parses queries like:
- "Restaurants in Paris with outdated websites"
- "Dentists in Tunisia without websites"
- "Hotels in Dubai with more than 200 reviews"
- "Car rental companies in France with poor SEO"

Returns SearchFilters object.
"""
import re
from typing import Optional, Dict
from ..models import SearchFilters

BUSINESS_TYPES = [
    "restaurants", "bakeries", "hotels", "dentists", "doctors", "lawyers",
    "car rental", "car dealerships", "car dealership", "real estate", "real estate agencies",
    "construction", "construction companies", "insurance", "insurance agencies",
    "gyms", "hair salons", "beauty centers", "beauty", "medical clinics", "schools",
    "universities", "coffee shops", "furniture stores", "pharmacies", "veterinarians",
    "architects", "travel agencies", "logistics companies", "accounting firms",
    "marketing agencies", "manufacturers", "resorts", "cafes", "coffee", "bars"
]

COUNTRY_MAP = {
    "france": "France", "tunisia": "Tunisia", "germany": "Germany",
    "canada": "Canada", "united states": "United States", "usa": "United States",
    "uk": "United Kingdom", "uae": "United Arab Emirates", "dubai": "United Arab Emirates",
    "morocco": "Morocco", "algeria": "Algeria", "italy": "Italy", "spain": "Spain"
}

CITY_HINTS = [
    "paris", "lyon", "tunis", "sfax", "sousse", "dubai", "montreal", "berlin",
    "london", "new york", "los angeles", "toronto", "marseille", "nice"
]

class NaturalLanguageFilter:
    def __init__(self):
        self.business_types = BUSINESS_TYPES
        self.countries = COUNTRY_MAP
    
    def parse(self, query: str) -> SearchFilters:
        query_lower = query.lower()
        filters = SearchFilters()
        
        # Business type
        for btype in BUSINESS_TYPES:
            if btype in query_lower:
                # normalize
                filters.business_type = btype.title()
                break
        
        # If pattern "X in Y", extract business type before "in"
        match = re.search(r"^(.*?)\s+in\s+", query_lower)
        if match:
            candidate = match.group(1).strip()
            # Clean candidate
            for btype in BUSINESS_TYPES:
                if btype in candidate or candidate in btype:
                    filters.business_type = btype.title()
                    break
            else:
                if len(candidate.split()) <= 3:
                    filters.business_type = candidate.title()
        
        # Location extraction
        # Look for "in <location>"
        in_match = re.search(r"\bin\s+([a-zA-Z\s,]+?)(?:\s+with|\s+without|\s+more|\s+less|\s*$)", query_lower)
        if in_match:
            location = in_match.group(1).strip()
            # Try to detect country, city
            # Check known countries
            for key, country in COUNTRY_MAP.items():
                if key in location:
                    filters.country = country
                    # Remove country from location to get city
                    city_part = location.replace(key, "").strip(", ").strip()
                    if city_part:
                        filters.city = city_part.title()
                    break
            else:
                # Assume location is city or city+country
                parts = [p.strip().title() for p in location.split(",")]
                if len(parts) == 1:
                    # single word could be city
                    if parts[0].lower() in CITY_HINTS or len(parts[0]) > 2:
                        filters.city = parts[0]
                elif len(parts) >= 2:
                    filters.city = parts[0]
                    filters.country = parts[1]
        
        # Reviews: "more than 200 reviews" etc
        review_match = re.search(r"more than\s+(\d+)\s+reviews?", query_lower)
        if review_match:
            filters.min_reviews = int(review_match.group(1))
        review_match2 = re.search(r"(\d+)\+\s+reviews?", query_lower)
        if review_match2:
            filters.min_reviews = int(review_match2.group(1))
        review_match3 = re.search(r"(\d+)\s+reviews?", query_lower)
        if review_match3 and not filters.min_reviews:
            # If query says "with more than 200" captured above, ignore bare
            if "more than" in query_lower or "over" in query_lower:
                filters.min_reviews = int(review_match3.group(1))
        
        # Rating
        rating_match = re.search(r"(\d+(?:\.\d+)?)\s*\+?\s*stars?", query_lower)
        if rating_match:
            filters.min_rating = float(rating_match.group(1))
        
        # Website conditions
        if "without website" in query_lower or "without websites" in query_lower or "no website" in query_lower or "missing website" in query_lower:
            filters.has_website = "no"
        elif "outdated website" in query_lower or "outdated websites" in query_lower or "poor website" in query_lower or "old website" in query_lower:
            filters.only_outdated = True
            filters.has_website = "yes"
        elif "with website" in query_lower or "has website" in query_lower:
            filters.has_website = "yes"
        elif "poor seo" in query_lower:
            filters.only_outdated = True
        
        # Number of leads
        num_match = re.search(r"(\d+)\s+leads?", query_lower)
        if num_match:
            n = int(num_match.group(1))
            if 1 <= n <= 500:
                filters.num_leads = n
        else:
            # Look for top N
            top_match = re.search(r"top\s+(\d+)", query_lower)
            if top_match:
                filters.num_leads = int(top_match.group(1))
        
        return filters

def parse_query(query: str) -> SearchFilters:
    parser = NaturalLanguageFilter()
    return parser.parse(query)
