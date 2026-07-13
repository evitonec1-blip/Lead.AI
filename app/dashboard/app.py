"""
Streamlit Dashboard - LeadHunter AI
Run: streamlit run app/dashboard/app.py
"""
import streamlit as st
import pandas as pd
import sys
import os

# Add parent to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from app.models import SearchFilters
from app.search import GoogleMapsSearcher, OSMSearcher, parse_query
from app.search.web_enrichment import enrich_leads
from app.analysis import WebsiteAnalyzer, LeadScorer
from app.insights import InsightGenerator, ContactStrategyGenerator
from app.dashboard.metrics import calculate_metrics
from app.export import Exporter

st.set_page_config(
    page_title="LeadHunter AI",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header { font-size: 2.5rem; font-weight: 800; background: linear-gradient(90deg,#667eea,#764ba2); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
    .metric-card { background: white; padding: 15px; border-radius: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
    .priority-very-high { background:#dc3545; color:white; padding:3px 10px; border-radius:12px; font-size:0.8rem; }
    .priority-high { background:#fd7e14; color:white; padding:3px 10px; border-radius:12px; font-size:0.8rem; }
    .priority-medium { background:#ffc107; color:black; padding:3px 10px; border-radius:12px; font-size:0.8rem; }
    .priority-low { background:#6c757d; color:white; padding:3px 10px; border-radius:12px; font-size:0.8rem; }
</style>
""", unsafe_allow_html=True)

def orchestrate_search(filters, progress_callback=None):
    leads = []
    gmaps = GoogleMapsSearcher()
    if gmaps.is_available():
        if progress_callback: progress_callback("Using Google Places API...")
        leads = gmaps.search(filters)
    
    if len(leads) < filters.num_leads:
        if progress_callback: progress_callback("Supplementing with OpenStreetMap (free)...")
        osm = OSMSearcher()
        remaining = filters.num_leads - len(leads)
        orig = filters.num_leads
        filters.num_leads = remaining
        osm_leads = osm.search(filters)
        filters.num_leads = orig
        existing = {(l.business_name.lower(), (l.address or "")[:30].lower()) for l in leads}
        for ol in osm_leads:
            key = (ol.business_name.lower(), (ol.address or "")[:30].lower())
            if key not in existing:
                leads.append(ol)
    
    if progress_callback: progress_callback(f"Found {len(leads)} businesses, enriching...")
    leads = enrich_leads(leads, max_enrich=15)
    
    if progress_callback: progress_callback("Analyzing websites...")
    analyzer = WebsiteAnalyzer()
    scorer = LeadScorer()
    insight_gen = InsightGenerator()
    contact_gen = ContactStrategyGenerator()
    
    for i, lead in enumerate(leads):
        if progress_callback:
            progress_callback(f"Analyzing {i+1}/{len(leads)}: {lead.business_name}")
        lead.website_analysis = analyzer.analyze(lead.website_url)
        lead.lead_score = scorer.score(lead)
        insight_gen.enrich_lead(lead)
        contact_gen.enrich_lead(lead)
    
    leads.sort(key=lambda x: x.lead_score.total_score if x.lead_score else 0, reverse=True)
    return leads

# Sidebar - Filters
with st.sidebar:
    st.markdown("## 🎯 LeadHunter AI")
    st.markdown("Find high-quality web design leads from Google Maps")
    st.divider()
    
    # Natural Language Search
    st.markdown("### 🤖 AI Natural Search")
    natural_query = st.text_input(
        "Describe what you need",
        placeholder='e.g. Restaurants in Paris with outdated websites',
        help='Examples: "Dentists in Tunisia without websites", "Hotels in Dubai with more than 200 reviews"'
    )
    if natural_query:
        if st.button("Parse Query 🔍"):
            parsed = parse_query(natural_query)
            st.session_state['parsed_filters'] = parsed
            st.success(f"Parsed: {parsed.business_type} in {parsed.get_location_query()}")
            st.json(parsed.model_dump())
    
    st.divider()
    st.markdown("### 🔧 Filters")
    
    # Use parsed filters if available
    default_type = "Restaurants"
    default_city = ""
    default_country = ""
    if 'parsed_filters' in st.session_state:
        pf = st.session_state['parsed_filters']
        default_type = pf.business_type
        default_city = pf.city or ""
        default_country = pf.country or ""
    
    business_type = st.selectbox(
        "Business Type",
        ["Restaurants","Bakeries","Hotels","Dentists","Doctors","Lawyers","Car Rental","Car Dealerships",
         "Real Estate Agencies","Construction Companies","Insurance Agencies","Gyms","Hair Salons",
         "Beauty Centers","Medical Clinics","Schools","Universities","Coffee Shops","Furniture Stores",
         "Pharmacies","Veterinarians","Architects","Travel Agencies","Logistics Companies",
         "Accounting Firms","Marketing Agencies","Manufacturers","Resorts","Custom..."],
        index=0
    )
    if business_type == "Custom...":
        business_type = st.text_input("Custom business type", "Restaurants")
    
    col1, col2 = st.columns(2)
    with col1:
        city = st.text_input("City", value=default_city, placeholder="Paris")
    with col2:
        country = st.text_input("Country", value=default_country, placeholder="France")
    
    region = st.text_input("Region / State", placeholder="Ile-de-France")
    radius = st.slider("Radius (km)", 1, 100, 5)
    num_leads = st.slider("Number of Leads", 5, 100, 25)
    
    st.markdown("#### Advanced")
    min_rating = st.slider("Min Google Rating", 0.0, 5.0, 0.0, 0.5)
    min_reviews = st.number_input("Min Reviews", 0, 1000, 0)
    has_website = st.selectbox("Has Website", ["doesnt_matter","yes","no"])
    only_outdated = st.checkbox("Only outdated websites")
    
    search_btn = st.button("🚀 Hunt Leads", type="primary", use_container_width=True)

# Main Content
st.markdown('<div class="main-header">LeadHunter AI – Web Agency Lead Engine</div>', unsafe_allow_html=True)
st.markdown("Discover businesses that need a new website or redesign, ranked by probability of becoming paying clients.")

if not search_btn and 'leads' not in st.session_state:
    # Welcome screen
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        ### 🎯 How it Works
        1. **Search** Google Maps + OSM for businesses
        2. **Analyze** websites (design, SEO, speed, mobile, security)
        3. **Score** leads by buying probability
        4. **Generate** personalized outreach
        """)
    with col2:
        st.markdown("""
        ### 💎 What You Get
        - Business Name, Rating, Reviews, Phone, Email (public)
        - Website Score 0-100 + Red Flags
        - Lead Score + Budget Estimate ($-$$$$)
        - AI Insights & Recommended Services
        - Cold Email, LinkedIn, Phone Scripts
        """)
    with col3:
        st.markdown("""
        ### 📤 Export Options
        - CSV / Excel for CRM
        - JSON for automation
        - PDF Report for clients
        - Markdown for docs
        - Google Sheets link
        """)
    
    st.info("👈 Configure filters in sidebar and click 'Hunt Leads' to start. No API key required – uses OpenStreetMap free fallback (set GOOGLE_PLACES_API_KEY in .env for Google Maps).")
    
    # Demo natural language examples
    st.markdown("#### Try AI Natural Searches:")
    examples = [
        "Restaurants in Paris with outdated websites",
        "Dentists in Tunisia without websites",
        "Hotels in Dubai with more than 200 reviews",
        "Car rental companies in France with poor SEO",
        "Bakeries in Sousse",
        "Law firms in Montreal"
    ]
    cols = st.columns(3)
    for i, ex in enumerate(examples):
        with cols[i % 3]:
            if st.button(ex, key=f"ex_{i}"):
                st.session_state['natural_query'] = ex
                st.rerun()

else:
    if search_btn:
        # Build filters
        if natural_query:
            filters = parse_query(natural_query)
            # Override with sidebar values if set
            if city: filters.city = city
            if country: filters.country = country
            if region: filters.region = region
            filters.radius_km = radius
            filters.num_leads = num_leads
            if min_rating > 0: filters.min_rating = min_rating
            if min_reviews > 0: filters.min_reviews = min_reviews
            filters.has_website = has_website
            filters.only_outdated = only_outdated
        else:
            filters = SearchFilters(
                business_type=business_type,
                country=country or None,
                region=region or None,
                city=city or None,
                radius_km=radius,
                num_leads=num_leads,
                min_rating=min_rating if min_rating>0 else None,
                min_reviews=min_reviews if min_reviews>0 else None,
                has_website=has_website,
                only_outdated=only_outdated
            )
        
        # Progress
        progress_text = st.empty()
        progress_bar = st.progress(0)
        
        def progress_cb(msg):
            progress_text.text(msg)
        
        try:
            leads = orchestrate_search(filters, progress_callback=progress_cb)
            st.session_state['leads'] = leads
            st.session_state['filters'] = filters
            st.session_state['metrics'] = calculate_metrics(leads)
            progress_bar.progress(100)
            progress_text.text("✅ Done!")
        except Exception as e:
            st.error(f"Search failed: {e}")
            import traceback; st.code(traceback.format_exc())
    
    # Display results if available
    if 'leads' in st.session_state:
        leads = st.session_state['leads']
        metrics = st.session_state['metrics']
        filters = st.session_state['filters']
        
        # Dashboard Metrics
        st.markdown("## 📊 Dashboard Metrics")
        c1,c2,c3,c4,c5,c6,c7,c8 = st.columns(8)
        c1.metric("Found", metrics.businesses_found)
        c2.metric("Qualified", metrics.qualified_leads)
        c3.metric("Avg Web Score", f"{metrics.average_website_score}")
        c4.metric("Avg Lead Score", f"{metrics.average_lead_score}")
        c5.metric("No Website", metrics.businesses_without_websites)
        c6.metric("Need Redesign", metrics.businesses_needing_redesign)
        c7.metric("Avg Rating", f"{metrics.average_google_rating}★")
        c8.metric("Very High Priority", metrics.total_very_high_priority)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("**Top Categories**")
            st.json(metrics.top_categories)
        with col2:
            st.markdown("**Top Cities**")
            st.json(metrics.top_cities)
        with col3:
            st.markdown("**Estimated Value**")
            st.metric("Total Pipeline", metrics.estimated_total_value)
        
        st.divider()
        
        # Main table
        st.markdown("## 📋 Leads Table (Ranked by Lead Score)")
        
        # Build dataframe
        rows = []
        for lead in leads:
            rows.append({
                "Business": lead.business_name,
                "Category": lead.category,
                "Location": (lead.address or "")[:50],
                "Rating": lead.google_rating or 0,
                "Reviews": lead.review_count or 0,
                "Website": lead.website_url or "No Website",
                "Website Score": lead.website_analysis.score if lead.website_analysis else 0,
                "Lead Score": lead.lead_score.total_score if lead.lead_score else 0,
                "Priority": lead.lead_score.priority.value if lead.lead_score else "Low",
                "Budget": lead.lead_score.estimated_budget.value if lead.lead_score else "$",
                "Recommended": ", ".join(lead.recommended_services[:2]),
                "Email": lead.email or "N/A",
                "Phone": lead.phone or "N/A",
                "Maps": lead.google_maps_url or "",
                "Insight": lead.ai_insight or ""
            })
        df = pd.DataFrame(rows)
        
        # Filters on table
        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1:
            min_lead_score = st.slider("Min Lead Score", 0, 100, 0)
        with col_f2:
            priority_filter = st.multiselect("Priority", ["Very High","High","Medium","Low"], default=["Very High","High","Medium","Low"])
        with col_f3:
            website_filter = st.selectbox("Website Status", ["All","No Website","Has Website","Poor (<50)"])
        
        filtered_df = df[
            (df["Lead Score"] >= min_lead_score) &
            (df["Priority"].isin(priority_filter))
        ]
        if website_filter == "No Website":
            filtered_df = filtered_df[filtered_df["Website"] == "No Website"]
        elif website_filter == "Has Website":
            filtered_df = filtered_df[filtered_df["Website"] != "No Website"]
        elif website_filter == "Poor (<50)":
            filtered_df = filtered_df[filtered_df["Website Score"] < 50]
        
        st.dataframe(filtered_df, use_container_width=True, height=400)
        
        # Export
        st.markdown("### 📤 Export")
        ec1, ec2, ec3, ec4, ec5 = st.columns(5)
        with ec1:
            csv_data = Exporter.to_csv(leads)
            st.download_button("⬇️ CSV", csv_data, file_name=f"leads_{filters.city or 'world'}.csv", mime="text/csv")
        with ec2:
            json_data = Exporter.to_json(leads)
            st.download_button("⬇️ JSON", json_data, file_name=f"leads_{filters.city or 'world'}.json", mime="application/json")
        with ec3:
            md_data = Exporter.to_markdown(leads)
            st.download_button("⬇️ Markdown", md_data, file_name=f"leads_{filters.city or 'world'}.md", mime="text/markdown")
        with ec4:
            # Excel via bytes
            import io
            output = io.BytesIO()
            # Create Excel in memory
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name="Leads")
            output.seek(0)
            st.download_button("⬇️ Excel", output, file_name=f"leads_{filters.city or 'world'}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        with ec5:
            st.info("PDF via API / CLI: python -m app.cli --export pdf")
        
        # Detailed view
        st.divider()
        st.markdown("## 🔍 Detailed Lead View")
        selected_business = st.selectbox("Select business for deep dive", [l.business_name for l in leads])
        selected = next((l for l in leads if l.business_name == selected_business), None)
        
        if selected:
            col_a, col_b = st.columns([2,1])
            with col_a:
                st.markdown(f"### {selected.business_name} – {selected.category}")
                st.markdown(f"**Address**: {selected.address}")
                st.markdown(f"**Rating**: {selected.google_rating}★ ({selected.review_count} reviews)")
                st.markdown(f"**Website**: {selected.website_url or 'No Website'}")
                if selected.website_analysis:
                    wa = selected.website_analysis
                    st.markdown(f"**Website Score**: {wa.score}/100 (SEO {wa.seo_score}, Perf {wa.performance_score}, Mobile {wa.mobile_score}, Security {wa.security_score})")
                    st.markdown(f"**Load Time**: {wa.load_time_ms}ms | Size: {wa.page_size_kb}KB | SSL: {wa.has_ssl}")
                    st.markdown("**Red Flags**:")
                    for flag in wa.red_flags:
                        st.markdown(f"- 🔴 {flag}")
                    st.markdown("**Strengths**:")
                    for s in wa.strengths:
                        st.markdown(f"- 🟢 {s}")
                if selected.lead_score:
                    ls = selected.lead_score
                    st.markdown(f"**Lead Score**: {ls.total_score}/100 – {ls.probability} ({ls.priority.value})")
                    st.markdown(f"**Urgency**: {ls.urgency_score} | Growth: {ls.growth_potential} | Budget: {ls.estimated_budget.value}")
                    st.markdown(f"*Budget reasoning*: {ls.budget_reasoning}")
                st.markdown(f"**AI Insight**: {selected.ai_insight}")
                st.markdown(f"**Recommended**: {', '.join(selected.recommended_services)}")
                st.markdown(f"**Contact**: Email {selected.email or 'N/A'} | Phone {selected.phone or 'N/A'}")
                st.markdown(f"**Maps**: [{selected.google_maps_url}]({selected.google_maps_url})")
                if selected.social_media:
                    sm = selected.social_media
                    socials = []
                    if sm.facebook: socials.append(f"[FB]({sm.facebook})")
                    if sm.instagram: socials.append(f"[IG]({sm.instagram})")
                    if sm.linkedin: socials.append(f"[LinkedIn]({sm.linkedin})")
                    if socials: st.markdown(f"**Social**: {' | '.join(socials)}")
            
            with col_b:
                st.markdown("### 📧 Outreach Strategy")
                if selected.contact_strategy:
                    cs = selected.contact_strategy
                    tab1, tab2, tab3, tab4, tab5 = st.tabs(["Email","LinkedIn","Phone","WhatsApp","SMS"])
                    with tab1:
                        st.text_area("Cold Email", cs.cold_email, height=300)
                    with tab2:
                        st.text_area("LinkedIn", cs.linkedin_message, height=150)
                    with tab3:
                        st.text_area("Phone Script", cs.phone_script, height=350)
                    with tab4:
                        st.text_area("WhatsApp", cs.whatsapp, height=200)
                    with tab5:
                        st.text_area("SMS", cs.sms, height=100)
                st.markdown("### 💌 Personalized Message")
                st.text_area("Full Sales Message", selected.personalized_message or "", height=300)
