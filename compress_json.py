"""
JSON Compression Script for Mercor Airtable Exercise
Gathers data from linked tables and compresses into single JSON object
"""

import os
import json
import requests
import logging
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
AIRTABLE_API_KEY = os.getenv('AIRTABLE_API_KEY')
AIRTABLE_BASE_ID = os.getenv('AIRTABLE_BASE_ID')
AIRTABLE_API_URL = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}"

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
    
    def get_records(self, table_name, filter_formula=None):
        """Fetch records from a specific table"""
        url = f"{self.base_url}/{table_name}"
        params = {}
        if filter_formula:
            params['filterByFormula'] = filter_formula
        
        all_records = []
        
        while True:
            try:
                response = requests.get(url, headers=self.headers, params=params)
                response.raise_for_status()
                data = response.json()
                
                all_records.extend(data.get('records', []))
                
                # Check for more pages
                if 'offset' in data:
                    params['offset'] = data['offset']
                else:
                    break
                    
            except requests.exceptions.RequestException as e:
                logger.error(f"Error fetching records from {table_name}: {e}")
                return []
        
        return all_records
    
    def update_record(self, table_name, record_id, fields):
        """Update a specific record"""
        url = f"{self.base_url}/{table_name}/{record_id}"
        payload = {"fields": fields}
        
        try:
            response = requests.patch(url, headers=self.headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error updating record {record_id} in {table_name}: {e}")
            return None

def calculate_experience_years(experience_records):
    """Calculate total years of experience from work records"""
    total_days = 0
    
    for exp in experience_records:
        start_date = exp.get('Start')
        end_date = exp.get('End')
        
        if start_date and end_date:
            try:
                start = datetime.strptime(start_date, '%Y-%m-%d')
                end = datetime.strptime(end_date, '%Y-%m-%d')
                total_days += (end - start).days
            except ValueError:
                logger.warning(f"Invalid date format in experience record: {exp}")
                continue
    
    return round(total_days / 365, 1)

def compress_applicant_data(client, applicant_id):
    """Compress all related data for an applicant into JSON"""
    
    # Get personal details
    personal_records = client.get_records('Personal Details', 
                                        f"{{Applicant ID}} = '{applicant_id}'")
    
    # Get work experience
    experience_records = client.get_records('Work Experience',
                                          f"{{Applicant ID}} = '{applicant_id}'")
    
    # Get salary preferences  
    salary_records = client.get_records('Salary Preferences',
                                      f"{{Applicant ID}} = '{applicant_id}'")
    
    if not personal_records:
        logger.warning(f"No personal details found for applicant {applicant_id}")
        return None
    
    # Build JSON structure
    compressed_data = {}
    
    # Personal details (should be only one record)
    if personal_records:
        personal = personal_records[0]['fields']
        compressed_data['personal'] = {
            'name': personal.get('Full Name', ''),
            'email': personal.get('Email', ''),
            'location': personal.get('Location', ''),
            'linkedin': personal.get('LinkedIn', '')
        }
    
    # Work experience (can be multiple records)
    compressed_data['experience'] = []
    for exp_record in experience_records:
        exp_fields = exp_record['fields']
        experience_entry = {
            'company': exp_fields.get('Company', ''),
            'title': exp_fields.get('Title', ''),
            'start': exp_fields.get('Start', ''),
            'end': exp_fields.get('End', ''),
            'technologies': exp_fields.get('Technologies', [])
        }
        compressed_data['experience'].append(experience_entry)
    
    # Salary preferences (should be only one record)
    if salary_records:
        salary = salary_records[0]['fields']
        compressed_data['salary'] = {
            'preferred_rate': salary.get('Preferred Rate', 0),
            'minimum_rate': salary.get('Minimum Rate', 0),
            'currency': salary.get('Currency', 'USD'),
            'availability': salary.get('Availability (hrs/wk)', 0)
        }
    else:
        compressed_data['salary'] = {
            'preferred_rate': 0,
            'minimum_rate': 0,
            'currency': 'USD',
            'availability': 0
        }
    
    # Add calculated fields
    compressed_data['calculated'] = {
        'total_experience_years': calculate_experience_years(
            [record['fields'] for record in experience_records]
        ),
        'compressed_at': datetime.now().isoformat()
    }
    
    return compressed_data

def update_applicant_compressed_json(client, applicant_id, compressed_data):
    """Update the Applicants table with compressed JSON"""
    
    # First, find the applicant record
    applicant_records = client.get_records('Applicants',
                                         f"{{Applicant ID}} = '{applicant_id}'")
    
    if not applicant_records:
        logger.error(f"Applicant record not found for ID: {applicant_id}")
        return False
    
    applicant_record_id = applicant_records[0]['id']
    
    # Update with compressed JSON
    fields_to_update = {
        'Compressed JSON': json.dumps(compressed_data, indent=2)
    }
    
    result = client.update_record('Applicants', applicant_record_id, fields_to_update)
    
    if result:
        logger.info(f"Successfully updated compressed JSON for applicant {applicant_id}")
        return True
    else:
        logger.error(f"Failed to update compressed JSON for applicant {applicant_id}")
        return False

def get_all_applicant_ids(client):
    """Get all applicant IDs from the Applicants table"""
    applicant_records = client.get_records('Applicants')
    applicant_ids = []
    
    for record in applicant_records:
        applicant_id = record['fields'].get('Applicant ID')
        if applicant_id:
            applicant_ids.append(applicant_id)
    
    return applicant_ids

def main():
    """Main execution function"""
    if not AIRTABLE_API_KEY or not AIRTABLE_BASE_ID:
        logger.error("Missing required environment variables: AIRTABLE_API_KEY, AIRTABLE_BASE_ID")
        return
    
    client = AirtableClient(AIRTABLE_API_KEY, AIRTABLE_BASE_ID)
    
    # Get all applicant IDs
    applicant_ids = get_all_applicant_ids(client)
    logger.info(f"Found {len(applicant_ids)} applicants to process")
    
    success_count = 0
    error_count = 0
    
    for applicant_id in applicant_ids:
        try:
            logger.info(f"Processing applicant: {applicant_id}")
            
            # Compress data
            compressed_data = compress_applicant_data(client, applicant_id)
            
            if compressed_data:
                # Update Airtable
                if update_applicant_compressed_json(client, applicant_id, compressed_data):
                    success_count += 1
                    logger.info(f"Successfully processed applicant {applicant_id}")
                else:
                    error_count += 1
            else:
                logger.warning(f"No data found to compress for applicant {applicant_id}")
                error_count += 1
                
        except Exception as e:
            logger.error(f"Error processing applicant {applicant_id}: {e}")
            error_count += 1
    
    logger.info(f"Processing complete. Success: {success_count}, Errors: {error_count}")

if __name__ == "__main__":
    main()