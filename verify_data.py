"""
Data Verification Script
Shows the current state of all tables and data
"""

import os
import requests
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

AIRTABLE_API_KEY = os.getenv('AIRTABLE_API_KEY')
AIRTABLE_BASE_ID = os.getenv('AIRTABLE_BASE_ID')

def get_table_data(table_name):
    """Get all records from a table"""
    headers = {
        'Authorization': f'Bearer {AIRTABLE_API_KEY}',
        'Content-Type': 'application/json'
    }
    
    url = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{table_name}"
    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        return response.json().get('records', [])
    return []

def main():
    print("🔍 Airtable Data Verification")
    print("=" * 50)
    
    tables = ['Applicants', 'Personal Details', 'Work Experience', 'Salary Preferences', 'Shortlisted Leads']
    
    for table in tables:
        records = get_table_data(table)
        print(f"\n📊 {table}: {len(records)} records")
        
        if table == 'Applicants':
            for record in records:
                fields = record['fields']
                applicant_id = fields.get('Applicant ID', 'Unknown')
                status = fields.get('Shortlist Status', 'Unknown')
                has_json = '✅' if fields.get('Compressed JSON') else '❌'
                print(f"   • {applicant_id}: {status} (JSON: {has_json})")
        
        elif table == 'Shortlisted Leads':
            for record in records:
                fields = record['fields']
                # Get linked applicant info
                applicant_links = fields.get('Applicant', [])
                if applicant_links:
                    # We would need to resolve the link, but for now just show count
                    print(f"   • Shortlisted record (Applicant ID needed)")
        
        elif table == 'Personal Details':
            for record in records:
                fields = record['fields']
                name = fields.get('Full Name', 'Unknown')
                location = fields.get('Location', 'Unknown')
                print(f"   • {name} ({location})")
        
        elif table == 'Work Experience':
            companies = {}
            for record in records:
                fields = record['fields']
                company = fields.get('Company', 'Unknown')
                if company in companies:
                    companies[company] += 1
                else:
                    companies[company] = 1
            
            for company, count in companies.items():
                print(f"   • {company}: {count} records")
        
        elif table == 'Salary Preferences':
            for record in records:
                fields = record['fields']
                rate = fields.get('Preferred Rate', 0)
                availability = fields.get('Availability (hrs/wk)', 0)
                print(f"   • ${rate}/hr, {availability}hrs/week")

if __name__ == "__main__":
    main()
