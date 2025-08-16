"""
Test script to verify Airtable API connectivity and permissions
"""

import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

AIRTABLE_API_KEY = os.getenv('AIRTABLE_API_KEY')
AIRTABLE_BASE_ID = os.getenv('AIRTABLE_BASE_ID')

def test_airtable_connection():
    """Test basic Airtable API connection"""
    
    if not AIRTABLE_API_KEY:
        print("❌ AIRTABLE_API_KEY not found in environment variables")
        return False
    
    if not AIRTABLE_BASE_ID:
        print("❌ AIRTABLE_BASE_ID not found in environment variables")
        return False
    
    print("🧪 Testing Airtable API Connection...")
    print(f"📋 Base ID: {AIRTABLE_BASE_ID}")
    print(f"🔑 API Key: {AIRTABLE_API_KEY[:20]}...")
    
    # Test connection by trying to fetch base metadata
    headers = {
        'Authorization': f'Bearer {AIRTABLE_API_KEY}',
        'Content-Type': 'application/json'
    }
    
    # First, test if we can access the base at all
    url = f"https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables"
    
    try:
        print("\n🔍 Testing base access...")
        response = requests.get(url, headers=headers, timeout=10)
        
        print(f"📡 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Base access successful!")
            data = response.json()
            
            if 'tables' in data:
                print(f"📊 Found {len(data['tables'])} tables in base:")
                for table in data['tables']:
                    print(f"   - {table['name']} (ID: {table['id']})")
            
            return True
            
        elif response.status_code == 401:
            print("❌ Authentication failed!")
            print("🔧 Possible issues:")
            print("   1. Invalid API key")
            print("   2. API key doesn't have access to this base")
            print("   3. API key format is incorrect")
            return False
            
        elif response.status_code == 404:
            print("❌ Base not found!")
            print("🔧 Possible issues:")
            print("   1. Incorrect Base ID")
            print("   2. Base doesn't exist or was deleted")
            print("   3. You don't have access to this base")
            return False
            
        else:
            print(f"❌ Unexpected error: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Network error: {e}")
        return False

def test_table_access():
    """Test access to specific tables"""
    
    if not AIRTABLE_API_KEY or not AIRTABLE_BASE_ID:
        return False
    
    headers = {
        'Authorization': f'Bearer {AIRTABLE_API_KEY}',
        'Content-Type': 'application/json'
    }
    
    tables_to_test = ['Applicants', 'Personal Details', 'Work Experience', 'Salary Preferences']
    
    print("\n🧪 Testing individual table access...")
    
    for table_name in tables_to_test:
        url = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{table_name}"
        
        try:
            response = requests.get(url, headers=headers, params={'maxRecords': 1}, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                record_count = len(data.get('records', []))
                print(f"   ✅ {table_name}: Accessible ({record_count} sample records)")
            elif response.status_code == 404:
                print(f"   ❌ {table_name}: Table not found")
            else:
                print(f"   ❌ {table_name}: Error {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"   ❌ {table_name}: Network error - {e}")

def main():
    print("🚀 Airtable API Connection Test")
    print("=" * 50)
    
    # Test basic connection
    connection_success = test_airtable_connection()
    
    if connection_success:
        # Test table access
        test_table_access()
        
        print("\n✅ Connection test completed successfully!")
        print("You can now run the main scripts.")
    else:
        print("\n❌ Connection test failed!")
        print("\n🔧 How to fix:")
        print("1. Get your API key from: https://airtable.com/create/tokens")
        print("2. Get your Base ID from: https://airtable.com/api (select your base)")
        print("3. Make sure your .env file has the correct values")
        print("4. Ensure your API key has read/write permissions")

if __name__ == "__main__":
    main()