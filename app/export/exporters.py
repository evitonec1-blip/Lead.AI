"""
Export Options: CSV, Excel, Google Sheets (via CSV link), JSON, PDF Report, Markdown
"""
import json
import csv
import io
from typing import List, Dict, Optional
import pandas as pd
from fpdf import FPDF
from datetime import datetime
from ..models import BusinessLead, SearchResult

class Exporter:
    @staticmethod
    def to_table_data(leads: List[BusinessLead]) -> List[Dict]:
        return [lead.to_table_row() for lead in leads]
    
    @staticmethod
    def to_csv(leads: List[BusinessLead]) -> str:
        if not leads:
            return ""
        data = Exporter.to_table_data(leads)
        # Use pandas for safety
        df = pd.DataFrame(data)
        output = io.StringIO()
        df.to_csv(output, index=False)
        return output.getvalue()
    
    @staticmethod
    def to_excel(leads: List[BusinessLead], path: str):
        data = Exporter.to_table_data(leads)
        df = pd.DataFrame(data)
        # Add extra sheets: detailed analysis
        with pd.ExcelWriter(path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name="Leads Overview", index=False)
            
            # Detailed sheet
            detailed = []
            for lead in leads:
                wa = lead.website_analysis
                ls = lead.lead_score
                detailed.append({
                    "Business": lead.business_name,
                    "Category": lead.category,
                    "Address": lead.address,
                    "Phone": lead.phone,
                    "Email": lead.email,
                    "Website": lead.website_url,
                    "Rating": lead.google_rating,
                    "Reviews": lead.review_count,
                    "Website Score": wa.score if wa else 0,
                    "SEO Score": wa.seo_score if wa else 0,
                    "Performance": wa.performance_score if wa else 0,
                    "Mobile Score": wa.mobile_score if wa else 0,
                    "Red Flags": "; ".join(wa.red_flags) if wa else "",
                    "Strengths": "; ".join(wa.strengths) if wa else "",
                    "Lead Score": ls.total_score if ls else 0,
                    "Priority": ls.priority.value if ls else "",
                    "Probability": ls.probability if ls else "",
                    "Budget": ls.estimated_budget.value if ls else "",
                    "Recommended Services": "; ".join(lead.recommended_services),
                    "AI Insight": lead.ai_insight,
                    "Google Maps": lead.google_maps_url,
                    "Social FB": lead.social_media.facebook,
                    "Social IG": lead.social_media.instagram,
                })
            df2 = pd.DataFrame(detailed)
            df2.to_excel(writer, sheet_name="Detailed Analysis", index=False)
    
    @staticmethod
    def to_json(leads: List[BusinessLead], pretty: bool = True) -> str:
        # Serialize via Pydantic model_dump
        data = [lead.model_dump(mode='json') for lead in leads]
        return json.dumps(data, indent=2 if pretty else None, default=str)
    
    @staticmethod
    def to_markdown(leads: List[BusinessLead]) -> str:
        if not leads:
            return "# No leads found"
        headers = ["Business","Category","Location","Rating","Reviews","Website","Website Score","Lead Score","Priority","Recommended Service","Email","Phone","Google Maps","Notes"]
        md = "# LeadHunter AI – Qualified Leads\n\n"
        md += f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}\n\n"
        md += "| " + " | ".join(headers) + " |\n"
        md += "| " + " | ".join(["---"]*len(headers)) + " |\n"
        for lead in leads:
            row = lead.to_table_row()
            # Escape pipes
            values = [str(row.get(h,"")).replace("|","\\|").replace("\n"," ") for h in headers]
            md += "| " + " | ".join(values) + " |\n"
        
        md += "\n\n## Detailed Insights\n\n"
        for lead in leads:
            md += f"### {lead.business_name} – {lead.category}\n"
            md += f"- **Address**: {lead.address}\n"
            md += f"- **Rating**: {lead.google_rating} ({lead.review_count} reviews)\n"
            md += f"- **Website**: {lead.website_url or 'No Website'}\n"
            md += f"- **Website Score**: {lead.website_analysis.score if lead.website_analysis else 0}/100\n"
            md += f"- **Lead Score**: {lead.lead_score.total_score if lead.lead_score else 0} ({lead.lead_score.priority.value if lead.lead_score else 'N/A'})\n"
            md += f"- **Budget**: {lead.lead_score.estimated_budget.value if lead.lead_score else 'N/A'} – {lead.lead_score.budget_reasoning if lead.lead_score else ''}\n"
            md += f"- **AI Insight**: {lead.ai_insight}\n"
            md += f"- **Recommended**: {', '.join(lead.recommended_services)}\n"
            md += f"- **Contact**: {lead.email or ''} / {lead.phone or ''}\n"
            md += f"- **Maps**: {lead.google_maps_url}\n\n"
        return md
    
    @staticmethod
    def _sanitize_pdf(text: str) -> str:
        if not text:
            return ""
        # Replace problematic unicode with ascii equivalents
        replacements = {
            "–": "-", "—": "-", "★": "*", "’": "'", "‘": "'", "“": '"', "”": '"',
            "•": "-", "…": "...", "→": "->", "👋": "", "📧": "", "💡": "", "🔴": "", "🟢": "",
        }
        for k, v in replacements.items():
            text = text.replace(k, v)
        # Encode to latin-1 with replacement
        return text.encode("latin-1", "replace").decode("latin-1")

    @staticmethod
    def to_pdf(leads: List[BusinessLead], path: str, search_result=None):
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        
        # Title
        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, Exporter._sanitize_pdf("LeadHunter AI - Qualified Leads Report"), ln=True, align="C")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 8, f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} | Leads: {len(leads)}", ln=True, align="C")
        pdf.ln(5)
        
        # Metrics if available
        if search_result and search_result.metrics:
            m = search_result.metrics
            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(0, 8, "Dashboard Metrics", ln=True)
            pdf.set_font("Helvetica", "", 10)
            metrics_text = (
                f"Businesses Found: {m.businesses_found} | Qualified Leads: {m.qualified_leads} | "
                f"Avg Website Score: {m.average_website_score:.1f} | Avg Lead Score: {m.average_lead_score:.1f}\n"
                f"Without Websites: {m.businesses_without_websites} | Needing Redesign: {m.businesses_needing_redesign} | "
                f"Avg Rating: {m.average_google_rating:.1f}\n"
            )
            pdf.multi_cell(0, 5, metrics_text)
            pdf.ln(3)
        
        # Table header
        pdf.set_font("Helvetica", "B", 9)
        col_widths = [40, 20, 12, 12, 15, 15, 25]
        headers = ["Business", "Category", "Rating", "Reviews", "W Score", "L Score", "Priority"]
        for i, h in enumerate(headers):
            pdf.cell(col_widths[i], 7, Exporter._sanitize_pdf(h), border=1)
        pdf.ln()
        
        # Rows
        pdf.set_font("Helvetica", "", 8)
        for lead in leads[:100]:  # Limit to 100 for PDF readability
            wa_score = lead.website_analysis.score if lead.website_analysis else 0
            l_score = lead.lead_score.total_score if lead.lead_score else 0
            prio = lead.lead_score.priority.value if lead.lead_score else ""
            row = [
                Exporter._sanitize_pdf(lead.business_name[:22]),
                Exporter._sanitize_pdf(lead.category[:12]),
                str(lead.google_rating or ""),
                str(lead.review_count or ""),
                str(wa_score),
                str(l_score),
                Exporter._sanitize_pdf(prio)
            ]
            for i, val in enumerate(row):
                pdf.cell(col_widths[i], 6, val, border=1)
            pdf.ln()
        
        pdf.ln(5)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, Exporter._sanitize_pdf("Detailed Lead Analysis"), ln=True)
        pdf.set_font("Helvetica", "", 9)
        for lead in leads[:20]:  # Detailed for top 20
            pdf.set_font("Helvetica", "B", 10)
            title = Exporter._sanitize_pdf(f"{lead.business_name} - {lead.category} (Lead {lead.lead_score.total_score if lead.lead_score else 0})")
            pdf.cell(0, 6, title, ln=True)
            pdf.set_font("Helvetica", "", 9)
            detail_text = Exporter._sanitize_pdf(
                f"Address: {lead.address}\n"
                f"Rating: {lead.google_rating} ({lead.review_count} reviews)\n"
                f"Website: {lead.website_url or 'No Website'} Score: {lead.website_analysis.score if lead.website_analysis else 0}\n"
                f"Insight: {lead.ai_insight}\n"
                f"Services: {', '.join(lead.recommended_services)}\n"
                f"Email: {lead.email or 'N/A'} Phone: {lead.phone or 'N/A'}\n"
                f"Maps: {lead.google_maps_url}\n"
                f"Sales Message: {lead.personalized_message[:500] if lead.personalized_message else ''}...\n"
            )
            pdf.multi_cell(0, 5, detail_text)
            pdf.ln(3)
        
        pdf.output(path)

def export_leads(leads: List[BusinessLead], format: str, output_path: Optional[str] = None) -> str:
    """
    Unified export. If output_path not given, returns content string for csv/json/md.
    For excel/pdf, requires output_path.
    """
    fmt = format.lower()
    if fmt == "csv":
        content = Exporter.to_csv(leads)
        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(content)
        return content
    elif fmt in ["xlsx","excel"]:
        if not output_path:
            raise ValueError("output_path required for Excel export")
        Exporter.to_excel(leads, output_path)
        return output_path
    elif fmt == "json":
        content = Exporter.to_json(leads)
        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(content)
        return content
    elif fmt in ["md","markdown"]:
        content = Exporter.to_markdown(leads)
        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(content)
        return content
    elif fmt == "pdf":
        if not output_path:
            raise ValueError("output_path required for PDF export")
        Exporter.to_pdf(leads, output_path)
        return output_path
    else:
        raise ValueError(f"Unsupported format {format}")
