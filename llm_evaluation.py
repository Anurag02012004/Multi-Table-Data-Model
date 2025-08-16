"""
LLM Evaluation Script for Mercor Airtable Exercise
Uses OpenAI API to evaluate and enrich applicant profiles
"""

import os
import json
import requests
import logging
import time
import hashlib
from datetime import datetime
from dotenv import load_dotenv
import backoff

# Load environment variables
load_dotenv()

# Configuration
AIRTABLE_API_KEY = os.getenv('AIRTABLE_API_KEY')
AIRTABLE_BASE_ID = os.getenv('AIRTABLE_BASE_ID')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

# LLM Configuration
MODEL_NAME = "gpt-4"
MAX_TOKENS = 500
TEMPERATURE = 0.3
MAX_RETRIES = 3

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

def generate_json_hash(json_data):
    """Generate a hash of the JSON data to detect changes"""
    json_string = json.dumps(json_data, sort_keys=True)
    return hashlib.md5(json_string.encode()).hexdigest()

def create_evaluation_prompt(applicant_json):
    """Create the prompt for LLM evaluation"""
    
    prompt = f"""You are a recruiting analyst. Given this JSON applicant profile, do four things:

1. Provide a concise 75-word summary.
2. Rate overall candidate quality from 1-10 (higher is better).
3. List any data gaps or inconsistencies you notice.
4. Suggest up to three follow-up questions to clarify gaps.

Applicant Profile:
{json.dumps(applicant_json, indent=2)}

Return exactly in this format:
Summary: <text>
Score: <integer>
Issues: <comma-separated list or 'None'>
Follow-Ups: <bullet list>"""

    return prompt

@backoff.on_exception(
    backoff.expo,
    (requests.exceptions.RequestException, requests.exceptions.Timeout),
    max_tries=MAX_RETRIES
)
def call_llm_api(prompt):
    """Call OpenAI API with exponential backoff retry logic"""
    
    if not OPENAI_API_KEY:
        logger.error("OpenAI API key not found")
        return None
    
    headers = {
        'Authorization': f'Bearer {OPENAI_API_KEY}',
        'Content-Type': 'application/json'
    }
    
    payload = {
        'model': MODEL_NAME,
        'messages': [
            {
                'role': 'system',
                'content': 'You are a professional recruiting analyst. Provide concise, actionable feedback.'
            },
            {
                'role': 'user',
                'content': prompt
            }
        ],
        'max_tokens': MAX_TOKENS,
        'temperature': TEMPERATURE
    }
    
    try:
        response = requests.post(
            'https://api.openai.com/v1/chat/completions',
            headers=headers,
            json=payload,
            timeout=30
        )
        response.raise_for_status()
        
        data = response.json()
        return data['choices'][0]['message']['content']
        
    except requests.exceptions.RequestException as e:
        logger.error(f"OpenAI API error: {e}")
        raise  # Re-raise for backoff to handle

def parse_llm_response(response_text):
    """Parse the structured LLM response"""
    
    try:
        lines = response_text.strip().split('\n')
        
        summary = ""
        score = 0
        issues = ""
        follow_ups = ""
        
        current_section = None
        
        for line in lines:
            line = line.strip()
            
            if line.startswith('Summary:'):
                current_section = 'summary'
                summary = line.replace('Summary:', '').strip()
            elif line.startswith('Score:'):
                current_section = 'score'
                try:
                    score_text = line.replace('Score:', '').strip()
                    score = int(score_text)
                except ValueError:
                    logger.warning(f"Could not parse score: {line}")
                    score = 0
            elif line.startswith('Issues:'):
                current_section = 'issues'
                issues = line.replace('Issues:', '').strip()
            elif line.startswith('Follow-Ups:'):
                current_section = 'follow_ups'
                follow_ups = line.replace('Follow-Ups:', '').strip()
            elif current_section == 'follow_ups' and line:
                # Accumulate follow-up lines
                follow_ups += '\n' + line
        
        return {
            'summary': summary,
            'score': score,
            'issues': issues,
            'follow_ups': follow_ups.strip()
        }
        
    except Exception as e:
        logger.error(f"Error parsing LLM response: {e}")
        return {
            'summary': 'Error parsing response',
            'score': 0,
            'issues': 'Response parsing failed',
            'follow_ups': 'Unable to generate follow-ups'
        }

def evaluate_applicant_with_llm(applicant_data):
    """Evaluate an applicant using the LLM"""
    
    try:
        # Parse the JSON data
        json_data = json.loads(applicant_data['compressed_json'])
        
        # Check if we've already processed this exact JSON (to save costs)
        current_hash = generate_json_hash(json_data)
        
        # Create prompt
        prompt = create_evaluation_prompt(json_data)
        
        logger.info(f"Calling LLM API for applicant {applicant_data['applicant_id']}")
        
        # Call LLM API
        response_text = call_llm_api(prompt)
        
        if not response_text:
            logger.error(f"No response from LLM for applicant {applicant_data['applicant_id']}")
            return None
        
        # Parse response
        parsed_response = parse_llm_response(response_text)
        
        # Add metadata
        parsed_response['evaluated_at'] = datetime.now().isoformat()
        parsed_response['json_hash'] = current_hash
        
        return parsed_response
        
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON for applicant {applicant_data['applicant_id']}: {e}")
        return None
    except Exception as e:
        logger.error(f"Error evaluating applicant {applicant_data['applicant_id']}: {e}")
        return None

def update_applicant_llm_fields(client, applicant_data, evaluation_result):
    """Update the applicant record with LLM evaluation results"""
    
    # Find the applicant record
    applicant_records = client.get_records('Applicants',
                                         f"{{Applicant ID}} = '{applicant_data['applicant_id']}'")
    
    if not applicant_records:
        logger.error(f"Cannot find applicant record: {applicant_data['applicant_id']}")
        return False
    
    applicant_record_id = applicant_records[0]['id']
    
    # Prepare fields for update
    fields = {
        'LLM Summary': evaluation_result['summary'],
        'LLM Score': evaluation_result['score'],
        'LLM Follow-Ups': evaluation_result['follow_ups']
    }
    
    # Only update issues if they exist (don't overwrite with empty string)
    if evaluation_result['issues'] and evaluation_result['issues'].lower() != 'none':
        fields['LLM Follow-Ups'] += f"\n\nIssues Identified: {evaluation_result['issues']}"
    
    result = client.update_record('Applicants', applicant_record_id, fields)
    
    if result:
        logger.info(f"Updated LLM fields for applicant {applicant_data['applicant_id']}")
        return True
    else:
        logger.error(f"Failed to update LLM fields for applicant {applicant_data['applicant_id']}")
        return False

def get_applicants_for_llm_evaluation(client):
    """Get applicants that need LLM evaluation"""
    
    # Get applicants with compressed JSON but without LLM evaluation
    filter_formula = "AND(NOT({Compressed JSON} = ''), {LLM Summary} = '')"
    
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
    
    if not OPENAI_API_KEY:
        logger.error("Missing OpenAI API key")
        return
    
    client = AirtableClient(AIRTABLE_API_KEY, AIRTABLE_BASE_ID)
    
    # Get applicants for LLM evaluation
    applicants_data = get_applicants_for_llm_evaluation(client)
    logger.info(f"Found {len(applicants_data)} applicants to evaluate with LLM")
    
    if not applicants_data:
        logger.info("No applicants found for LLM evaluation")
        return
    
    success_count = 0
    error_count = 0
    total_tokens_used = 0
    
    for applicant_data in applicants_data:
        applicant_id = applicant_data['applicant_id']
        
        try:
            logger.info(f"Evaluating applicant with LLM: {applicant_id}")
            
            # Evaluate with LLM
            evaluation_result = evaluate_applicant_with_llm(applicant_data)
            
            if evaluation_result:
                # Update Airtable record
                if update_applicant_llm_fields(client, applicant_data, evaluation_result):
                    success_count += 1
                    logger.info(f"✅ LLM evaluation complete for {applicant_id}")
                    logger.info(f"   Score: {evaluation_result['score']}/10")
                    logger.info(f"   Summary: {evaluation_result['summary'][:100]}...")
                else:
                    error_count += 1
            else:
                error_count += 1
                
            # Add a small delay to respect API rate limits
            time.sleep(1)
            
        except Exception as e:
            logger.error(f"Error processing applicant {applicant_id}: {e}")
            error_count += 1
    
    logger.info(f"\n=== LLM Evaluation Results ===")
    logger.info(f"Successfully evaluated: {success_count}")
    logger.info(f"Errors: {error_count}")
    logger.info(f"Total processed: {success_count + error_count}")

if __name__ == "__main__":
    main()