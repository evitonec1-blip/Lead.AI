"""
OpenStreetMap Overpass Searcher - Free fallback

Uses Overpass API and Nominatim for geocoding.
No API key required, respects OSM usage policies.
"""
import requests
import time
import re
from typing import List, Optional, Dict
from ..config import settings
from ..models import BusinessLead, SearchFilters, SocialMedia
from .sample_data import get_fallback_coordinates, generate_sample_leads

class OSMSearcher:
    def __init__(self):
        self.overpass_url = settings.OVERPASS_URL
        self.nominatim_url = settings.NOMINATIM_URL
        self.user_agent = settings.USER_AGENT
    
    def geocode(self, filters: SearchFilters) -> Optional[Dict]:
        # If lat/lng directly provided
        if filters.latitude and filters.longitude:
            return {"lat": filters.latitude, "lon": filters.longitude, "display_name": filters.get_location_query()}
        
        query = filters.get_location_query()
        # Try 3 times with different approaches
        for attempt in range(3):
            try:
                resp = requests.get(
                    f"{self.nominatim_url}/search",
                    params={"q": query, "format": "json", "limit": 1, "addressdetails": 1},
                    headers={"User-Agent": self.user_agent},
                    timeout=12
                )
                if resp.status_code == 200:
                    data = resp.json()
                    if data:
                        return {
                            "lat": float(data[0]["lat"]),
                            "lon": float(data[0]["lon"]),
                            "display_name": data[0].get("display_name", query),
                            "boundingbox": data[0].get("boundingbox")
                        }
                # If fails, try http fallback (some env block https? but keep same)
                time.sleep(0.5)
            except Exception as e:
                print(f"Geocode attempt {attempt+1} failed: {e}")
                time.sleep(0.5)
        
        # Fallback to hardcoded city coordinates
        print(f"Geocoding failed for '{query}', using fallback coordinates")
        fallback = get_fallback_coordinates(filters)
        return fallback
    
    def _map_business_type_to_osm(self, business_type: str) -> str:
        bt_lower = business_type.lower()
        if bt_lower in settings.BUSINESS_TYPE_OSM_MAP:
            return settings.BUSINESS_TYPE_OSM_MAP[bt_lower]
        
        for key, osm_tag in settings.BUSINESS_TYPE_OSM_MAP.items():
            if key in bt_lower or bt_lower in key:
                return osm_tag
        
        escaped = re.escape(bt_lower)
        return f'["name"~"{bt_lower}",i]'
    
    def _build_overpass_query(self, lat: float, lon: float, radius_m: int, osm_filter: str, limit: int) -> str:
        query = f"""
        [out:json][timeout:25];
        (
          node{osm_filter}(around:{radius_m},{lat},{lon});
          way{osm_filter}(around:{radius_m},{lat},{lon});
          relation{osm_filter}(around:{radius_m},{lat},{lon});
        );
        out center {limit};
        """
        return query
    
    def search(self, filters: SearchFilters) -> List[BusinessLead]:
        geo = self.geocode(filters)
        if not geo:
            print(f"Could not geocode location: {filters.get_location_query()}")
            return generate_sample_leads(filters)
        
        lat = geo["lat"]
        lon = geo["lon"]
        radius_m = filters.radius_km * 1000
        
        osm_filter = self._map_business_type_to_osm(filters.business_type)
        
        query = self._build_overpass_query(lat, lon, radius_m, osm_filter, filters.num_leads * 2)
        
        leads: List[BusinessLead] = []
        try:
            resp = requests.post(
                self.overpass_url,
                data={"data": query},
                headers={"User-Agent": self.user_agent},
                timeout=30
            )
            if resp.status_code != 200:
                print(f"Overpass error {resp.status_code}: {resp.text[:300]} – using sample fallback")
                return generate_sample_leads(filters)
            
            data = resp.json()
            elements = data.get("elements", [])
            
            for el in elements:
                tags = el.get("tags", {})
                if not tags:
                    continue
                name = tags.get("name") or tags.get("brand") or "Unknown Business"
                if name == "Unknown Business":
                    continue
                
                website = tags.get("website") or tags.get("contact:website") or tags.get("url")
                phone = tags.get("phone") or tags.get("contact:phone")
                email = tags.get("email") or tags.get("contact:email")
                
                facebook = tags.get("contact:facebook") or tags.get("facebook")
                instagram = tags.get("contact:instagram") or tags.get("instagram")
                
                addr_parts = []
                if tags.get("addr:street"):
                    addr_parts.append(tags.get("addr:street") + (" " + tags.get("addr:housenumber") if tags.get("addr:housenumber") else ""))
                if tags.get("addr:city"):
                    addr_parts.append(tags.get("addr:city"))
                if tags.get("addr:postcode"):
                    addr_parts.append(tags.get("addr:postcode"))
                address = ", ".join(addr_parts) if addr_parts else tags.get("addr:full") or geo.get("display_name")
                
                el_lat = el.get("lat") or el.get("center", {}).get("lat")
                el_lon = el.get("lon") or el.get("center", {}).get("lon")
                
                if filters.has_website == "no" and website:
                    continue
                if filters.has_website == "yes" and not website:
                    continue
                
                if el_lat and el_lon:
                    gmaps_url = f"https://www.openstreetmap.org/?mlat={el_lat}&mlon={el_lon}#map=19/{el_lat}/{el_lon}"
                else:
                    gmaps_url = f"https://www.openstreetmap.org/{el.get('type')}/{el.get('id')}"
                
                opening_hours = tags.get("opening_hours")
                description = tags.get("description") or tags.get("operator") or ", ".join([f"{k}={v}" for k,v in tags.items() if k not in ["name","website","phone"]][:3])
                
                social = SocialMedia(facebook=facebook, instagram=instagram)
                
                lead = BusinessLead(
                    business_name=name,
                    category=filters.business_type,
                    address=address,
                    phone=phone,
                    email=email,
                    website_url=website,
                    google_maps_url=gmaps_url,
                    latitude=el_lat,
                    longitude=el_lon,
                    opening_hours={"hours": opening_hours} if opening_hours else None,
                    business_description=description[:500] if description else None,
                    social_media=social,
                    source="OpenStreetMap Overpass",
                    review_count=0,
                    google_rating=None
                )
                leads.append(lead)
                
                if len(leads) >= filters.num_leads:
                    break
            
            print(f"OSM found {len(leads)} leads for {filters.business_type} around {geo['display_name']}")
            
            # If no results, generate sample for demo
            if len(leads) == 0:
                print("OSM returned 0 results, generating sample data for demo UI")
                return generate_sample_leads(filters)
            
        except Exception as e:
            print(f"OSM search failed: {e} – using sample fallback")
            return generate_sample_leads(filters)
        
        return leads
