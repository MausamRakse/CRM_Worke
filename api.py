import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
from dotenv import load_dotenv

from apollo_lead_gen import ApolloClient, AIAgent, Exporter
from apollo_lead_gen.models import Lead, LeadFilter
from apollo_lead_gen.client import INDUSTRY_TAXONOMY

load_dotenv()
api_key = os.getenv("APOLLO_API_KEY")

app = FastAPI(
    title="Apollo Lead Generation API",
    description="API for parsing natural language prompts to fetch leads from Apollo.",
    version="1.0.0"
)

# Enable CORS for frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class PromptRequest(BaseModel):
    prompt: Optional[str] = ""
    industry_targets: Optional[List[str]] = []
    locations: Optional[List[str]] = []
    job_titles: Optional[List[str]] = []
    company_sizes: Optional[List[str]] = []
    keywords: Optional[List[str]] = []
    limit: Optional[int] = 10

class LeadResponse(BaseModel):
    leads: List[Lead]

@app.post("/api/leads", response_model=LeadResponse)
def get_leads_from_prompt(request: PromptRequest):
    if not api_key:
        raise HTTPException(status_code=500, detail="APOLLO_API_KEY is not set in the environment.")
    
    try:
        agent = AIAgent()
        # If structured filters are provided, use them directly (highest priority)
        has_structured_filters = (
            (request.industry_targets and len(request.industry_targets) > 0)
            or (request.locations and len(request.locations) > 0)
            or (request.job_titles and len(request.job_titles) > 0)
        )
        if has_structured_filters:
            filters = agent.parse_from_dict({
                "industries": request.industry_targets or [],
                "locations": request.locations or [],
                "job_titles": request.job_titles or [],
                "company_sizes": request.company_sizes or [],
                "keywords": request.keywords or [],
                "limit": request.limit or 10,
            })
        elif request.prompt:
            # Fall back to NLP parsing if only a text prompt is provided
            filters = agent.parse_user_query(request.prompt)
            if request.limit and request.limit != 10:
                filters.limit = request.limit
        else:
            filters = LeadFilter(limit=request.limit or 10)

        # Then, use the Apollo Client with the parsed filters to search for leads
        client = ApolloClient(api_key=api_key)
        leads = client.search_leads(filters)
        
        # Ensure output directory exists for exporter
        if not os.path.exists("output"):
            os.makedirs("output")

        exporter = Exporter(output_dir="output")
        exporter.export_json(leads, "apollo_leads")
        exporter.export_csv(leads, "apollo_leads")
        exporter.export_pdf(leads, "apollo_leads")
        
        return LeadResponse(leads=leads)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/industries")
def get_supported_industries():
    """Returns the list of supported industry labels and their Apollo taxonomy mappings."""
    return {
        "industries": list(INDUSTRY_TAXONOMY.keys()),
        "taxonomy": INDUSTRY_TAXONOMY,
    }

@app.get("/api/download/pdf")
def download_pdf():
    file_path = "output/apollo_leads.pdf"
    if os.path.exists(file_path):
        return FileResponse(file_path, media_type="application/pdf", filename="apollo_leads.pdf")
    raise HTTPException(status_code=404, detail="PDF file not found. Generate leads first.")

# Serve frontend files
app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    index_path = os.path.join("frontend", "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r") as f:
            return f.read()
    return "Frontend index.html not found."
