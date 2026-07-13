"""
AI Insights & Recommendations Generator

Generates personalized observations like:
"This restaurant has over 800 reviews but still uses a website built over 10 years ago."
"""
from typing import List, Optional
from ..models import BusinessLead, WebsiteAnalysis, LeadScore
import random

class InsightGenerator:
    def __init__(self):
        self.templates_no_website = [
            "This {category} has {reviews} reviews with {rating}★ rating but has no website – losing customers searching online daily.",
            "Strong local visibility ({reviews} reviews) but no digital home. Every search for '{name}' ends at competitors.",
            "{name} ranks highly in local search yet has zero web presence. Immediate opportunity to capture online bookings.",
            "With {reviews} Google reviews, this {category} has built trust offline but is invisible online.",
        ]
        self.templates_poor_website = [
            "This {category} has {reviews} reviews but uses an outdated website scoring {score}/100 – hurting conversion.",
            "{name} gets {reviews} reviews and {rating}★ yet its website fails mobile & SEO checks.",
            "Highly rated ({rating}★) but website analysis shows {issues} – clients bounce before contacting.",
            "Ranks well locally but website loads in {load_time}ms and lacks SSL/CTA – losing {percent}% of potential leads.",
        ]
        self.templates_good = [
            "Solid business ({reviews} reviews) with decent site ({score}/100) but missing booking/e-commerce to maximize revenue.",
            "{name} has good reputation but could 2x leads with SEO + modern redesign + conversion optimization.",
        ]
    
    def generate_ai_insight(self, lead: BusinessLead) -> str:
        cat = lead.category.lower()
        reviews = lead.review_count or 0
        rating = lead.google_rating or 0
        name = lead.business_name
        wa = lead.website_analysis
        
        if not lead.website_url or (wa and not wa.exists):
            template = random.choice(self.templates_no_website)
            return template.format(category=cat, reviews=reviews, rating=rating, name=name, score=0)
        
        if wa and wa.score < 50:
            issues = ", ".join(wa.red_flags[:2]) if wa.red_flags else "multiple technical issues"
            load_time = wa.load_time_ms or "slow"
            # Estimate bounce percent
            percent = 40 + (50 - wa.score) // 2
            template = random.choice(self.templates_poor_website)
            try:
                return template.format(category=cat, reviews=reviews, rating=rating, name=name, score=wa.score, issues=issues, load_time=load_time, percent=percent)
            except KeyError:
                return f"This {cat} has {reviews} reviews ({rating}★) but website scores only {wa.score}/100 due to: {issues}. High potential for redesign."
        else:
            # Decent site but still opportunity
            score = wa.score if wa else 60
            template = random.choice(self.templates_good)
            return template.format(category=cat, reviews=reviews, rating=rating, name=name, score=score)
    
    def recommend_services(self, lead: BusinessLead) -> List[str]:
        services = []
        wa = lead.website_analysis
        cat_lower = lead.category.lower()
        
        # Core based on website existence
        if not lead.website_url or (wa and not wa.exists):
            services.append("Website Design & Development")
            services.append("Google Business Optimization")
            services.append("SEO Foundation")
            if any(k in cat_lower for k in ["restaurant", "cafe", "bakery", "coffee"]):
                services.append("Online Ordering System")
                services.append("Menu & Reservation System")
            if any(k in cat_lower for k in ["hotel", "resort"]):
                services.append("Booking System")
                services.append("Channel Manager Integration")
            if any(k in cat_lower for k in ["dentist", "doctor", "clinic", "salon", "beauty"]):
                services.append("Online Booking & CRM")
            if any(k in cat_lower for k in ["real estate"]):
                services.append("Property Listings & IDX")
            if any(k in cat_lower for k in ["car rental", "car dealership"]):
                services.append("Inventory & Booking Engine")
        else:
            if wa:
                if wa.score < 50:
                    services.append("Website Redesign")
                if wa.seo_score < 50:
                    services.append("SEO Optimization")
                if not wa.is_responsive or wa.mobile_score < 50:
                    services.append("Mobile Optimization")
                if wa.performance_score < 50 or (wa.load_time_ms and wa.load_time_ms > 3000):
                    services.append("Performance Optimization")
                if not wa.has_ssl or wa.security_score < 50:
                    services.append("Security & SSL Setup")
                if not wa.has_contact_form or not wa.has_cta:
                    services.append("Lead Generation & CRO")
                if not wa.has_booking_system and any(k in cat_lower for k in ["hotel","restaurant","salon","clinic","dentist","gym"]):
                    services.append("Booking System")
                if not wa.has_analytics:
                    services.append("Analytics & Tracking Setup")
                if "Online Ordering" not in services and any(k in cat_lower for k in ["restaurant","bakery","coffee"]):
                    if not wa.has_booking_system:
                        services.append("Online Ordering")
                # Always add branding if design low
                if wa.design_score < 50:
                    services.append("Brand Identity Refresh")
            # Generic upsells
            services.append("Hosting & Maintenance")
        
        # Add high-value
        if lead.review_count and lead.review_count > 100:
            services.append("Reputation Management")
        if lead.lead_score and lead.lead_score.growth_potential > 70:
            services.append("AI Chatbot & Automation")
        
        # Deduplicate preserve order
        seen = set()
        deduped = []
        for s in services:
            if s not in seen:
                seen.add(s)
                deduped.append(s)
        
        return deduped[:6]  # Top 6
    
    def generate_personalized_sales_message(self, lead: BusinessLead) -> str:
        wa = lead.website_analysis
        ls = lead.lead_score
        name = lead.business_name
        cat = lead.category
        city = lead.address or "your area"
        # Extract city from address if possible
        if lead.address and "," in lead.address:
            city = lead.address.split(",")[-2].strip() if len(lead.address.split(","))>=2 else lead.address.split(",")[0]
        
        greeting = f"Hi {name} team,"
        
        if not lead.website_url:
            body = (
                f"I was searching for {cat} in {city} and found your business – {lead.review_count or 'many'} Google reviews and {lead.google_rating or 'great'}★ rating, impressive!\n\n"
                f"I noticed you don't have a website yet. Right now, customers searching for '{cat} in {city}' find competitors instead of you.\n\n"
                f"We help businesses like yours build a modern, mobile-friendly website that turns Google searches into bookings. "
                f"For {cat}s in {city}, we typically see 30-50% more inquiries after launch with integrated booking/contact and SEO.\n\n"
                f"Could I share a quick mockup idea for {name} – no obligation?\n"
            )
        elif wa and wa.score < 40:
            issues = ", ".join(wa.red_flags[:3])
            body = (
                f"I came across {name} while looking for top {cat} in {city} – {lead.review_count} reviews at {lead.google_rating}★, you clearly have a loyal customer base.\n\n"
                f"I visited your website and noticed a few things hurting conversions: {issues}. "
                f"On mobile, the experience is frustrating and likely causing potential clients to leave before contacting you.\n\n"
                f"We recently helped a {cat} in {city} with similar issues increase online bookings by 65% after a redesign focused on speed, mobile UX, and clear CTAs.\n\n"
                f"Would you be open to a free 10-minute audit video showing exactly what I'd improve for {name}?\n"
            )
        elif wa and wa.score < 70:
            body = (
                f"Love what you're doing at {name} – {lead.google_rating}★ from {lead.review_count} reviews is excellent social proof.\n\n"
                f"Your current site scores {wa.score}/100 in our analysis. Good foundation, but missing: "
                f"{', '.join([f for f in ['Booking system' if not wa.has_booking_system else '', 'SEO meta' if not wa.has_meta_description else '', 'Analytics' if not wa.has_analytics else '', 'Speed optimization'][0:3] if f]) or 'conversion optimization'}.\n\n"
                f"We specialize in turning existing sites like yours into lead machines – small tweaks in CTA, performance ({wa.load_time_ms or '?'}ms currently), and SEO can double inquiries.\n\n"
                f"Can I send a Loom video with 3 quick wins for {name}?\n"
            )
        else:
            body = (
                f"{name} looks great – strong reviews and solid site ({wa.score if wa else '?'}/100).\n\n"
                f"Quick idea: with your reputation ({lead.review_count} reviews), adding a booking automation + SEO push could help you outrank competitors in {city} and reduce admin time.\n\n"
                f"We work with {cat}s on growth retainers: SEO, reputation management, and AI chatbot for instant replies.\n\n"
                f"Open to a quick chat next week?\n"
            )
        
        closing = f"Best regards,\n[Your Name]\nWeb Designer for {cat}s\nP.S. I found you via Google Maps – your listing is strong, let's make your website match it."
        
        return f"{greeting}\n\n{body}\n{closing}"
    
    def enrich_lead(self, lead: BusinessLead) -> BusinessLead:
        lead.ai_insight = self.generate_ai_insight(lead)
        lead.recommended_services = self.recommend_services(lead)
        lead.personalized_message = self.generate_personalized_sales_message(lead)
        return lead

def generate_insights(leads: List[BusinessLead]) -> List[BusinessLead]:
    gen = InsightGenerator()
    for lead in leads:
        gen.enrich_lead(lead)
    return leads
