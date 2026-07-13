"""
Contact Strategy Generator

Creates personalized outreach for:
- Cold Email
- LinkedIn Message
- Phone Script
- SMS
- WhatsApp Message
- Instagram DM
"""
from typing import Optional
from ..models import BusinessLead, ContactStrategy

class ContactStrategyGenerator:
    def generate(self, lead: BusinessLead) -> ContactStrategy:
        name = lead.business_name
        cat = lead.category
        city = self._extract_city(lead)
        phone = lead.phone or ""
        reviews = lead.review_count or 0
        rating = lead.google_rating or ""
        wa = lead.website_analysis
        services = ", ".join(lead.recommended_services[:2]) if lead.recommended_services else "Website Redesign"
        
        # Key issue
        issue = "no website"
        if wa:
            if not wa.exists:
                issue = "no website"
            elif wa.red_flags:
                issue = wa.red_flags[0].lower()
            else:
                issue = f"website scoring {wa.score}/100"
        
        # Email
        cold_email = self._gen_email(lead, name, cat, city, reviews, rating, issue, services)
        linkedin = self._gen_linkedin(lead, name, cat, city, reviews, issue)
        phone_script = self._gen_phone(lead, name, cat, city, reviews, rating, issue, services)
        sms = self._gen_sms(name, cat, city, issue)
        whatsapp = self._gen_whatsapp(lead, name, cat, city, reviews, issue, services)
        ig_dm = self._gen_ig(lead, name, cat) if lead.social_media.instagram else None
        
        return ContactStrategy(
            cold_email=cold_email,
            linkedin_message=linkedin,
            phone_script=phone_script,
            sms=sms,
            whatsapp=whatsapp,
            instagram_dm=ig_dm
        )
    
    def _extract_city(self, lead: BusinessLead) -> str:
        if lead.address:
            parts = lead.address.split(",")
            if len(parts) >= 2:
                # Try second last might be city
                return parts[-2].strip().split()[0] if parts[-2].strip() else parts[0].strip()
            return parts[0].strip()
        return "your area"
    
    def _gen_email(self, lead, name, cat, city, reviews, rating, issue, services):
        if not lead.website_url:
            return (
                f"Subject: {name} – {reviews} reviews, 0 website? Quick idea for {city}\n\n"
                f"Hi {name} team,\n\n"
                f"I was looking for {cat} in {city} and saw your {rating}★ rating from {reviews} customers – amazing reputation!\n\n"
                f"But I couldn't find a website. That means when someone searches '{cat} {city}', they land on competitors, not you.\n\n"
                f"We build high-converting websites for {cat}s. Typically: mobile-first, SEO, online booking, 2-week delivery.\n"
                f"Recent result: {cat} in {city} +68% inquiries after launch.\n\n"
                f"Could I send a homepage mockup for {name} (free, no strings)?\n\n"
                f"Best,\n[Your Name]\n"
                f"Reply STOP if not interested."
            )
        else:
            return (
                f"Subject: Idea to fix {issue} at {name}\n\n"
                f"Hi {name},\n\n"
                f"Stumbled on your Google profile – {reviews} reviews, {rating}★, top {cat} in {city}.\n\n"
                f"Checked your site: {issue}. Also noticed {', '.join(lead.website_analysis.red_flags[:2]) if lead.website_analysis and lead.website_analysis.red_flags else 'some conversion blockers'}.\n\n"
                f"We help {cat}s turn their existing traffic into more bookings – service: {services}.\n"
                f"Quick 5-min audit video? No pitch, just actionable fixes.\n\n"
                f"Best,\n[Your Name]\n"
                f"Portfolio: [link]"
            )
    
    def _gen_linkedin(self, lead, name, cat, city, reviews, issue):
        return (
            f"Hi, I help {cat}s in {city} turn Google Maps visibility into website bookings. "
            f"Saw {name} ({reviews} reviews) but {issue}. We boosted a similar {cat} +65% bookings after redesign. "
            f"Open to sharing 2 quick ideas, no pitch? – [Your Name]"
        )
    
    def _gen_phone(self, lead, name, cat, city, reviews, rating, issue, services):
        return (
            f"INTRO (15s):\n"
            f"\"Hi, is this {name}? I'm [Your Name] – I help {cat}s in {city} get more bookings from Google. Do you have 45 seconds?\"\n\n"
            f"VALUE PROP (20s):\n"
            f"\"I found you on Maps – {reviews} reviews at {rating}★, very strong. I noticed {issue} – which usually costs {cat}s about 10-15 lost inquiries a week.\"\n\n"
            f"PAIN QUESTION:\n"
            f"\"How are you currently getting most of your new customers – referrals, Google, walk-ins?\"\n\n"
            f"SOLUTION (20s):\n"
            f"\"We do {services} specifically for {cat}s – 2-week build, SEO-ready, booking integrated. One client in {city} went from 0 to 120 bookings/month.\"\n\n"
            f"CLOSE:\n"
            f"\"Would a free mockup + audit on Monday make sense? 10 minutes, no obligation. What's your email?\"\n\n"
            f"OBJECTION HANDLING:\n"
            f"- 'Already have someone': \"Totally get it. We often do second opinion audits – free video showing what I'd tweak.\"\n"
            f"- 'No budget': \"We have Starter at $/$$ – landing page + Google SEO, pays itself in 2-3 bookings.\"\n"
            f"- 'Send info': \"Perfect – what's best email? I'll send mockup + pricing. When should I follow up?\""
        )
    
    def _gen_sms(self, name, cat, city, issue):
        return (
            f"Hi {name}! Saw your {cat} in {city} on Maps – great reviews! Quick question: dealing with {issue}? "
            f"We help local {cat}s fix that in 2 weeks + boost bookings. Free mockup idea ok? – [Your Name]. Reply STOP to opt out."
        )
    
    def _gen_whatsapp(self, lead, name, cat, city, reviews, issue, services):
        wa_score = lead.website_analysis.score if lead.website_analysis else "N/A"
        return (
            f"Hello {name} team 👋\n\n"
            f"I found you on Google Maps – {reviews} reviews, impressive!\n"
            f"I'm [Your Name], web designer for {cat}s in {city}.\n\n"
            f"Quick observation: {issue} (site score {wa_score}/100). This usually loses 30-40% of potential clients.\n\n"
            f"We specialize in {services}. Can I send a free 60-second video audit with 3 fixes for your business?\n\n"
            f"No spam, just value. Thanks!"
        )
    
    def _gen_ig(self, lead, name, cat):
        return (
            f"Hey {name}! 👋 Love your profile & work as {cat}! Saw you on Google Maps – strong reviews. "
            f"Noticed your link-in-bio could use a stronger site to convert followers → bookings. "
            f"I help {cat}s build IG-friendly websites. Want me to DM a quick idea? 🙂"
        )
    
    def enrich_lead(self, lead: BusinessLead) -> BusinessLead:
        lead.contact_strategy = self.generate(lead)
        return lead

def generate_contact_strategy(leads):
    gen = ContactStrategyGenerator()
    for lead in leads:
        gen.enrich_lead(lead)
    return leads
