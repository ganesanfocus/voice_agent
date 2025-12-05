from faster_whisper import WhisperModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from elevenlabs import ElevenLabs
import sqlite3
import re


class TamilSpeechToText:
    """Enhanced Speech-to-Text with Tamil support"""
    def __init__(self):
        # large-v3 has best Tamil support
        self.model = WhisperModel("large-v3", device="cpu", compute_type="int8")
    
    def transcribe_audio(self, audio_file_path, language="ta"):
        """Convert audio to text with Tamil optimization
        
        Args:
            audio_file_path: Path to audio file
            language: 'ta' for Tamil, 'en' for English, None for auto-detect
        """
        if language:
            segments, info = self.model.transcribe(
                audio_file_path, 
                language=language,
                beam_size=5,  # Better accuracy
                vad_filter=True,  # Remove silence
                vad_parameters=dict(min_silence_duration_ms=500)
            )
        else:
            # Auto-detect language
            segments, info = self.model.transcribe(
                audio_file_path,
                beam_size=5,
                vad_filter=True
            )
        
        detected_lang = info.language if hasattr(info, 'language') else 'unknown'
        print(f"🌐 Detected language: {detected_lang}")
        
        text = " ".join([s.text for s in segments])
        return text, detected_lang


class OrderDatabaseTool:
    """Database tool for order queries"""
    def __init__(self, db_name="online_sales.db"):
        self.db_name = db_name
    
    def connect(self):
        return sqlite3.connect(self.db_name)
    
    def get_order_by_number(self, order_number):
        """Get order by order number"""
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM orders WHERE order_number = ?', (order_number,))
        result = cursor.fetchone()
        conn.close()
        return result
    
    def get_orders_by_phone(self, phone):
        """Get orders by phone"""
        phone = re.sub(r'\D', '', phone)
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM orders WHERE phone LIKE ?', (f'%{phone}%',))
        results = cursor.fetchall()
        conn.close()
        return results
    
    def get_orders_by_name(self, name):
        """Get orders by customer name"""
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM orders WHERE cust_name LIKE ?', (f'%{name}%',))
        results = cursor.fetchall()
        conn.close()
        return results


class MultilingualOrderAgent:
    """Agent that supports Tamil and English"""
    def __init__(self, groq_api_key, db_name="online_sales.db"):
        self.llm = ChatGroq(
            api_key=groq_api_key,
            model="llama-3.3-70b-versatile",
            temperature=0.3
        )
        
        self.db_tool = OrderDatabaseTool(db_name)
        
        # Multilingual system prompt
        self.system_prompt = """You are a helpful customer service assistant for an online store.
You can respond in Tamil or English based on the customer's language.

Tamil: நீங்கள் ஆன்லைன் கடை வாடிக்கையாளர் சேவை உதவியாளர்.
English: You help customers track their orders.

When customers ask about orders, you can:
1. Look up orders by order number
2. Look up orders by phone number  
3. Look up orders by customer name

Always be polite and helpful in the customer's language."""
        
        self.conversation_history = [SystemMessage(content=self.system_prompt)]
    
    def extract_order_info(self, text):
        """Extract order number, phone, or name from user query"""
        # Extract order number
        order_match = re.search(r'ORD\d+', text.upper())
        if order_match:
            return ('order', order_match.group())
        
        # Extract phone number
        phone_match = re.search(r'\d{3}[-.]?\d{4}', text)
        if phone_match:
            return ('phone', phone_match.group())
        
        # Check for name patterns (English or Tamil)
        if any(word in text.lower() for word in ['my order', 'my name', "i'm", 'என் ஆர்டர்', 'என் பெயர்']):
            name_patterns = [
                r"name is (\w+)",
                r"i'm (\w+)",
                r"this is (\w+)",
                r"பெயர் (\w+)"
            ]
            for pattern in name_patterns:
                name_match = re.search(pattern, text.lower())
                if name_match:
                    return ('name', name_match.group(1).title())
        
        return (None, None)
    
    def format_order_info(self, order, language="en"):
        """Format order information in Tamil or English"""
        if not order:
            return None
        
        order_id, cust_name, phone, order_num, amount, payment, status, delivery, expected, delay = order
        
        if language == "ta":
            # Tamil response
            response = f"ஆர்டர் எண் {order_num}, வாடிக்கையாளர் {cust_name}. "
            response += f"தொகை: ₹{amount}. "
            response += f"கட்டணம்: {payment}. "
            response += f"நிலை: {status}. "
            
            if status == "Delivered" and delivery:
                response += f"{delivery} அன்று வழங்கப்பட்டது. "
            elif status == "Delayed" and delay:
                response += f"{expected} க்குள் எதிர்பார்க்கப்படுகிறது, ஆனால் {delay} காரணமாக தாமதம். "
            elif status in ["Processing", "Shipped"]:
                response += f"எதிர்பார்க்கப்படும் தேதி: {expected}. "
        else:
            # English response
            response = f"Order {order_num} for {cust_name}. "
            response += f"Amount: ${amount}. "
            response += f"Payment: {payment}. "
            response += f"Status: {status}. "
            
            if status == "Delivered" and delivery:
                response += f"Delivered on {delivery}. "
            elif status == "Delayed" and delay:
                response += f"Expected by {expected}, but delayed due to {delay}. "
            elif status in ["Processing", "Shipped"]:
                response += f"Expected delivery: {expected}. "
        
        return response
    
    def query_database(self, query_type, query_value, language="en"):
        """Query database based on type"""
        if query_type == 'order':
            order = self.db_tool.get_order_by_number(query_value)
            if order:
                return self.format_order_info(order, language)
            else:
                if language == "ta":
                    return f"ஆர்டர் {query_value} கிடைக்கவில்லை. ஆர்டர் எண்ணை சரிபார்க்கவும்."
                else:
                    return f"Order {query_value} not found. Please verify the order number."
        
        elif query_type == 'phone':
            orders = self.db_tool.get_orders_by_phone(query_value)
            if orders:
                if len(orders) == 1:
                    return self.format_order_info(orders[0], language)
                else:
                    if language == "ta":
                        response = f"இந்த தொலைபேசி எண்ணுக்கு {len(orders)} ஆர்டர்கள் கிடைத்தன. "
                    else:
                        response = f"Found {len(orders)} orders for this phone. "
                    for order in orders[:3]:
                        response += f"{order[3]}: {order[6]}. "
                    return response
            else:
                if language == "ta":
                    return f"தொலைபேசி எண் {query_value} க்கு ஆர்டர்கள் கிடைக்கவில்லை."
                else:
                    return f"No orders found for phone {query_value}."
        
        elif query_type == 'name':
            orders = self.db_tool.get_orders_by_name(query_value)
            if orders:
                if len(orders) == 1:
                    return self.format_order_info(orders[0], language)
                else:
                    if language == "ta":
                        response = f"{query_value} க்கு {len(orders)} ஆர்டர்கள் கிடைத்தன. "
                    else:
                        response = f"Found {len(orders)} orders for {query_value}. "
                    for order in orders[:3]:
                        response += f"{order[3]}: {order[6]}. "
                    return response
            else:
                if language == "ta":
                    return f"{query_value} க்கு ஆர்டர்கள் கிடைக்கவில்லை."
                else:
                    return f"No orders found for {query_value}."
        
        return None
    
    def detect_language(self, text):
        """Detect if text is Tamil or English"""
        # Check for Tamil Unicode characters
        tamil_chars = re.findall(r'[\u0B80-\u0BFF]', text)
        if len(tamil_chars) > 3:
            return "ta"
        return "en"
    
    def get_reply(self, user_text, detected_lang="en"):
        """Get AI response with database integration and language support"""
        # Detect language from text
        language = self.detect_language(user_text)
        
        # Try to extract order info
        query_type, query_value = self.extract_order_info(user_text)
        
        # If we found order info, query database
        if query_type and query_value:
            db_result = self.query_database(query_type, query_value, language)
            if db_result:
                self.conversation_history.append(HumanMessage(content=user_text))
                self.conversation_history.append(SystemMessage(content=f"Database: {db_result}"))
                
                response = self.llm.invoke(self.conversation_history + [
                    HumanMessage(content=f"Respond naturally in {'Tamil' if language == 'ta' else 'English'}.")
                ])
                
                self.conversation_history.append(response)
                return response.content
        
        # Regular conversation
        self.conversation_history.append(HumanMessage(content=user_text))
        response = self.llm.invoke(self.conversation_history)
        self.conversation_history.append(response)
        return response.content
    
    def clear_history(self):
        """Reset conversation"""
        self.conversation_history = [SystemMessage(content=self.system_prompt)]


class TamilTextToSpeech:
    """Text-to-Speech with Tamil support"""
    def __init__(self, api_key):
        self.client = ElevenLabs(api_key=api_key)
        # ElevenLabs supports multilingual models
        self.voice_id = "JBFqnCBsd6RMkjVDRZzb"
    
    def synthesize_speech(self, text, output_file="output.mp3", language="en"):
        """Convert text to speech (supports Tamil via multilingual model)"""
        audio_generator = self.client.text_to_speech.convert(
            voice_id=self.voice_id,
            model_id="eleven_multilingual_v2",  # Supports Tamil
            text=text
        )
        
        with open(output_file, "wb") as f:
            for chunk in audio_generator:
                f.write(chunk)
        
        return output_file


class TamilVoiceAgent:
    """Complete Tamil + English voice agent"""
    def __init__(self, eleven_api_key, groq_api_key, db_name="online_sales.db"):
        print("🚀 Initializing Tamil Voice Agent...")
        self.stt = TamilSpeechToText()
        self.agent = MultilingualOrderAgent(groq_api_key, db_name)
        self.tts = TamilTextToSpeech(eleven_api_key)
        print("✅ Tamil Agent Ready!")
    
    def process_text_query(self, user_text, language="auto"):
        """Process text query"""
        print(f"\n👤 Customer: {user_text}")
        response = self.agent.get_reply(user_text, language)
        print(f"🤖 Agent: {response}")
        return response
    
    def process_voice_query(self, audio_file, output_file="response.mp3", language="ta"):
        """Process voice query with Tamil support"""
        print(f"\n📁 Processing: {audio_file}")
        
        # Transcribe (Tamil or auto-detect)
        print("🎤 Transcribing...")
        transcribed_text, detected_lang = self.stt.transcribe_audio(audio_file, language)
        print(f"User said: '{transcribed_text}' (Language: {detected_lang})")
        
        # Get response
        print("💭 Generating response...")
        response = self.agent.get_reply(transcribed_text, detected_lang)
        print(f"Agent response: '{response}'")
        
        # Synthesize speech
        print("🔊 Converting to speech...")
        audio_file = self.tts.synthesize_speech(response, output_file, detected_lang)
        print(f"✅ Audio saved: {audio_file}")
        
        return response, audio_file


# Test with Tamil
if __name__ == "__main__":
    ELEVEN_API_KEY = "your_key"
    GROQ_API_KEY = "your_key"
    
    agent = TamilVoiceAgent(
        eleven_api_key=ELEVEN_API_KEY,
        groq_api_key=GROQ_API_KEY
    )
    
    # Test Tamil queries
    test_queries = [
        "என் ஆர்டர் நிலை என்ன?",  # What's my order status?
        "ஆர்டர் எண் ORD2025000001",  # Order number ORD2025000001
        "What's the status of my order?",  # English
    ]
    
    for query in test_queries:
        agent.process_text_query(query)
        print("-" * 60)