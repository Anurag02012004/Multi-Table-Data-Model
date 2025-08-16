"""
JSON Decompression Script for Mercor Airtable Exercise
Reads compressed JSON and updates/creates records in child tables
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
                
                if 'offset' in data:
                    params['offset'] = data['offset']
                else:
                    break
                    
            except requests.exceptions.RequestException as e:
                logger.error(f"Error fetching records from {table_name}: {e}")
                return []
        
        return all_records
    
    def create_record(self, table_name, fields):
        """Create a new record"""
        url = f"{self.base_url}/{table_name}"
        payload = {"fields": fields}
        
        try:
            response = requests.post(url, headers=self.headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error creating record in {table_name}: {e}")
            return None
    
    def update_record(self, table_name, record_id, fields):
        """Update an existing record"""
        url = f"{self.base_url}/{table_name}/{record_id}"
        payload = {"fields": fields}
        
        try:
            response = requests.patch(url, headers=self.headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error updating record {record_id} in {table_name}: {e}")
            return None
    
    def delete_record(self, table_name, record_id):
        """Delete a record"""
        url = f"{self.base_url}/{table_name}/{record_id}"
        
        try:
            response = requests.delete(url, headers=self.headers)
            response.raise_for_status()
            return True
        except requests.exceptions.RequestException as e:
            logger.error(f"Error deleting record {record_id} from {table_name}: {e}")
            return False

def get_applicant_record_id(client, applicant_id):
    """Get the record ID for the applicant in the Applicants table"""
    applicant_records = client.get_records('Applicants',
                                         f"{{Applicant ID}} = '{applicant_id}'")
    
    if applicant_records:
        return applicant_records[0]['id']
    return None

def upsert_personal_details(client, applicant_id, personal_data):
    """Create or update personal details record"""
    
    # Check if record already exists
    existing_records = client.get_records('Personal Details',
                                        f"{{Applicant ID}} = '{applicant_id}'")
    
    # Get applicant record ID for linking
    applicant_record_id = get_applicant_record_id(client, applicant_id)
    if not applicant_record_id:
        logger.error(f"Cannot find applicant record for ID: {applicant_id}")
        return False
    
    fields = {
        'Applicant ID': [applicant_record_id],  # Link field requires array
        'Full Name': personal_data.get('name', ''),
        'Email': personal_data.get('email', ''),
        'Location': personal_data.get('location', ''),
        'LinkedIn': personal_data.get('linkedin', '')
    }
    
    if existing_records:
        # Update existing record
        record_id = existing_records[0]['id']
        result = client.update_record('Personal Details', record_id, fields)
        logger.info(f"Updated personal details for applicant {applicant_id}")
    else:
        # Create new record
        result = client.create_record('Personal Details', fields)
        logger.info(f"Created personal details for applicant {applicant_id}")
    
    return result is not None

def upsert_work_experience(client, applicant_id, experience_data):
    """Create or update work experience records"""
    
    # Get existing experience records
    existing_records = client.get_records('Work Experience',
                                        f"{{Applicant ID}} = '{applicant_id}'")
    
    # Get applicant record ID for linking
    applicant_record_id = get_applicant_record_id(client, applicant_id)
    if not applicant_record_id:
        logger.error(f"Cannot find applicant record for ID: {applicant_id}")
        return False
    
    # Delete all existing experience records (we'll recreate them)
    for record in existing_records:
        client.delete_record('Work Experience', record['id'])
        logger.info(f"Deleted old experience record for applicant {applicant_id}")
    
    # Create new records from JSON data
    success_count = 0
    for exp in experience_data:
        fields = {
            'Applicant ID': [applicant_record_id],
            'Company': exp.get('company', ''),
            'Title': exp.get('title', ''),
            'Start': exp.get('start', ''),
            'End': exp.get('end', ''),
            'Technologies': exp.get('technologies', [])
        }
        
        result = client.create_record('Work Experience', fields)
        if result:
            success_count += 1
            logger.info(f"Created experience record for {exp.get('company', 'Unknown')} - applicant {applicant_id}")
    
    return success_count == len(experience_data)

def upsert_salary_preferences(client, applicant_id, salary_data):
    """Create or update salary preferences record"""
    
    # Check if record already exists
    existing_records = client.get_records('Salary Preferences',
                                        f"{{Applicant ID}} = '{applicant_id}'")
    
    # Get applicant record ID for linking
    applicant_record_id = get_applicant_record_id(client, applicant_id)
    if not applicant_record_id:
        logger.error(f"Cannot find applicant record for ID: {applicant_id}")
        return False
    
    fields = {
        'Applicant ID': [applicant_record_id],
        'Preferred Rate': salary_data.get('preferred_rate', 0),
        'Minimum Rate': salary_data.get('minimum_rate', 0),
        'Currency': salary_data.get('currency', 'USD'),
        'Availability (hrs/wk)': salary_data.get('availability', 0)
    }
    
    if existing_records:
        # Update existing record
        record_id = existing_records[0]['id']
        result = client.update_record('Salary Preferences', record_id, fields)
        logger.info(f"Updated salary preferences for applicant {applicant_id}")
    else:
        # Create new record
        result = client.create_record('Salary Preferences', fields)
        logger.info(f"Created salary preferences for applicant {applicant_id}")
    
    return result is not None

def decompress_applicant_data(client, applicant_id, compressed_json):
    """Decompress JSON data and update child tables"""
    
    try:
        data = json.loads(compressed_json)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON for applicant {applicant_id}: {e}")
        return False
    
    success = True
    
    # Update personal details
    if 'personal' in data:
        if not upsert_personal_details(client, applicant_id, data['personal']):
            success = False
    
    # Update work experience
    if 'experience' in data:
        if not upsert_work_experience(client, applicant_id, data['experience']):
            success = False
    
    # Update salary preferences
    if 'salary' in data:
        if not upsert_salary_preferences(client, applicant_id, data['salary']):
            success = False
    
    return success

def get_applicants_with_compressed_json(client):
    """Get all applicants that have compressed JSON data"""
    
    # Filter for records with non-empty Compressed JSON field
    applicant_records = client.get_records('Applicants', 
                                         "NOT({Compressed JSON} = '')")
    
    applicants_data = []
    for record in applicant_records:
        fields = record['fields']
        if 'Applicant ID' in fields and 'Compressed JSON' in fields:
            applicants_data.append({
                'id': fields['Applicant ID'],
                'json': fields['Compressed JSON']
            })
    
    return applicants_data

def main():
    """Main execution function"""
    if not AIRTABLE_API_KEY or not AIRTABLE_BASE_ID:
        logger.error("Missing required environment variables: AIRTABLE_API_KEY, AIRTABLE_BASE_ID")
        return
    
    client = AirtableClient(AIRTABLE_API_KEY, AIRTABLE_BASE_ID)
    
    # Get all applicants with compressed JSON
    applicants_data = get_applicants_with_compressed_json(client)
    logger.info(f"Found {len(applicants_data)} applicants with compressed JSON to decompress")
    
    if not applicants_data:
        logger.info("No applicants with compressed JSON found. Run compression script first.")
        return
    
    success_count = 0
    error_count = 0
    
    for applicant_data in applicants_data:
        applicant_id = applicant_data['id']
        compressed_json = applicant_data['json']
        
        try:
            logger.info(f"Decompressing data for applicant: {applicant_id}")
            
            if decompress_applicant_data(client, applicant_id, compressed_json):
                success_count += 1
                logger.info(f"Successfully decompressed data for applicant {applicant_id}")
            else:
                error_count += 1
                logger.error(f"Failed to decompress data for applicant {applicant_id}")
                
        except Exception as e:
            logger.error(f"Error processing applicant {applicant_id}: {e}")
            error_count += 1
    
    logger.info(f"Decompression complete. Success: {success_count}, Errors: {error_count}")

if __name__ == "__main__":
    main()