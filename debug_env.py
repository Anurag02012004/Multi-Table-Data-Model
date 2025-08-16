"""
Debug script to check environment variables and API connectivity
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

print("🔍 Environment Variables Check")
print("=" * 50)

# Check if .env file exists
env_file_exists = os.path.exists('.env')
print(f"📄 .env file exists: {env_file_exists}")

if not env_file_exists:
    print("❌ .env file not found! Please create one.")
    print("\nCreate a .env file with the following format:")
    print("AIRTABLE_API_KEY=pat_xxxxxxxxxxxxxxxxx.xxxxxxxxxxxxxxxx")
    print("AIRTABLE_BASE_ID=appXXXXXXXXXXXXXX")
    print("OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")
else:
    # Check environment variables
    airtable_key = os.getenv('AIRTABLE_API_KEY')
    base_id = os.getenv('AIRTABLE_BASE_ID')
    openai_key = os.getenv('OPENAI_API_KEY')
    
    print(f"🔑 AIRTABLE_API_KEY: {'✅ Set' if airtable_key else '❌ Missing'}")
    if airtable_key:
        print(f"   Length: {len(airtable_key)} characters")
        print(f"   Starts with: {airtable_key[:10]}...")
    
    print(f"🗂️  AIRTABLE_BASE_ID: {'✅ Set' if base_id else '❌ Missing'}")
    if base_id:
        print(f"   Value: {base_id}")
    
    print(f"🤖 OPENAI_API_KEY: {'✅ Set' if openai_key else '❌ Missing'}")
    if openai_key:
        print(f"   Length: {len(openai_key)} characters")
        print(f"   Starts with: {openai_key[:10]}...")

print("\n" + "=" * 50)
print("📋 Next Steps:")
print("1. Ensure .env file exists in the same directory as your scripts")
print("2. Check that your Airtable API key is valid and has the right permissions")
print("3. Verify your Base ID matches your Airtable base")
print("4. Run: python3 test_connection.py to test API connectivity")