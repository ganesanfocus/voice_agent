from faster_whisper import WhisperModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from elevenlabs import ElevenLabs
from qdrant_client import QdrantClient, models
from sentence_transformers import SentenceTransformer
import uuid
import sqlite3
import re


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
        # Clean phone number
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


class OrderAssistantAgent:
    def __init__(self, groq_api_key, db_name="online_sales.db"):
        self.llm = ChatGroq(
            api_key=groq_api_key,
            model="llama-3.3-70b-versatile",
            temperature=0.3
        )
        
        self.db_tool = OrderDatabaseTool(db_name)
        
        self.system_prompt = """You are a helpful customer service voice assistant for an online store.
You help customers track their orders. Keep responses brief, friendly, and natural for voice.

When customers ask about orders, you can:
1. Look up orders by order number
2. Look up orders by phone number
3. Look up orders by customer name

Always be polite and empathetic, especially if there are delays."""
        
        self.conversation_history = [SystemMessage(content=self.system_prompt)]
    
    def extract_order_info(self, text):
        """Extract order number, phone, or name from user query"""
        # Extract order number (ORD followed by digits)
        order_match = re.search(r'ORD\d+', text.upper())
        if order_match:
            return ('order', order_match.group())
        
        # Extract phone number
        phone_match = re.search(r'\d{3}[-.]?\d{4}', text)
        if phone_match:
            return ('phone', phone_match.group())
        
        # Check if asking about "my order" or contains a name
        if any(word in text.lower() for word in ['my order', 'my name is', "i'm"]):
            # Try to extract name
            name_patterns = [
                r"name is (\w+)",
                r"i'm (\w+)",
                r"this is (\w+)"
            ]
            for pattern in name_patterns:
                name_match = re.search(pattern, text.lower())
                if name_match:
                    return ('name', name_match.group(1).title())
        
        return (None, None)
    
    def format_order_info(self, order):
        """Format order information for voice response"""
        if not order:
            return None
        
        order_id, cust_name, phone, order_num, amount, payment, status, delivery, expected, delay = order
        
        response = f"Order {order_num} for {cust_name}. "
        response += f"Amount: ${amount}. "
        response += f"Payment status: {payment}. "
        response += f"Order status: {status}. "
        
        if status == "Delivered" and delivery:
            response += f"Delivered on {delivery}. "
        elif status == "Delayed" and delay:
            response += f"Expected by {expected}, but delayed due to {delay}. "
        elif status in ["Processing", "Shipped"]:
            response += f"Expected delivery: {expected}. "
        
        return response
    
    def query_database(self, query_type, query_value):
        """Query database based on type"""
        if query_type == 'order':
            order = self.db_tool.get_order_by_number(query_value)
            if order:
                return self.format_order_info(order)
            else:
                return f"I couldn't find order {query_value}. Can you verify the order number?"
        
        elif query_type == 'phone':
            orders = self.db_tool.get_orders_by_phone(query_value)
            if orders:
                if len(orders) == 1:
                    return self.format_order_info(orders[0])
                else:
                    response = f"I found {len(orders)} orders for this phone number. "
                    for order in orders[:3]:
                        response += f"{order[3]}: {order[6]}. "
                    return response
            else:
                return f"I couldn't find any orders for phone number {query_value}."
        
        elif query_type == 'name':
            orders = self.db_tool.get_orders_by_name(query_value)
            if orders:
                if len(orders) == 1:
                    return self.format_order_info(orders[0])
                else:
                    response = f"I found {len(orders)} orders for {query_value}. "
                    for order in orders[:3]:
                        response += f"{order[3]}: {order[6]}. "
                    return response
            else:
                return f"I couldn't find any orders for {query_value}. Can you provide your order number?"
        
        return None
    
    def get_reply(self, user_text):
        """Get AI response with database integration"""
        # Try to extract order info
        query_type, query_value = self.extract_order_info(user_text)
        
        # If we found order info, query database
        if query_type and query_value:
            db_result = self.query_database(query_type, query_value)
            if db_result:
                # Add to conversation
                self.conversation_history.append(HumanMessage(content=user_text))
                self.conversation_history.append(SystemMessage(content=f"Database result: {db_result}"))
                
                # Generate natural response
                response = self.llm.invoke(self.conversation_history + [
                    HumanMessage(content="Based on the database result, give a natural voice response.")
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


class TextToSpeech:
    def __init__(self, api_key):
        self.client = ElevenLabs(api_key=api_key)
        self.voice_id = "JBFqnCBsd6RMkjVDRZzb"
    
    def synthesize_speech(self, text, output_file="output.mp3"):
        audio_generator = self.client.text_to_speech.convert(
            voice_id=self.voice_id,
            model_id="eleven_multilingual_v2",
            text=text
        )
        
        with open(output_file, "wb") as f:
            for chunk in audio_generator:
                f.write(chunk)
        
        return output_file


class OrderVoiceAgent:
    def __init__(self, eleven_api_key, groq_api_key, db_name="online_sales.db"):
        print("🚀 Initializing Order Voice Agent...")
        self.agent = OrderAssistantAgent(groq_api_key, db_name)
        self.tts = TextToSpeech(eleven_api_key)
        print("✅ Agent Ready!")
    
    def process_text_query(self, user_text):
        """Process text query and return response"""
        print(f"\n👤 Customer: {user_text}")
        response = self.agent.get_reply(user_text)
        print(f"🤖 Agent: {response}")
        return response
    
    def process_voice_query(self, user_text, output_file="response.mp3"):
        """Process query and generate voice response"""
        response = self.process_text_query(user_text)
        print(f"🔊 Generating audio...")
        audio_file = self.tts.synthesize_speech(response, output_file)
        print(f"✅ Audio saved: {audio_file}")
        return response, audio_file


# Test the system
if __name__ == "__main__":
    # Initialize
    ELEVEN_API_KEY = "your_elevenlabs_api_key"
    GROQ_API_KEY = "your_groq_api_key"
    
    agent = OrderVoiceAgent(
        eleven_api_key=ELEVEN_API_KEY,
        groq_api_key=GROQ_API_KEY
    )
    
    # Test queries
    test_queries = [
        "Hi, I want to check my order status",
        "My order number is ORD2025000001",
        "What's the status of order ORD2025000005?",
        "I'm John Smith, do I have any orders?",
    ]
    
    print("\n" + "="*60)
    print("TESTING ORDER VOICE AGENT")
    print("="*60)
    
    for query in test_queries:
        agent.process_text_query(query)
        print("-" * 60)