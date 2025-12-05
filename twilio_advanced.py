from flask import Flask, request, Response
from twilio.twiml.voice_response import VoiceResponse, Start, Stream
import json
import base64
from voice_agent_db import OrderVoiceAgent
import os
from dotenv import load_dotenv
app = Flask(__name__)

load_dotenv()

# Initialize agent
ELEVEN_API_KEY = os.getenv("ELEVEN_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

agent = OrderVoiceAgent(
    eleven_api_key=ELEVEN_API_KEY,
    groq_api_key=GROQ_API_KEY,
    db_name="online_sales.db"
)

@app.route("/voice", methods=['POST'])
def voice():
    """Handle incoming call with Media Streams"""
    response = VoiceResponse()
    
    # Start media stream
    start = Start()
    stream = Stream(url='wss://your-websocket-server.com/stream')
    start.append(stream)
    response.append(start)
    
    # Initial message
    response.say("Connecting you to our AI assistant...")
    
    return Response(str(response), mimetype='text/xml')


@app.route("/outbound-call", methods=['POST'])
def make_outbound_call():
    """Make an outbound call to notify customer"""
    from twilio.rest import Client
    
    # Get order info from request
    data = request.json
    phone_number = data.get('phone')
    order_number = data.get('order_number')
    
    # Initialize Twilio client
    client = Client(
        os.getenv("TWILIO_ACCOUNT_SID"),
        os.getenv("TWILIO_AUTH_TOKEN")
    )
    
    # Make the call
    call = client.calls.create(
        to=phone_number,
        from_=os.getenv("TWILIO_PHONE_NUMBER"),
        url='http://your-domain.com/outbound-message',
        method='POST'
    )
    
    return {"status": "success", "call_sid": call.sid}


@app.route("/outbound-message", methods=['POST'])
def outbound_message():
    """Message for outbound call"""
    response = VoiceResponse()
    
    # Get order details from database
    # This would be passed via query parameters in production
    message = """
    Hello! This is a notification about your order.
    Your package has been shipped and will arrive tomorrow.
    Press 1 to hear more details, or press 2 to speak with a representative.
    """
    
    gather = response.gather(
        num_digits=1,
        action='/handle-outbound-input',
        timeout=10
    )
    gather.say(message)
    
    return Response(str(response), mimetype='text/xml')


@app.route("/handle-outbound-input", methods=['POST'])
def handle_outbound_input():
    """Handle customer input from outbound call"""
    response = VoiceResponse()
    digit = request.form.get('Digits', '')
    
    if digit == '1':
        # Provide more details
        response.say("Your order ORD2025000001 is currently in transit. Expected delivery is December 5th.")
        response.say("Thank you for your patience. Goodbye!")
    elif digit == '2':
        # Transfer to representative
        response.say("Connecting you to a representative.")
        response.dial("+1234567890")
    else:
        response.say("Invalid input. Goodbye!")
    
    response.hangup()
    return Response(str(response), mimetype='text/xml')


if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)