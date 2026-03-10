import os
from dotenv import load_dotenv
from apollo_lead_gen import ApolloClient, AIAgent, Exporter

def run_automation():
    # Load Environment Variables
    load_dotenv()
    api_key = os.getenv("APOLLO_API_KEY")

    if not api_key:
        print("\nERROR: APOLLO_API_KEY is not set in your .env file.")
        print("Please add your Apollo API key before running the script.")
        return

    # User Query Prompt
    print("Apollo Lead Generation Automation System")
    print("-" * 50)
    user_query = "Find 10 leads from Software and Finance companies in USA. Target CEOs, Founders, and Sales Managers. Company size 10-200 employees. Include verified email and phone numbers. Export the leads as JSON and PDF."
    
    print("\nSimulated User Query:")
    print(user_query)
    
    # AI Interpretation
    print("\n--- Phase 1: AI Parsing ---")
    agent = AIAgent()
    plan = agent.generate_plan(user_query)
    print(plan)
    
    filters = agent.parse_user_query(user_query)

    # API Execution
    print("\n--- Phase 2: Querying Apollo API ---")
    client = ApolloClient(api_key=api_key)
    
    try:
        leads = client.search_leads(filters)
        print(f"\nLead Count Summary: {len(leads)} leads matched and extracted successfully.")

        # Data Export
        print("\n--- Phase 3: Exporting Data ---")
        exporter = Exporter(output_dir="output")
        
        json_path = exporter.export_json(leads, "apollo_leads")
        print(f"Exported JSON Lead Data: {json_path}")
        
        csv_path = exporter.export_csv(leads, "apollo_leads")
        print(f"Exported CSV Lead Data: {csv_path}")

        pdf_path = exporter.export_pdf(leads, "apollo_leads")
        print(f"Exported Downloadable PDF Report: {pdf_path}")
        
        print("\n--- Process Completed Successfully ---")
        
    except Exception as e:
        print(f"\n[Error Status] Process Failed: {e}")

if __name__ == "__main__":
    run_automation()
