import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List

from apollo_lead_gen import ApolloClient, AIAgent, Exporter
from apollo_lead_gen.models import Lead, LeadFilter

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
    allow_origins=["*"],  # Allows all origins, adjust appropriately in production
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods (GET, POST, etc.)
    allow_headers=["*"],  # Allows all headers
)

from typing import List, Optional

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
        # First, parse the natural language query into filters using the AI Agent
        agent = AIAgent()
        if request.prompt:
            filters = agent.parse_user_query(request.prompt)
        else:
            filters = LeadFilter()
        
        # Merge explicit filters from frontend if provided
        if request.industry_targets:
            filters.industry_targets.extend(request.industry_targets)
            filters.industry_targets = list(set(filters.industry_targets))
        if request.locations:
            filters.locations.extend(request.locations)
            filters.locations = list(set(filters.locations))
        if request.job_titles:
            filters.job_titles.extend(request.job_titles)
            filters.job_titles = list(set(filters.job_titles))
        if request.company_sizes:
            filters.company_sizes.extend(request.company_sizes)
            filters.company_sizes = list(set(filters.company_sizes))
        if request.keywords:
            filters.keywords.extend(request.keywords)
            filters.keywords = list(set(filters.keywords))
        if request.limit and request.limit != 10:
            filters.limit = request.limit

        # Then, use the Apollo Client with the parsed filters to search for leads
        client = ApolloClient(api_key=api_key)
        leads = client.search_leads(filters)
        
        # Save explicitly to the 'output' directory
        if getattr(client, "logger", None):
            client.logger.info("Exporting records to files...")
        else:
            print("Exporting records to files...")

        exporter = Exporter(output_dir="output")
        exporter.export_json(leads, "apollo_leads")
        exporter.export_csv(leads, "apollo_leads")
        exporter.export_pdf(leads, "apollo_leads")
        
        return LeadResponse(leads=leads)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/download/pdf")
def download_pdf():
    file_path = "output/apollo_leads.pdf"
    if os.path.exists(file_path):
        return FileResponse(file_path, media_type="application/pdf", filename="apollo_leads.pdf")
    raise HTTPException(status_code=404, detail="PDF file not found. Generate leads first.")
