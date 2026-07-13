"""
Google Maps / Places Searcher

Uses Google Places API (New) if GOOGLE_PLACES_API_KEY exists.
Falls back to using public data methods.

Note: Respects Terms of Service. Does not scrape forbidden endpoints.
Only uses officially allowed APIs.
"""
import requests
import time
from typing import List, Optional, Dict
import re
from ..config import settings
from ..models import BusinessLead, SearchFilters, SocialMedia

class GoogleMapsSearcher:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.GOOGLE_PLACES_API_KEY
        self.base_url = "https://places.googleapis.com/v1/places:searchText"
        self.details_url = "https://places.googleapis.com/v1/places/"
    
    def is_available(self) -> bool:
        return bool(self.api_key)
    
    def _geocode_location(self, filters: SearchFilters) -> Optional[Dict[str, float]]:
        """Use Nominatim to geocode search location to lat/lng for biasing"""
        query = filters.get_location_query()
        try:
            resp = requests.get(
                f"{settings.NOMINATIM_URL}/search",
                params={"q": query, "format": "json", "limit": 1},
                headers={"User-Agent": settings.USER_AGENT},
                timeout=10
            )
            if resp.status_code == 200 and resp.json():
                first = resp.json()[0]
                return {"latitude": float(first["lat"]), "longitude": float(first["lon"])}
        except Exception:
            pass
        return None
    
    def search(self, filters: SearchFilters) -> List[BusinessLead]:
        if not self.is_available():
            return []
        
        location_query = filters.get_location_query()
        text_query = f"{filters.business_type} in {location_query}"
        
        geocode = self._geocode_location(filters)
        
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": "places.displayName,places.formattedAddress,places.location,places.rating,places.userRatingCount,places.websiteUri,places.nationalPhoneNumber,places.googleMapsUri,places.types,places.regularOpeningHours,places.businessStatus,places.id"
        }
        
        body = {
            "textQuery": text_query,
            "maxResultCount": min(filters.num_leads, 20),  # API limit per request
            "languageCode": "en"
        }
        
        if geocode:
            # Bias search around location
            body["locationBias"] = {
                "circle": {
                    "center": geocode,
                    "radius": float(filters.radius_km * 1000)
                }
            }
        
        # Also handle min rating/reviews filtering post-fetch
        leads: List[BusinessLead] = []
        try:
            resp = requests.post(self.base_url, json=body, headers=headers, timeout=15)
            if resp.status_code != 200:
                print(f"Places API error: {resp.status_code} {resp.text[:500]}")
                return []
            
            data = resp.json()
            places = data.get("places", [])
            
            for place in places:
                try:
                    name = place.get("displayName", {}).get("text", "Unknown")
                    address = place.get("formattedAddress")
                    rating = place.get("rating")
                    review_count = place.get("userRatingCount", 0)
                    
                    # Filter
                    if filters.min_rating and rating and rating < filters.min_rating:
                        continue
                    if filters.min_reviews and review_count and review_count < filters.min_reviews:
                        continue
                    
                    website = place.get("websiteUri")
                    if filters.has_website == "no" and website:
                        continue
                    if filters.has_website == "yes" and not website:
                        continue
                    
                    lead = BusinessLead(
                        business_name=name,
                        category=filters.business_type,
                        google_rating=rating,
                        review_count=review_count,
                        address=address,
                        phone=place.get("nationalPhoneNumber"),
                        website_url=website,
                        google_maps_url=place.get("googleMapsUri"),
                        latitude=place.get("location", {}).get("latitude"),
                        longitude=place.get("location", {}).get("longitude"),
                        opening_hours=place.get("regularOpeningHours"),
                        business_description=", ".join(place.get("types", [])),
                        verified=place.get("businessStatus") == "OPERATIONAL",
                        source="Google Places API"
                    )
                    leads.append(lead)
                except Exception as e:
                    print(f"Error parsing place: {e}")
                    continue
            
            # Pagination: Google Places API new doesn't do pagination for searchText easily
            # For simplicity, we return what we have (max 20 per our request)
            # If more needed, we would need nearby search loops
            
        except Exception as e:
            print(f"Google Places search failed: {e}")
        
        return leads[:filters.num_leads]
