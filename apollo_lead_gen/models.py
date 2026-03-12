from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class LeadFilter(BaseModel):
    industry_targets: List[str] = Field(default_factory=list, description="Target Industries. E.g. Software, Finance")
    locations: List[str] = Field(default_factory=list, description="Target Locations. E.g. USA, Canada, California")
    company_sizes: List[str] = Field(default_factory=list, description="Range like '10-200' or explicit categories")
    job_titles: List[str] = Field(default_factory=list, description="Target job titles")
    keywords: List[str] = Field(default_factory=list, description="Target keywords")
    limit: int = Field(default=10, description="Total number of leads to extract")

class ContactInfo(BaseModel):
    contact_name: str
    job_title: str
    email: Optional[str] = None
    phone: Optional[str] = None
    linkedin: Optional[str] = None

class CompanyInfo(BaseModel):
    company_name: str
    industry: Optional[str] = None
    website: Optional[str] = None
    company_size: Optional[str] = None
    location: Optional[str] = None

class Lead(BaseModel):
    company_name: str
    industry: Optional[str] = None
    website: Optional[str] = None
    company_size: Optional[str] = None
    location: Optional[str] = None
    contact_name: str
    job_title: str
    email: Optional[str] = None
    phone: Optional[str] = None
    linkedin: Optional[str] = None

class LeadResponse(BaseModel):
    leads: List[Lead]

