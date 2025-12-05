from flask import Flask, request, Response
from twilio.twiml.voice_response import VoiceResponse, Gather
from twilio.rest import Client
import os
import sys

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from tamil_voice_agent import TamilVoiceAgent
except ImportError:
    from voice_agent_db import OrderVoiceAgent as TamilVoiceAgent

app = Flask(__name__)

# Initialize agent
ELEVEN_API_KEY = os.getenv("ELEVEN_API_KEY", "your_elevenlabs_key")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "your_groq_key")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "your_twilio_sid")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "your_twilio_token")

print(f"🚀 Initializing agent...")
try:
    agent = TamilVoiceAgent(
        eleven_api_key=ELEVEN_API_KEY,
        groq_api_key=GROQ_API_KEY,
        db_name="online_sales.db"
    )
    print("✅ Agent initialized!")
except Exception as e:
    print(f"⚠️ Agent initialization error: {e}")
    agent = None

# Session storage (use Redis in production)
sessions = {}

@app.route("/", methods=['GET'])
def home():
    """Home page - shows service is running"""
    return """
    <h1>🤖 Voice Agent Server Running!</h1>
    <p>✅ Status: Active</p>
    <p>📞 Twilio Webhook: /incoming-call</p>
    <p>🔧 Test: <a href="/status">Check Status</a></p>
    """

@app.route("/status", methods=['GET'])
def status():
    """Health check endpoint"""
    return {
        "status": "running",
        "agent": "initialized" if agent else "not initialized",
        "endpoints": {
            "incoming_call": "/incoming-call",
            "process_speech": "/process-speech"
        }
    }


@app.route("/incoming-call", methods=['POST', 'GET'])
def incoming_call():
    """Handle incoming phone call"""
    print(f"\n📞 Incoming call received!")
    print(f"   From: {request.values.get('From', 'Unknown')}")
    print(f"   To: {request.values.get('To', 'Unknown')}")
    
    response = VoiceResponse()
    
    # Welcome message
    response.say(
        "Hello! Welcome to our order tracking service. How can I help you today?",
        voice='Polly.Matthew',
        language='en-US'
    )
    
    # Start gathering user input
    gather = Gather(
        input='speech',
        action='/process-speech',
        timeout=5,
        speech_timeout='auto',
        language='en-US'
    )
    response.append(gather)
    
    # If no input, repeat
    response.say("I didn't hear anything. Please say your question.")
    response.redirect('/incoming-call')
    
    print(f"   Response: {str(response)}")
    return Response(str(response), mimetype='text/xml')


@app.route("/process-speech", methods=['POST'])
def process_speech():
    """Process user's speech input"""
    print(f"\n🎤 Processing speech...")
    
    response = VoiceResponse()
    
    # Get transcribed text from Twilio
    user_text = request.form.get('SpeechResult', '')
    call_sid = request.form.get('CallSid', '')
    confidence = request.form.get('Confidence', 'N/A')
    
    print(f"   Transcribed: '{user_text}'")
    print(f"   Confidence: {confidence}")
    print(f"   Call SID: {call_sid}")
    
    if not user_text:
        response.say("I didn't catch that. Could you repeat?")
        response.redirect('/incoming-call')
        return Response(str(response), mimetype='text/xml')
    
    try:
        if not agent:
            response.say("Sorry, the system is not ready. Please try again later.")
            response.hangup()
            return Response(str(response), mimetype='text/xml')
        
        # Get agent response
        print(f"   Getting agent response...")
        agent_response = agent.process_text_query(user_text)
        print(f"   Agent says: '{agent_response}'")
        
        # Speak the response
        response.say(agent_response, voice='Polly.Matthew', language='en-US')
        
        # Ask if they need anything else
        gather = Gather(
            input='speech',
            action='/process-speech',
            timeout=5,
            speech_timeout='auto',
            language='en-US'
        )
        gather.say("Is there anything else I can help you with?")
        response.append(gather)
        
        # If no response, end call
        response.say("Thank you for calling. Have a great day!")
        response.hangup()
        
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        response.say("I'm having trouble processing that. Let me transfer you to a representative.")
        # In production, add actual transfer number
        # response.dial("+1234567890")
        response.say("Please call back later. Goodbye!")
        response.hangup()
    
    print(f"   Response sent")
    return Response(str(response), mimetype='text/xml')


if __name__ == "__main__":
    print("🚀 Starting Twilio Voice Agent Server...")
    print("📞 Webhook URL: http://your-domain.com/incoming-call")
    app.run(host='0.0.0.0', port=5000, debug=True)