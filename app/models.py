from pydantic import BaseModel, Field, HttpUrl
from typing import Optional, List, Dict, Literal
from enum import Enum
from datetime import datetime

class BusinessCategory(str, Enum):
    RESTAURANT = "Restaurants"
    BAKERY = "Bakeries"
    HOTEL = "Hotels"
    DENTIST = "Dentists"
    DOCTOR = "Doctors"
    LAWYER = "Lawyers"
    CAR_RENTAL = "Car Rental"
    CAR_DEALERSHIP = "Car Dealerships"
    REAL_ESTATE = "Real Estate Agencies"
    CONSTRUCTION = "Construction Companies"
    INSURANCE = "Insurance Agencies"
    GYM = "Gyms"
    HAIR_SALON = "Hair Salons"
    BEAUTY = "Beauty Centers"
    MEDICAL_CLINIC = "Medical Clinics"
    SCHOOL = "Schools"
    UNIVERSITY = "Universities"
    COFFEE_SHOP = "Coffee Shops"
    FURNITURE = "Furniture Stores"
    PHARMACY = "Pharmacies"
    VETERINARIAN = "Veterinarians"
    ARCHITECT = "Architects"
    TRAVEL_AGENCY = "Travel Agencies"
    LOGISTICS = "Logistics Companies"
    ACCOUNTING = "Accounting Firms"
    MARKETING = "Marketing Agencies"
    MANUFACTURER = "Manufacturers"
    RESORT = "Resorts"
    OTHER = "Other"

class WebsiteStatus(str, Enum):
    NO_WEBSITE = "No Website"
    HAS_WEBSITE = "Has Website"
    OUTDATED = "Outdated"
    MODERN = "Modern"

class LeadPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    VERY_HIGH = "Very High"

class BudgetLevel(str, Enum):
    LOW = "$"           # < 1k
    MEDIUM = "$$"        # 1k-3k
    HIGH = "$$$"         # 3k-10k
    PREMIUM = "$$$$"     # 10k+

class SearchFilters(BaseModel):
    business_type: str = Field(default="Restaurants", description="Business type/category")
    country: Optional[str] = None
    region: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    address: Optional[str] = None
    radius_km: int = Field(default=5, ge=1, le=100)
    num_leads: int = Field(default=25, ge=1, le=500)
    min_rating: Optional[float] = Field(default=None, ge=0, le=5)
    min_reviews: Optional[int] = Field(default=None, ge=0)
    has_website: Optional[Literal["yes", "no", "doesnt_matter"]] = "doesnt_matter"
    only_outdated: bool = False
    only_verified: bool = False
    latitude: Optional[float] = None
    longitude: Optional[float] = None

    def get_location_query(self) -> str:
        parts = []
        if self.address: parts.append(self.address)
        if self.city: parts.append(self.city)
        if self.region: parts.append(self.region)
        if self.country: parts.append(self.country)
        if self.postal_code: parts.append(self.postal_code)
        return ", ".join(parts) if parts else "World"

class SocialMedia(BaseModel):
    facebook: Optional[str] = None
    instagram: Optional[str] = None
    linkedin: Optional[str] = None
    tiktok: Optional[str] = None
    youtube: Optional[str] = None
    twitter: Optional[str] = None

class WebsiteAnalysis(BaseModel):
    url: Optional[str] = None
    exists: bool = False
    score: int = Field(default=0, ge=0, le=100)
    
    # Sub-scores
    design_score: int = 0
    seo_score: int = 0
    performance_score: int = 0
    accessibility_score: int = 0
    security_score: int = 0
    mobile_score: int = 0
    branding_score: int = 0
    content_score: int = 0
    
    # Checks
    is_responsive: Optional[bool] = None
    has_ssl: Optional[bool] = None
    has_favicon: bool = False
    has_meta_description: bool = False
    has_analytics: bool = False
    has_social_links: bool = False
    has_contact_form: bool = False
    has_booking_system: bool = False
    has_cta: bool = False
    has_sitemap: bool = False
    has_privacy_policy: bool = False
    
    # Performance
    load_time_ms: Optional[int] = None
    page_size_kb: Optional[float] = None
    
    # Tech
    technologies: List[str] = Field(default_factory=list)
    cms: Optional[str] = None
    outdated_tech: bool = False
    cms_outdated: bool = False
    
    # Red flags list
    red_flags: List[str] = Field(default_factory=list)
    strengths: List[str] = Field(default_factory=list)
    
    last_checked: datetime = Field(default_factory=datetime.utcnow)
    analysis_notes: Optional[str] = None

class LeadScore(BaseModel):
    total_score: int = Field(ge=0, le=100)
    probability: Literal["Low", "Medium", "High", "Very High"]
    urgency_score: int = Field(ge=0, le=100)
    website_quality_score: int = Field(ge=0, le=100)
    growth_potential: int = Field(ge=0, le=100)
    estimated_budget: BudgetLevel
    budget_reasoning: str = ""
    priority: LeadPriority

class ContactStrategy(BaseModel):
    cold_email: str
    linkedin_message: str
    phone_script: str
    sms: str
    whatsapp: str
    instagram_dm: Optional[str] = None

class BusinessLead(BaseModel):
    # Core
    business_name: str
    category: str
    google_rating: Optional[float] = None
    review_count: Optional[int] = 0
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None  # Only if publicly available
    website_url: Optional[str] = None
    google_maps_url: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    opening_hours: Optional[Dict[str, str]] = None
    years_in_business: Optional[int] = None
    owner_name: Optional[str] = None
    business_description: Optional[str] = None
    latest_review: Optional[str] = None
    
    social_media: SocialMedia = Field(default_factory=SocialMedia)
    
    # Analysis
    website_analysis: Optional[WebsiteAnalysis] = None
    lead_score: Optional[LeadScore] = None
    
    # AI
    ai_insight: Optional[str] = None
    recommended_services: List[str] = Field(default_factory=list)
    contact_strategy: Optional[ContactStrategy] = None
    personalized_message: Optional[str] = None
    
    # Meta
    source: str = Field(default="Google Maps / OSM")
    found_at: datetime = Field(default_factory=datetime.utcnow)
    verified: bool = False

    def to_table_row(self) -> Dict:
        wa = self.website_analysis
        ls = self.lead_score
        return {
            "Business": self.business_name,
            "Category": self.category,
            "Location": self.address or "",
            "Rating": self.google_rating or 0,
            "Reviews": self.review_count or 0,
            "Website": self.website_url or "No Website",
            "Website Score": wa.score if wa else 0,
            "Lead Score": ls.total_score if ls else 0,
            "Priority": ls.priority.value if ls else "Low",
            "Recommended Service": ", ".join(self.recommended_services[:2]) if self.recommended_services else "Website Redesign",
            "Email": self.email or "N/A",
            "Phone": self.phone or "N/A",
            "Google Maps": self.google_maps_url or "",
            "Notes": self.ai_insight or ""
        }

class DashboardMetrics(BaseModel):
    businesses_found: int
    qualified_leads: int  # lead_score > 60
    average_website_score: float
    average_lead_score: float
    businesses_without_websites: int
    businesses_needing_redesign: int  # website score <50
    average_google_rating: float
    top_categories: Dict[str, int]
    top_cities: Dict[str, int]
    total_very_high_priority: int
    estimated_total_value: str = ""

class SearchResult(BaseModel):
    leads: List[BusinessLead]
    metrics: DashboardMetrics
    filters: SearchFilters
    search_id: str = Field(default_factory=lambda: datetime.utcnow().strftime("%Y%m%d%H%M%S"))
    generated_at: datetime = Field(default_factory=datetime.utcnow)
