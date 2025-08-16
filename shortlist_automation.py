"""
Shortlisting Automation Script for Mercor Airtable Exercise
Evaluates candidates based on defined criteria and creates shortlisted leads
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

# Shortlisting criteria constants
TIER_1_COMPANIES = {
    'google', 'meta', 'openai', 'microsoft', 'amazon', 'apple', 
    'netflix', 'tesla', 'stripe', 'airbnb', 'facebook', 'alphabet'
}
MIN_EXPERIENCE_YEARS = 4
MAX_PREFERRED_RATE = 100
MIN_AVAILABILITY_HOURS = 20
ELIGIBLE_LOCATIONS = {'us', 'usa', 'united states', 'canada', 'uk', 'united kingdom', 'germany', 'india'}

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

def normalize_location(location):
    """Normalize location string for comparison"""
    if not location:
        return ""
    return location.lower().strip()

def normalize_company(company):
    """Normalize company name for comparison"""
    if not company:
        return ""
    return company.lower().strip()

def evaluate_experience_criteria(experience_data):
    """Evaluate if candidate meets experience criteria"""
    if not experience_data:
        return False, "No work experience provided"
    
    # Check for Tier-1 company experience
    has_tier1_experience = False
    tier1_companies = []
    
    for exp in experience_data:
        company = normalize_company(exp.get('company', ''))
        if company in TIER_1_COMPANIES:
            has_tier1_experience = True
            tier1_companies.append(exp.get('company', ''))
    
    if has_tier1_experience:
        return True, f"Worked at Tier-1 company: {', '.join(tier1_companies)}"
    
    # Check total experience years (from calculated field)
    total_years = 0
    for exp in experience_data:
        start_date = exp.get('start')
        end_date = exp.get('end')
        
        if start_date and end_date:
            try:
                start = datetime.strptime(start_date, '%Y-%m-%d')
                end = datetime.strptime(end_date, '%Y-%m-%d')
                years = (end - start).days / 365
                total_years += years
            except ValueError:
                continue
    
    if total_years >= MIN_EXPERIENCE_YEARS:
        return True, f"Total experience: {total_years:.1f} years"
    
    return False, f"Insufficient experience: {total_years:.1f} years (minimum {MIN_EXPERIENCE_YEARS})"

def evaluate_compensation_criteria(salary_data):
    """Evaluate if candidate meets compensation criteria"""
    if not salary_data:
        return False, "No salary preferences provided"
    
    preferred_rate = salary_data.get('preferred_rate', 0)
    availability = salary_data.get('availability', 0)
    currency = salary_data.get('currency', 'USD')
    
    # Convert to USD if needed (simplified conversion)
    usd_rate = preferred_rate
    if currency != 'USD':
        # Simplified conversion rates (in production, use real-time rates)
        conversion_rates = {
            'EUR': 1.1,
            'GBP': 1.25,
            'CAD': 0.75,
            'INR': 0.012
        }
        usd_rate = preferred_rate * conversion_rates.get(currency, 1.0)
    
    rate_ok = usd_rate <= MAX_PREFERRED_RATE
    availability_ok = availability >= MIN_AVAILABILITY_HOURS
    
    if rate_ok and availability_ok:
        return True, f"Rate: ${usd_rate:.0f}/hr, Availability: {availability}hrs/week"
    
    reasons = []
    if not rate_ok:
        reasons.append(f"Rate too high: ${usd_rate:.0f}/hr (max ${MAX_PREFERRED_RATE})")
    if not availability_ok:
        reasons.append(f"Low availability: {availability}hrs/week (min {MIN_AVAILABILITY_HOURS})")
    
    return False, "; ".join(reasons)

def evaluate_location_criteria(personal_data):
    """Evaluate if candidate meets location criteria"""
    if not personal_data:
        return False, "No personal details provided"
    
    location = normalize_location(personal_data.get('location', ''))
    
    for eligible_loc in ELIGIBLE_LOCATIONS:
        if eligible_loc in location:
            return True, f"Location: {personal_data.get('location', '')}"
    
    return False, f"Ineligible location: {personal_data.get('location', '')}"

def evaluate_shortlist_criteria(applicant_data):
    """Evaluate all shortlisting criteria for an applicant"""
    try:
        data = json.loads(applicant_data['compressed_json'])
    except json.JSONDecodeError:
        return False, "Invalid JSON data"
    
    criteria_results = {}
    overall_pass = True
    reasons = []
    
    # Experience criteria
    exp_pass, exp_reason = evaluate_experience_criteria(data.get('experience', []))
    criteria_results['experience'] = {'pass': exp_pass, 'reason': exp_reason}
    if not exp_pass:
        overall_pass = False
    reasons.append(f"Experience: {exp_reason}")
    
    # Compensation criteria
    comp_pass, comp_reason = evaluate_compensation_criteria(data.get('salary', {}))
    criteria_results['compensation'] = {'pass': comp_pass, 'reason': comp_reason}
    if not comp_pass:
        overall_pass = False
    reasons.append(f"Compensation: {comp_reason}")
    
    # Location criteria
    loc_pass, loc_reason = evaluate_location_criteria(data.get('personal', {}))
    criteria_results['location'] = {'pass': loc_pass, 'reason': loc_reason}
    if not loc_pass:
        overall_pass = False
    reasons.append(f"Location: {loc_reason}")
    
    return overall_pass, " | ".join(reasons), criteria_results

def create_shortlisted_lead(client, applicant_data, score_reason):
    """Create a record in Shortlisted Leads table"""
    
    # Get the applicant record ID for linking
    applicant_records = client.get_records('Applicants',
                                         f"{{Applicant ID}} = '{applicant_data['applicant_id']}'")
    
    if not applicant_records:
        logger.error(f"Cannot find applicant record for linking: {applicant_data['applicant_id']}")
        return False
    
    applicant_record_id = applicant_records[0]['id']
    
    fields = {
        'Applicant': [applicant_record_id],
        'Compressed JSON': applicant_data['compressed_json'],
        'Score Reason': score_reason
    }
    
    result = client.create_record('Shortlisted Leads', fields)
    return result is not None

def update_applicant_shortlist_status(client, applicant_id, status):
    """Update the shortlist status in the Applicants table"""
    
    applicant_records = client.get_records('Applicants',
                                         f"{{Applicant ID}} = '{applicant_id}'")
    
    if not applicant_records:
        logger.error(f"Cannot find applicant record: {applicant_id}")
        return False
    
    applicant_record_id = applicant_records[0]['id']
    
    fields = {
        'Shortlist Status': status
    }
    
    result = client.update_record('Applicants', applicant_record_id, fields)
    return result is not None

def get_applicants_for_evaluation(client):
    """Get applicants that need shortlist evaluation"""
    
    # Get applicants with compressed JSON but not yet evaluated
    filter_formula = "AND(NOT({Compressed JSON} = ''), OR({Shortlist Status} = '', {Shortlist Status} = 'Not Evaluated'))"
    
    applicant_records = client.get_records('Applicants', filter_formula)
    
    applicants_data = []
    for record in applicant_records:
        fields = record['fields']
        if 'Applicant ID' in fields and 'Compressed JSON' in fields:
            applicants_data.append({
                'applicant_id': fields['Applicant ID'],
                'compressed_json': fields['Compressed JSON'],
                'record_id': record['id']
            })
    
    return applicants_data

def main():
    """Main execution function"""
    if not AIRTABLE_API_KEY or not AIRTABLE_BASE_ID:
        logger.error("Missing required environment variables: AIRTABLE_API_KEY, AIRTABLE_BASE_ID")
        return
    
    client = AirtableClient(AIRTABLE_API_KEY, AIRTABLE_BASE_ID)
    
    # Get applicants for evaluation
    applicants_data = get_applicants_for_evaluation(client)
    logger.info(f"Found {len(applicants_data)} applicants to evaluate for shortlisting")
    
    if not applicants_data:
        logger.info("No applicants found for shortlist evaluation")
        return
    
    shortlisted_count = 0
    rejected_count = 0
    error_count = 0
    
    for applicant_data in applicants_data:
        applicant_id = applicant_data['applicant_id']
        
        try:
            logger.info(f"Evaluating applicant: {applicant_id}")
            
            # Evaluate criteria
            passed, score_reason, criteria_details = evaluate_shortlist_criteria(applicant_data)
            
            if passed:
                # Create shortlisted lead
                if create_shortlisted_lead(client, applicant_data, score_reason):
                    # Update applicant status
                    if update_applicant_shortlist_status(client, applicant_id, "Shortlisted"):
                        shortlisted_count += 1
                        logger.info(f"✅ Shortlisted applicant {applicant_id}")
                        logger.info(f"   Reason: {score_reason}")
                    else:
                        error_count += 1
                else:
                    error_count += 1
            else:
                # Update status to not shortlisted
                if update_applicant_shortlist_status(client, applicant_id, "Not Shortlisted"):
                    rejected_count += 1
                    logger.info(f"❌ Rejected applicant {applicant_id}")
                    logger.info(f"   Reason: {score_reason}")
                else:
                    error_count += 1
                    
        except Exception as e:
            logger.error(f"Error evaluating applicant {applicant_id}: {e}")
            error_count += 1
    
    logger.info(f"\n=== Shortlisting Results ===")
    logger.info(f"Shortlisted: {shortlisted_count}")
    logger.info(f"Rejected: {rejected_count}")
    logger.info(f"Errors: {error_count}")
    logger.info(f"Total processed: {shortlisted_count + rejected_count + error_count}")

if __name__ == "__main__":
    main()