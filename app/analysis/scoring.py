"""
Lead Scoring Engine

Generates:
- Lead Score (0-100)
- Probability of Buying Website (Low/Medium/High/Very High)
- Urgency Score
- Website Quality Score
- Business Growth Potential
- Estimated Budget ($ to $$$$)
"""
from typing import List, Optional
from ..models import BusinessLead, LeadScore, BudgetLevel, LeadPriority, WebsiteAnalysis
from ..config import settings
import re

class LeadScorer:
    def __init__(self):
        self.premium_keywords = [k.lower() for k in settings.PREMIUM_CATEGORIES]
    
    def _calculate_growth_potential(self, lead: BusinessLead) -> int:
        score = 50
        # Reviews indicate growth
        if lead.review_count:
            if lead.review_count > 500:
                score += 30
            elif lead.review_count > 200:
                score += 20
            elif lead.review_count > 100:
                score += 10
            elif lead.review_count < 10:
                score -= 10
        
        # Rating indicates reputation
        if lead.google_rating:
            if lead.google_rating >= 4.5:
                score += 20
            elif lead.google_rating >= 4.0:
                score += 10
            elif lead.google_rating < 3.5:
                score -= 15
        
        # Premium category
        cat_lower = lead.category.lower()
        for prem in self.premium_keywords:
            if prem in cat_lower:
                score += 15
                break
        
        # Has phone, verified, etc
        if lead.phone:
            score += 5
        if lead.verified:
            score += 5
        
        return max(0, min(100, score))
    
    def _estimate_budget(self, lead: BusinessLead, growth_potential: int) -> tuple[BudgetLevel, str]:
        cat_lower = lead.category.lower()
        is_premium = any(prem in cat_lower for prem in self.premium_keywords)
        
        # Reviews proxy for revenue
        reviews = lead.review_count or 0
        rating = lead.google_rating or 0
        
        if is_premium and (reviews > 300 or growth_potential > 80):
            return BudgetLevel.PREMIUM, f"Premium category ({lead.category}) with {reviews} reviews, high rating {rating} indicates strong revenue and budget for $10k+ project."
        elif is_premium or reviews > 200 or growth_potential > 70:
            return BudgetLevel.HIGH, f"{lead.category} with {reviews} reviews shows healthy business, likely $3k-10k budget."
        elif reviews > 50 or growth_potential > 50:
            return BudgetLevel.MEDIUM, f"Established local business ({reviews} reviews) with moderate budget $1k-3k."
        else:
            return BudgetLevel.LOW, f"Small/local business, limited but viable budget <$1k, good for Starter package or landing page."
    
    def _calculate_urgency(self, lead: BusinessLead, wa: Optional[WebsiteAnalysis]) -> int:
        urgency = 20
        
        # No website = very urgent (losing customers)
        if not lead.website_url or (wa and not wa.exists):
            urgency += 60
        else:
            if wa:
                # Very poor website = urgent
                if wa.score < 20:
                    urgency += 50
                elif wa.score < 40:
                    urgency += 35
                elif wa.score < 60:
                    urgency += 20
                
                # Critical red flags increase urgency
                critical = ["No SSL", "Not mobile friendly", "No contact form", "Very slow"]
                for flag in wa.red_flags:
                    if any(c.lower() in flag.lower() for c in critical):
                        urgency += 10
        
        # High reviews but poor web presence = urgent leakage
        if lead.review_count and lead.review_count > 200:
            if not lead.website_url:
                urgency += 15
            elif wa and wa.score < 50:
                urgency += 15
        
        # No booking for hospitality
        hospitality = ["hotel", "restaurant", "cafe", "clinic", "salon", "dentist"]
        if any(h in lead.category.lower() for h in hospitality):
            if wa and not wa.has_booking_system and not wa.has_contact_form:
                urgency += 15
        
        return max(0, min(100, urgency))
    
    def score(self, lead: BusinessLead) -> LeadScore:
        wa = lead.website_analysis
        website_quality = wa.score if wa and wa.exists else 0
        growth_potential = self._calculate_growth_potential(lead)
        urgency = self._calculate_urgency(lead, wa)
        estimated_budget, budget_reason = self._estimate_budget(lead, growth_potential)
        
        # Main lead score = weighted combination
        # Philosophy:
        # - No website businesses are top priority (40 pts base)
        # - Poor website (40 pts max but reduced by quality)
        # - Reviews + Rating (20 pts)
        # - Growth potential (15 pts)
        # - Urgency (25 pts)
        
        total = 0
        
        if not lead.website_url or (wa and not wa.exists):
            total += 40  # No website = 40 base
        else:
            # Website exists, score inverse to quality
            # Score 0 website => 35 pts, score 100 website => 0 pts
            poor_quality_points = max(0, 35 - (website_quality / 100 * 35))
            total += poor_quality_points
            if wa and wa.score < 50:
                total += 10  # bonus for outdated
        
        # Reviews
        if lead.review_count:
            if lead.review_count > 500:
                total += 20
            elif lead.review_count > 200:
                total += 15
            elif lead.review_count > 100:
                total += 10
            elif lead.review_count > 30:
                total += 5
        
        # Rating
        if lead.google_rating:
            if lead.google_rating >= 4.7:
                total += 10
            elif lead.google_rating >= 4.3:
                total += 7
            elif lead.google_rating >= 4.0:
                total += 4
        
        # Growth potential contribution
        total += (growth_potential / 100) * 15
        
        # Urgency contribution
        total += (urgency / 100) * 25
        
        # Cap and add bonuses
        if lead.review_count and lead.review_count > 100 and (not lead.website_url or (wa and wa.score < 40)):
            total += 5  # extra for high reviews + no/poor site
        
        total_score = int(max(0, min(100, total)))
        
        # Probability mapping
        if total_score >= 85:
            prob = "Very High"
            priority = LeadPriority.VERY_HIGH
        elif total_score >= 65:
            prob = "High"
            priority = LeadPriority.HIGH
        elif total_score >= 40:
            prob = "Medium"
            priority = LeadPriority.MEDIUM
        else:
            prob = "Low"
            priority = LeadPriority.LOW
        
        return LeadScore(
            total_score=total_score,
            probability=prob,
            urgency_score=urgency,
            website_quality_score=website_quality,
            growth_potential=growth_potential,
            estimated_budget=estimated_budget,
            budget_reasoning=budget_reason,
            priority=priority
        )

def score_lead(lead: BusinessLead) -> LeadScore:
    scorer = LeadScorer()
    return scorer.score(lead)
