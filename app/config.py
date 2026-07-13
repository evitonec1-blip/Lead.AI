import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv
from typing import Optional

load_dotenv()

class Settings(BaseSettings):
    GOOGLE_PLACES_API_KEY: Optional[str] = os.getenv("GOOGLE_PLACES_API_KEY")
    SERPAPI_KEY: Optional[str] = os.getenv("SERPAPI_KEY")
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    
    APP_ENV: str = os.getenv("APP_ENV", "development")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    DEFAULT_RADIUS_KM: int = int(os.getenv("DEFAULT_RADIUS_KM", "5"))
    DEFAULT_RESULTS: int = int(os.getenv("DEFAULT_RESULTS", "25"))
    
    OVERPASS_URL: str = os.getenv("OVERPASS_URL", "https://overpass-api.de/api/interpreter")
    NOMINATIM_URL: str = os.getenv("NOMINATIM_URL", "https://nominatim.openstreetmap.org")
    USER_AGENT: str = os.getenv("USER_AGENT", "LeadHunterAI/1.0 (contact@lead.ai)")
    
    # Business Type -> OSM Tag Mapping
    BUSINESS_TYPE_OSM_MAP: dict = {
        "restaurants": '["amenity"="restaurant"]',
        "bakeries": '["shop"="bakery"]',
        "hotels": '["tourism"="hotel"]',
        "dentists": '["amenity"="dentist"]',
        "doctors": '["amenity"="doctors"]',
        "lawyers": '["office"="lawyer"]',
        "car rental": '["amenity"="car_rental"]',
        "car dealerships": '["shop"="car"]',
        "real estate": '["office"="estate_agent"]',
        "real estate agencies": '["office"="estate_agent"]',
        "construction": '["office"="construction_company"]',
        "construction companies": '["office"="construction_company"]',
        "insurance": '["office"="insurance"]',
        "insurance agencies": '["office"="insurance"]',
        "gyms": '["leisure"="fitness_centre"]',
        "hair salons": '["shop"="hairdresser"]',
        "beauty": '["shop"="beauty"]',
        "beauty centers": '["shop"="beauty"]',
        "medical clinics": '["amenity"="clinic"]',
        "schools": '["amenity"="school"]',
        "universities": '["amenity"="university"]',
        "coffee shops": '["amenity"="cafe"]',
        "furniture": '["shop"="furniture"]',
        "furniture stores": '["shop"="furniture"]',
        "pharmacies": '["amenity"="pharmacy"]',
        "veterinarians": '["amenity"="veterinary"]',
        "architects": '["office"="architect"]',
        "travel agencies": '["office"="travel_agent"]',
        "logistics": '["office"="logistics"]',
        "accounting": '["office"="accountant"]',
        "accounting firms": '["office"="accountant"]',
        "marketing agencies": '["office"="marketing"]',
        "manufacturers": '["man_made"="works"]',
        "resorts": '["tourism"="resort"]',
        "cafe": '["amenity"="cafe"]',
        "bar": '["amenity"="bar"]',
    }
    
    # Premium categories for budget estimation
    PREMIUM_CATEGORIES: list = [
        "hotel", "resort", "lawyer", "dentist", "doctor", "clinic",
        "real estate", "construction", "car dealership", "architect",
        "accountant", "insurance", "travel agency"
    ]

settings = Settings()
