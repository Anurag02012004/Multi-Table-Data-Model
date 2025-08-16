"""
Sample Data Population Script
Automatically populates Airtable with test data
"""

import os
import requests
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

AIRTABLE_API_KEY = os.getenv('AIRTABLE_API_KEY')
AIRTABLE_BASE_ID = os.getenv('AIRTABLE_BASE_ID')

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AirtableClient:
    def __init__(self, api_key, base_id):
        self.api_key = api_key
        self.base_id = base_id
        self.headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }
        self.base_url = f"https://api.airtable.com/v0/{base_id}"
    
    def create_records(self, table_name, records):
        """Create multiple records in a table"""
        url = f"{self.base_url}/{table_name}"
        payload = {"records": [{"fields": record} for record in records]}
        
        try:
            response = requests.post(url, headers=self.headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error creating records in {table_name}: {e}")
            return None
    
    def get_records(self, table_name, filter_formula=None):
        """Fetch records from a specific table"""
        url = f"{self.base_url}/{table_name}"
        params = {}
        if filter_formula:
            params['filterByFormula'] = filter_formula
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json().get('records', [])
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching records from {table_name}: {e}")
            return []

def populate_sample_data():
    """Populate all tables with sample data"""
    
    if not AIRTABLE_API_KEY or not AIRTABLE_BASE_ID:
        logger.error("Missing API credentials")
        return False
    
    client = AirtableClient(AIRTABLE_API_KEY, AIRTABLE_BASE_ID)
    
    # Sample data
    logger.info("🚀 Populating sample data...")
    
    # 1. Create Applicant records
    logger.info("📝 Adding applicant records...")
    applicant_records = [
        {"Applicant ID": "APPL_001", "Shortlist Status": "Not Evaluated"},
        {"Applicant ID": "APPL_002", "Shortlist Status": "Not Evaluated"},
        {"Applicant ID": "APPL_003", "Shortlist Status": "Not Evaluated"},
        {"Applicant ID": "APPL_004", "Shortlist Status": "Not Evaluated"},
        {"Applicant ID": "APPL_005", "Shortlist Status": "Not Evaluated"}
    ]
    
    result = client.create_records("Applicants", applicant_records)
    if not result:
        logger.error("Failed to create applicant records")
        return False
    
    # Get applicant record IDs for linking
    applicant_records_created = client.get_records("Applicants")
    applicant_links = {}
    for record in applicant_records_created:
        applicant_id = record['fields'].get('Applicant ID')
        if applicant_id:
            applicant_links[applicant_id] = record['id']
    
    # 2. Create Personal Details
    logger.info("👤 Adding personal details...")
    personal_records = [
        {
            "Applicant ID": [applicant_links["APPL_001"]],
            "Full Name": "Sarah Chen",
            "Email": "sarah@email.com",
            "Location": "San Francisco, CA, USA",
            "LinkedIn": "https://linkedin.com/in/sarahchen"
        },
        {
            "Applicant ID": [applicant_links["APPL_002"]],
            "Full Name": "John Smith", 
            "Email": "john@email.com",
            "Location": "New York, NY, USA",
            "LinkedIn": "https://linkedin.com/in/johnsmith"
        },
        {
            "Applicant ID": [applicant_links["APPL_003"]],
            "Full Name": "Priya Patel",
            "Email": "priya@email.com", 
            "Location": "Mumbai, India",
            "LinkedIn": "https://linkedin.com/in/priyapatel"
        },
        {
            "Applicant ID": [applicant_links["APPL_004"]],
            "Full Name": "Alex Mueller",
            "Email": "alex@email.com", 
            "Location": "Berlin, Germany",
            "LinkedIn": "https://linkedin.com/in/alexmueller"
        },
        {
            "Applicant ID": [applicant_links["APPL_005"]],
            "Full Name": "Emma Johnson",
            "Email": "emma@email.com", 
            "Location": "Toronto, Canada",
            "LinkedIn": "https://linkedin.com/in/emmajohnson"
        }
    ]
    
    result = client.create_records("Personal Details", personal_records)
    if not result:
        logger.error("Failed to create personal detail records")
        return False
    
    # 3. Create Work Experience
    logger.info("💼 Adding work experience...")
    experience_records = [
        {
            "Applicant ID": [applicant_links["APPL_001"]],
            "Company": "Google",
            "Title": "Senior Software Engineer",
            "Start": "2020-01-01",
            "End": "2023-12-31",
            "Technologies": ["Python", "React", "AWS"]
        },
        {
            "Applicant ID": [applicant_links["APPL_001"]],
            "Company": "Microsoft", 
            "Title": "Software Engineer",
            "Start": "2018-06-01",
            "End": "2019-12-31",
            "Technologies": ["Azure", "SQL"]
        },
        {
            "Applicant ID": [applicant_links["APPL_002"]],
            "Company": "Startup ABC",
            "Title": "Full Stack Developer",
            "Start": "2021-03-01", 
            "End": "2024-01-31",
            "Technologies": ["JavaScript", "Node.js"]
        },
        {
            "Applicant ID": [applicant_links["APPL_002"]],
            "Company": "TechCorp",
            "Title": "Junior Developer",
            "Start": "2019-01-01", 
            "End": "2020-12-31",
            "Technologies": ["JavaScript", "SQL"]
        },
        {
            "Applicant ID": [applicant_links["APPL_003"]],
            "Company": "TCS",
            "Title": "Software Developer",
            "Start": "2019-01-01",
            "End": "2022-06-30",
            "Technologies": ["Java", "SQL"]
        },
        {
            "Applicant ID": [applicant_links["APPL_003"]],
            "Company": "Infosys",
            "Title": "Junior Developer", 
            "Start": "2017-07-01",
            "End": "2018-12-31",
            "Technologies": ["Python"]
        },
        {
            "Applicant ID": [applicant_links["APPL_004"]],
            "Company": "Meta",
            "Title": "Software Engineer",
            "Start": "2022-01-01",
            "End": "2024-03-31",
            "Technologies": ["React", "JavaScript", "Docker"]
        },
        {
            "Applicant ID": [applicant_links["APPL_004"]],
            "Company": "SAP",
            "Title": "Junior Software Developer", 
            "Start": "2020-06-01",
            "End": "2021-12-31",
            "Technologies": ["Java", "SQL"]
        },
        {
            "Applicant ID": [applicant_links["APPL_005"]],
            "Company": "Shopify",
            "Title": "Backend Developer",
            "Start": "2021-09-01",
            "End": "2024-02-28",
            "Technologies": ["Python", "AWS", "Docker"]
        },
        {
            "Applicant ID": [applicant_links["APPL_005"]],
            "Company": "RBC",
            "Title": "Software Developer Intern", 
            "Start": "2020-05-01",
            "End": "2021-08-31",
            "Technologies": ["Java", "SQL"]
        }
    ]
    
    result = client.create_records("Work Experience", experience_records)
    if not result:
        logger.error("Failed to create work experience records")
        return False
    
    # 4. Create Salary Preferences
    logger.info("💰 Adding salary preferences...")
    salary_records = [
        {
            "Applicant ID": [applicant_links["APPL_001"]],
            "Preferred Rate": 95,
            "Minimum Rate": 85,
            "Currency": "USD",
            "Availability (hrs/wk)": 25
        },
        {
            "Applicant ID": [applicant_links["APPL_002"]],
            "Preferred Rate": 120,
            "Minimum Rate": 100, 
            "Currency": "USD",
            "Availability (hrs/wk)": 15
        },
        {
            "Applicant ID": [applicant_links["APPL_003"]],
            "Preferred Rate": 40,
            "Minimum Rate": 30,
            "Currency": "USD", 
            "Availability (hrs/wk)": 30
        },
        {
            "Applicant ID": [applicant_links["APPL_004"]],
            "Preferred Rate": 85,
            "Minimum Rate": 75,
            "Currency": "USD", 
            "Availability (hrs/wk)": 25
        },
        {
            "Applicant ID": [applicant_links["APPL_005"]],
            "Preferred Rate": 90,
            "Minimum Rate": 80,
            "Currency": "USD", 
            "Availability (hrs/wk)": 22
        }
    ]
    
    result = client.create_records("Salary Preferences", salary_records)
    if not result:
        logger.error("Failed to create salary preference records")
        return False
    
    logger.info("✅ Sample data populated successfully!")
    return True

def main():
    """Main execution function"""
    logger.info("🎯 Sample Data Population Script")
    logger.info("=" * 50)
    
    success = populate_sample_data()
    
    if success:
        logger.info("\n🎉 All sample data added successfully!")
        logger.info("\n📊 Sample Data Summary:")
        logger.info("• 5 Applicants with diverse backgrounds")
        logger.info("• Personal details from 5 different countries")
        logger.info("• 10 Work experience records (including Tier-1 companies)")
        logger.info("• 5 Salary preference records with varied rates")
        logger.info("• Mix of candidates that should/shouldn't be shortlisted")
        logger.info("\n📋 Shortlisting Expectations:")
        logger.info("• APPL_001: ✅ Should pass (Google experience, good rate)")
        logger.info("• APPL_002: ❌ Should fail (rate too high, low availability)")
        logger.info("• APPL_003: ✅ Should pass (4+ years exp, low rate, high availability)")
        logger.info("• APPL_004: ✅ Should pass (Meta experience, good rate)")
        logger.info("• APPL_005: ✅ Should pass (3+ years exp, good rate, good availability)")
        logger.info("\n🔄 Next steps:")
        logger.info("1. Run: python3 compress_json.py")
        logger.info("2. Run: python3 shortlist_automation.py") 
        logger.info("3. Run: python3 llm_evaluation.py")
        logger.info("4. Or run full pipeline: python3 main.py full")
    else:
        logger.error("\n❌ Failed to populate sample data")

if __name__ == "__main__":
    main()