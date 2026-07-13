from typing import List
from ..models import WebsiteAnalysis

CRITICAL_FLAGS = [
    "No SSL",
    "No website found",
    "Website unreachable",
    "Not mobile friendly",
    "No clear CTA",
    "No contact form"
]

def detect_red_flags(analysis: WebsiteAnalysis) -> List[str]:
    """Return sorted red flags by severity"""
    if not analysis.exists:
        return ["No website found - highest priority opportunity"]
    
    flags = analysis.red_flags.copy()
    
    # Rank: critical first
    def severity(flag: str) -> int:
        for i, crit in enumerate(CRITICAL_FLAGS):
            if crit.lower() in flag.lower():
                return i
        return 99
    
    return sorted(flags, key=severity)

def get_red_flag_summary(analysis: WebsiteAnalysis) -> str:
    flags = detect_red_flags(analysis)
    if not flags:
        return "No major issues detected"
    if len(flags) == 1:
        return flags[0]
    return f"{len(flags)} issues: {', '.join(flags[:3])}" + ("..." if len(flags) > 3 else "")
