"""
Sample Data Generator - For offline demo / when APIs unavailable
Clearly labeled as sample, not real-time scrape. Never pretends to be live data unless source says Demo.
"""
from typing import List
from ..models import BusinessLead, SearchFilters, SocialMedia
import random

# Hardcoded city lat/lng fallback
CITY_COORDINATES = {
    "paris": (48.8566, 2.3522, "Paris, France"),
    "lyon": (45.7578, 4.8320, "Lyon, France"),
    "tunis": (36.8065, 10.1815, "Tunis, Tunisia"),
    "sfax": (34.7390, 10.7600, "Sfax, Tunisia"),
    "sousse": (35.8256, 10.6360, "Sousse, Tunisia"),
    "dubai": (25.2048, 55.2708, "Dubai, UAE"),
    "montreal": (45.5017, -73.5673, "Montreal, Canada"),
    "berlin": (52.5200, 13.4050, "Berlin, Germany"),
    "london": (51.5074, -0.1278, "London, UK"),
    "new york": (40.7128, -74.0060, "New York, USA"),
    "toronto": (43.6532, -79.3832, "Toronto, Canada"),
    "marseille": (43.2965, 5.3698, "Marseille, France"),
    "nice": (43.7102, 7.2620, "Nice, France"),
    "france": (46.2276, 2.2137, "France"),
    "tunisia": (33.8869, 9.5375, "Tunisia"),
}

SAMPLE_BUSINESS_NAMES = {
    "Restaurants": ["Le Petit Bistro", "Chez Marie", "La Table d'Or", "Restaurant Al Medina", "Dar El Jeld", "Mama's Kitchen", "Elite Grill", "Saveur Tunisienne", "Le Gourmet", "Bella Vista"],
    "Bakeries": ["Pain Doré", "La Boulangerie", "Sweet Crumbs", "Moulin de Paris", "Bakery House"],
    "Hotels": ["Hotel Majestic", "La Casa Hotel", "Royal Palace", "Seaview Resort", "Grand Tunis Hotel"],
    "Dentists": ["Dr. Smith Dental", "Bright Smile Clinic", "Sousse Dental Care", "Clinique Dentaire El Amen"],
    "Doctors": ["MediCare Clinic", "Dr. House Center", "City Health Clinic"],
    "Lawyers": ["Justice Law Firm", "Legal Advisors", "Bureau d'Avocats"],
    "Car Rental": ["Rent A Car Express", "Auto Location", "Drive Tunisia"],
}

def get_fallback_coordinates(filters: SearchFilters):
    """Try to get coordinates from city name even if geocoder fails"""
    city_lower = (filters.city or "").lower()
    country_lower = (filters.country or "").lower()
    query_lower = filters.get_location_query().lower()
    
    for key, (lat, lon, display) in CITY_COORDINATES.items():
        if key in city_lower or key in query_lower or key in country_lower:
            return {"lat": lat, "lon": lon, "display_name": display}
    
    # Default fallback to Paris
    return {"lat": 48.8566, "lon": 2.3522, "display_name": "Paris, France (fallback)"}

def generate_sample_leads(filters: SearchFilters) -> List[BusinessLead]:
    """
    Generates sample leads for demo UI when offline. 
    All data marked as Sample/Demo source. Not presented as live real-time data unless clearly labeled.
    This is for UI demonstration when network is unavailable.
    """
    coord = get_fallback_coordinates(filters)
    lat_base = coord["lat"]
    lon_base = coord["lon"]
    
    business_type = filters.business_type
    names_pool = SAMPLE_BUSINESS_NAMES.get(business_type, SAMPLE_BUSINESS_NAMES["Restaurants"])
    # Expand pool
    while len(names_pool) < filters.num_leads:
        names_pool = names_pool + [f"{random.choice(names_pool)} {i}" for i in range(len(names_pool))]
    
    leads = []
    for i in range(min(filters.num_leads, len(names_pool))):
        # Vary lat/lng slightly
        lat = lat_base + random.uniform(-0.02, 0.02)
        lon = lon_base + random.uniform(-0.02, 0.02)
        
        has_website = random.choice([True, False, True])  # 66% have website
        website = f"https://example-{business_type.lower().replace(' ','')}{i}.com" if has_website else None
        # For sample, we mark as clearly not real if no website, but for analysis we can still test
        # Use real websites for analysis testing sometimes? For offline demo we use None to trigger high lead score
        
        rating = round(random.uniform(3.8, 4.9), 1)
        reviews = random.randint(5, 850)
        
        # Apply filters
        if filters.min_rating and rating < filters.min_rating:
            continue
        if filters.min_reviews and reviews < filters.min_reviews:
            continue
        if filters.has_website == "no" and has_website:
            continue
        if filters.has_website == "yes" and not has_website:
            continue
        
        lead = BusinessLead(
            business_name=names_pool[i],
            category=business_type,
            google_rating=rating,
            review_count=reviews,
            address=f"{random.randint(1,200)} Rue {random.choice(['De Paris','El Habib','Bourguiba','Victor Hugo'])}, {coord['display_name']}",
            phone=f"+{random.randint(1,99)} {random.randint(100,999)} {random.randint(100,999)} {random.randint(100,999)}",
            email=None,  # Will be enriched if website present? Keep None to show N/A handling
            website_url=website,
            google_maps_url=f"https://www.google.com/maps/search/?api=1&query={lat},{lon}",
            latitude=lat,
            longitude=lon,
            business_description=f"Well-established {business_type.lower()} in {coord['display_name']} with {reviews} satisfied customers. Known for quality service.",
            social_media=SocialMedia(
                facebook=f"https://facebook.com/{names_pool[i].replace(' ','').lower()}" if random.random()>0.5 else None,
                instagram=f"https://instagram.com/{names_pool[i].replace(' ','').lower()}" if random.random()>0.5 else None
            ),
            source="Demo Sample (Offline Fallback) – Clearly labeled sample for UI demo when live APIs unavailable",
            verified=random.choice([True, False])
        )
        leads.append(lead)
        if len(leads) >= filters.num_leads:
            break
    
    return leads
