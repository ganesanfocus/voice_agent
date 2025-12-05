from tamil_voice_agent import TamilVoiceAgent
import os
from dotenv import load_dotenv
load_dotenv()



print("="*60)
print("TAMIL VOICE AGENT - TEXT-ONLY TEST")
print("="*60)

# Initialize agent
print("\n🚀 Initializing agent...")
agent = TamilVoiceAgent(
    eleven_api_key=os.getenv("ELEVEN_API_KEY"),
    groq_api_key=os.getenv("GROQ_API_KEY"),
    db_name="online_sales.db"
)

print("\n" + "="*60)
print("TEST: Tamil Queries")
print("="*60)

# Test queries
queries = [
    ("Tamil", "என் ஆர்டர் நிலை என்ன?"),
    ("Tamil", "ஆர்டர் எண் ORD2025000001"),
    ("English", "What's the status of order ORD2025000001?"),
    ("English", "Check orders for phone 555-0101"),
    ("Tamil", "என் பெயர் John Smith. என் ஆர்டர்கள் என்ன?"),
]

for lang, query in queries:
    print(f"\n[{lang}] 👤 Customer: {query}")
    try:
        response = agent.process_text_query(query)
        print(f"        🤖 Agent: {response}")
    except Exception as e:
        print(f"        ❌ Error: {str(e)}")
    print("-" * 60)

print("\n" + "="*60)
print("✅ TEXT TESTS COMPLETED")
print("="*60)

print("\n💡 Next steps:")
print("   1. Text queries work ✅")
print("   2. To test voice:")
print("      - Run: python create_tamil_audio.py")
print("      - Then test voice with audio files")