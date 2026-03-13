"""
ApolloClient — Accurate industry-based lead filtering using the Apollo.io API.

Verified endpoints on free/basic plan (as of 2026-03-13):
  ✅  POST /v1/organizations/search   — company search with industry filter (works)
  ✅  POST /v1/contacts/search        — CRM contacts search (no industry data)
  ❌  POST /v1/mixed_people/search    — requires paid plan
  ❌  POST /v1/people/search          — requires paid plan

Primary strategy: use organizations/search which supports organization_industries
with Apollo's exact lowercase taxonomy and returns full company metadata.
"""

import time
import requests
import logging
from typing import Dict, Any, List
from .models import LeadFilter, Lead

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


# ── APOLLO INDUSTRY TAXONOMY ─────────────────────────────────────────────────
# Exact, lowercase strings used by Apollo.io in organization_industries param.
# Maps user-friendly label → list of Apollo API industry values.
INDUSTRY_TAXONOMY: Dict[str, List[str]] = {
    "Information Technology": [
        "information technology & services",
        "computer software",
        "computer & network security",
        "computer hardware",
        "internet",
    ],
    "Artificial Intelligence": [
        "computer software",
        "information technology & services",
        "internet",
        "research",
    ],
    "FinTech": [
        "financial services",
        "banking",
        "insurance",
        "investment management",
        "capital markets",
        "investment banking",
        "venture capital & private equity",
    ],
    "Healthcare": [
        "hospital & health care",
        "medical practice",
        "medical devices",
        "pharmaceuticals",
        "health, wellness & fitness",
        "mental health care",
        "biotechnology",
    ],
    "Education": [
        "e-learning",
        "education management",
        "higher education",
        "primary/secondary education",
        "professional training & coaching",
    ],
    "Manufacturing": [
        "mechanical or industrial engineering",
        "industrial automation",
        "electrical & electronic manufacturing",
        "machinery",
        "plastics",
        "chemicals",
        "food production",
    ],
    "E-commerce": [
        "retail",
        "consumer goods",
        "consumer electronics",
        "internet",
        "supermarkets",
        "wholesale",
    ],
    "Marketing & Advertising": [
        "marketing & advertising",
        "public relations & communications",
        "online media",
        "broadcast media",
        "media production",
    ],
    "Real Estate": [
        "real estate",
        "commercial real estate",
        "construction",
        "architecture & planning",
        "facilities services",
    ],
    "Telecommunications": [
        "telecommunications",
        "wireless",
        "broadcast media",
    ],
    "Logistics & Supply Chain": [
        "logistics & supply chain",
        "transportation/trucking/railroad",
        "package/freight delivery",
        "warehousing",
        "maritime",
        "import and export",
    ],
    "Automotive": [
        "automotive",
        "mechanical or industrial engineering",
    ],
    "Energy & Utilities": [
        "oil & energy",
        "utilities",
        "renewables & environment",
        "mining & metals",
        "environmental services",
    ],
    "Media & Entertainment": [
        "entertainment",
        "online media",
        "broadcast media",
        "music",
        "motion pictures & film",
        "computer games",
        "newspapers",
        "publishing",
    ],
    "Agriculture": [
        "farming",
        "agriculture",
        "food production",
        "food & beverages",
        "ranching",
        "fishery",
    ],
}

# Reverse lookup: Apollo string → user label(s), for response validation
_REVERSE_INDUSTRY_LOOKUP: Dict[str, List[str]] = {}
for _label, _values in INDUSTRY_TAXONOMY.items():
    for _v in _values:
        _REVERSE_INDUSTRY_LOOKUP.setdefault(_v.lower(), []).append(_label)


def resolve_apollo_industries(user_labels: List[str]) -> List[str]:
    """Convert user-facing industry labels → deduplicated Apollo taxonomy strings."""
    resolved: List[str] = []
    for label in user_labels:
        mapped = INDUSTRY_TAXONOMY.get(label, [])
        if mapped:
            for val in mapped:
                if val not in resolved:
                    resolved.append(val)
        else:
            fallback = label.lower()
            if fallback not in resolved:
                resolved.append(fallback)
    return resolved


def industry_matches_targets(industry_str: str, target_labels: List[str]) -> bool:
    """Return True if the Apollo industry string belongs to any target label."""
    if not target_labels or not industry_str:
        return True
    candidate = industry_str.strip().lower()
    matching = _REVERSE_INDUSTRY_LOOKUP.get(candidate, [])
    return any(label in matching for label in target_labels)


def _parse_employee_range(size_str: str) -> str:
    """
    Convert company size string to Apollo employee range format.
    Apollo expects comma-separated range: '1,200' not '1-200'.
    """
    size_str = size_str.strip()
    if "-" in size_str:
        parts = size_str.split("-", 1)
        return f"{parts[0].strip()},{parts[1].strip()}"
    elif "+" in size_str:
        num = size_str.replace("+", "").strip()
        return f"{num},10000000"
    return size_str  # Already correct or unknown format


class ApolloClient:
    """
    Apollo.io API client with accurate industry-based filtering.

    Uses POST /v1/organizations/search (free-plan compatible) with Apollo's
    exact `organization_industries` taxonomy for precise company filtering.
    """

    BASE_URL = "https://api.apollo.io/v1"

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.headers = {
            "Content-Type": "application/json",
            "Cache-Control": "no-cache",
            "x-api-key": self.api_key,
        }

    def _post(self, endpoint: str, payload: Dict[str, Any], max_retries: int = 3) -> Dict[str, Any]:
        """POST with exponential backoff retry."""
        url = f"{self.BASE_URL}/{endpoint}"
        retries = 0
        while retries < max_retries:
            try:
                r = requests.post(url, headers=self.headers, json=payload, timeout=30)
                if r.status_code == 200:
                    return r.json()
                elif r.status_code == 422:
                    # Insufficient credits — no point retrying, raise immediately
                    try:
                        msg = r.json().get("error", r.text)
                        import re as _re
                        msg = _re.sub(r"<[^>]+>", "", msg)  # Strip HTML tags
                    except Exception:
                        msg = r.text
                    raise Exception(
                        f"Apollo API credit limit reached: {msg}. "
                        f"Please upgrade your plan at https://app.apollo.io/#/settings/plans/upgrade "
                        f"or wait for your monthly credit reset."
                    )
                elif r.status_code == 403:
                    try:
                        msg = r.json().get("error", r.text)
                    except Exception:
                        msg = r.text
                    raise Exception(
                        f"Apollo API access denied (403): {msg}. "
                        f"This endpoint may require a paid plan."
                    )
                elif r.status_code == 429:
                    wait = 2 ** retries
                    logger.warning(f"Rate limited. Retrying in {wait}s...")
                    time.sleep(wait)
                    retries += 1
                elif r.status_code >= 500:
                    wait = 2 ** retries
                    logger.warning(f"Apollo server error {r.status_code}. Retrying in {wait}s...")
                    time.sleep(wait)
                    retries += 1
                else:
                    logger.error(f"API error {r.status_code}: {r.text[:400]}")
                    r.raise_for_status()
            except requests.exceptions.Timeout:
                logger.warning(f"Request timeout (attempt {retries + 1}/{max_retries})")
                time.sleep(2 ** retries)
                retries += 1
            except requests.exceptions.RequestException as e:
                logger.error(f"Network error: {e}")
                time.sleep(2 ** retries)
                retries += 1
        raise Exception(f"Failed to reach Apollo endpoint '{endpoint}' after {max_retries} retries.")

    def search_leads(self, target_filters: LeadFilter) -> List[Lead]:
        """
        Search for company leads using POST /v1/organizations/search.

        Pipeline:
          1. Resolve user labels → exact Apollo industry taxonomy strings
          2. Build payload with all available filters
          3. POST to organizations/search
          4. Validate each result: company industry must match targets
          5. Deduplicate by company name
          6. Return structured Lead objects
        """
        leads: List[Lead] = []
        seen_names: set = set()
        page = 1
        leads_needed = target_filters.limit

        # Resolve industry labels to Apollo values once
        apollo_industries: List[str] = []
        if target_filters.industry_targets:
            apollo_industries = resolve_apollo_industries(target_filters.industry_targets)
            logger.info(
                f"Industry filter: {target_filters.industry_targets} "
                f"→ Apollo values: {apollo_industries}"
            )

        while len(leads) < leads_needed:
            per_page = min(100, leads_needed - len(leads))
            payload: Dict[str, Any] = {"page": page, "per_page": per_page}

            if apollo_industries:
                payload["organization_industries"] = apollo_industries
            if target_filters.locations:
                payload["organization_locations"] = target_filters.locations
            if target_filters.company_sizes:
                # Apollo expects ranges as "min,max" format
                payload["organization_num_employees_ranges"] = [
                    _parse_employee_range(s) for s in target_filters.company_sizes
                ]
            if target_filters.keywords:
                payload["organization_keywords"] = target_filters.keywords
            # Note: job_titles filter is a people-level filter; not available on org search.
            # We include them as keywords for relevance when no people endpoint is available.
            if target_filters.job_titles:
                kw = payload.get("organization_keywords", [])
                kw += target_filters.job_titles
                payload["organization_keywords"] = list(set(kw))

            logger.info(f"[Page {page}] Querying organizations/search (per_page={per_page})...")
            data = self._post("organizations/search", payload)

            orgs = data.get("organizations") or []
            if not orgs:
                logger.info("No more organizations returned. Stopping.")
                break

            accepted = 0
            rejected = 0

            for org in orgs:
                if len(leads) >= leads_needed:
                    break

                raw_industry = (org.get("industry") or "").strip().lower()
                company_name = (org.get("name") or "Unknown").strip()

                # ── STRICT INDUSTRY VALIDATION ──────────────────────────────
                if target_filters.industry_targets:
                    if not industry_matches_targets(raw_industry, target_filters.industry_targets):
                        logger.debug(
                            f"REJECTED: '{company_name}' | industry='{raw_industry}' "
                            f"does not match {target_filters.industry_targets}"
                        )
                        rejected += 1
                        continue

                # ── DEDUPLICATION ───────────────────────────────────────────
                dedup_key = company_name.lower()
                if dedup_key in seen_names:
                    continue
                seen_names.add(dedup_key)

                # ── BUILD LOCATION STRING ───────────────────────────────────
                city = org.get("city") or ""
                country = org.get("country") or ""
                location = ", ".join(filter(None, [city, country])) or "Unknown"

                # ── BUILD LEAD ──────────────────────────────────────────────
                lead = Lead(
                    company_name=company_name,
                    industry=raw_industry or "Unknown",
                    website=org.get("website_url") or "Unknown",
                    company_size=str(org.get("estimated_num_employees") or "Unknown"),
                    location=location,
                    contact_name="Unknown",
                    job_title="Unknown",
                    email="Not provided",
                    phone=org.get("phone") or org.get("primary_phone", {}).get("number", "Not provided") if isinstance(org.get("primary_phone"), dict) else org.get("phone") or "Not provided",
                    linkedin=org.get("linkedin_url") or "Not provided",
                )
                leads.append(lead)
                accepted += 1

            logger.info(
                f"[Page {page}] Accepted: {accepted} | Rejected (industry mismatch): {rejected} "
                f"| Total leads: {len(leads)}"
            )

            # ── PAGINATION ──────────────────────────────────────────────────
            pagination = data.get("pagination") or {}
            total_pages = pagination.get("total_pages", 0)
            if page >= total_pages or len(leads) >= leads_needed:
                break
            page += 1
            time.sleep(0.4)  # Respect rate limits

        logger.info(f"Extraction complete. Total leads: {len(leads)}")
        return leads

    def search_organizations(self, target_filters: LeadFilter) -> List[Lead]:
        """Alias for search_leads (organizations/search is the primary endpoint)."""
        return self.search_leads(target_filters)
