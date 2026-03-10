import json
import pandas as pd
from typing import List, Dict, Any
from .models import Lead
from pathlib import Path
from fpdf import FPDF

class Exporter:
    def __init__(self, output_dir: str = "output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export_json(self, leads: List[Lead], filename: str) -> str:
        data = {"leads": [lead.dict() for lead in leads]}
        filepath = self.output_dir / f"{filename}.json"
        
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)
            
        return str(filepath)

    def export_csv(self, leads: List[Lead], filename: str) -> str:
        data = [lead.dict() for lead in leads]
        df = pd.DataFrame(data)
        filepath = self.output_dir / f"{filename}.csv"
        
        df.to_csv(filepath, index=False)
        return str(filepath)
        
    def export_pdf(self, leads: List[Lead], filename: str) -> str:
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        
        # Title
        pdf.set_font("Arial", 'B', 16)
        pdf.cell(200, 10, "Lead Generation Report", ln=True, align='C')
        pdf.ln(10)
        
        # Summary
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(200, 10, f"Total Leads Extracted: {len(leads)}", ln=True)
        pdf.ln(10)
        
        pdf.set_font("Arial", size=10)
        
        for idx, lead in enumerate(leads, 1):
            pdf.set_font("Arial", 'B', 11)
            pdf.cell(0, 10, f"Lead #{idx}: {lead.contact_name} - {lead.company_name}", ln=True)
            
            pdf.set_font("Arial", size=10)
            details = [
                f"Job Title: {lead.job_title}",
                f"Email: {lead.email}",
                f"Phone: {lead.phone}",
                f"LinkedIn: {lead.linkedin}",
                f"Company Industry: {lead.industry}",
                f"Company Size: {lead.company_size}",
                f"Location: {lead.location}",
                f"Website: {lead.website}",
            ]
            
            for detail in details:
                # Basic handling for UTF-8 characters (FPDF basic doesn't support them fully out of the box,
                # but we'll try to encode properly to avoid crashes).
                safe_detail = detail.encode('latin-1', 'replace').decode('latin-1')
                pdf.cell(0, 8, safe_detail, ln=True)
            
            pdf.ln(5)
            
        filepath = self.output_dir / f"{filename}.pdf"
        pdf.output(str(filepath))
        return str(filepath)
