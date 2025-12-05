import streamlit as st
import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from voice_agent_db import OrderVoiceAgent, OrderDatabaseTool
import sqlite3
import pandas as pd
import base64

# Page config
st.set_page_config(
    page_title="Order Voice Assistant",
    page_icon="📦",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 10px;
        margin: 1rem 0;
    }
    .user-message {
        background-color: #e3f2fd;
        border-left: 5px solid #2196f3;
        color: #1a1a1a;
    }
    .agent-message {
        background-color: #f1f8e9;
        border-left: 5px solid #4caf50;
        color: #1a1a1a;
    }
    .stButton button {
        width: 100%;
        background-color: #4caf50;
        color: white;
        font-size: 1.1rem;
        padding: 0.5rem;
        border-radius: 5px;
    }
    .chat-message strong {
        color: #000000;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'conversation' not in st.session_state:
    st.session_state.conversation = []
if 'agent' not in st.session_state:
    st.session_state.agent = None
if 'last_audio' not in st.session_state:
    st.session_state.last_audio = None
if 'play_audio' not in st.session_state:
    st.session_state.play_audio = False
if 'agent_initialized' not in st.session_state:
    st.session_state.agent_initialized = False

# Auto-initialize agent on startup
if not st.session_state.agent_initialized:
    ELEVEN_API_KEY = os.getenv("ELEVEN_API_KEY")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    
    if ELEVEN_API_KEY and GROQ_API_KEY:
        try:
            st.session_state.agent = OrderVoiceAgent(
                eleven_api_key=ELEVEN_API_KEY,
                groq_api_key=GROQ_API_KEY,
                db_name="online_sales.db"
            )
            st.session_state.agent_initialized = True
            print("✅ Agent auto-initialized from .env file")
        except Exception as e:
            print(f"⚠️ Auto-initialization failed: {str(e)}")
            st.session_state.agent_initialized = False
    else:
        print("⚠️ API keys not found in .env file")

def autoplay_audio(file_path):
    """Auto-play audio file"""
    with open(file_path, "rb") as f:
        data = f.read()
        b64 = base64.b64encode(data).decode()
        md = f"""
            <audio autoplay="true" controls>
            <source src="data:audio/mp3;base64,{b64}" type="audio/mp3">
            </audio>
            """
        st.markdown(md, unsafe_allow_html=True)

def check_agent():
    """Check if agent is initialized"""
    if not st.session_state.agent:
        st.error("⚠️ Agent not initialized! Check .env file or use manual setup in sidebar.")
        return False
    return True

# Header
st.markdown('<p class="main-header">📦 Order Tracking Voice Assistant</p>', unsafe_allow_html=True)

# Sidebar - Configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # Show initialization status
    if st.session_state.agent_initialized and st.session_state.agent:
        st.success("✅ Agent Auto-Initialized from .env")
        
        if st.button("🔄 Reinitialize Agent"):
            st.session_state.agent = None
            st.session_state.agent_initialized = False
            st.rerun()
    else:
        st.warning("⚠️ Agent not initialized")
        
        # Manual initialization
        with st.expander("Manual Setup (if .env not working)"):
            eleven_key = st.text_input("ElevenLabs API Key", type="password", value="")
            groq_key = st.text_input("Groq API Key", type="password", value="")
            
            if st.button("🚀 Initialize Agent Manually"):
                if eleven_key and groq_key:
                    try:
                        st.session_state.agent = OrderVoiceAgent(
                            eleven_api_key=eleven_key,
                            groq_api_key=groq_key,
                            db_name="online_sales.db"
                        )
                        st.session_state.agent_initialized = True
                        st.success("✅ Agent initialized!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")
                else:
                    st.warning("⚠️ Please enter both API keys")
    
    st.divider()
    
    # Database info
    st.header("📊 Database Info")
    try:
        conn = sqlite3.connect("online_sales.db")
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM orders")
        count = cursor.fetchone()[0]
        st.metric("Total Orders", count)
        conn.close()
    except:
        st.warning("Database not initialized")
    
    if st.button("🗑️ Clear Conversation"):
        st.session_state.conversation = []
        if st.session_state.agent:
            st.session_state.agent.agent.clear_history()
        st.rerun()

# Main layout - Two columns
col1, col2 = st.columns([2, 1])

with col1:
    st.header("💬 Chat Interface")
    
    # Display conversation
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.conversation:
            if msg['role'] == 'user':
                st.markdown(f"""
                <div class="chat-message user-message">
                    <strong>👤 Customer:</strong><br>{msg['content']}
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="chat-message agent-message">
                    <strong>🤖 Agent:</strong><br>{msg['content']}
                </div>
                """, unsafe_allow_html=True)
    
    # Auto-play audio if flag is set (after conversation display)
    if st.session_state.get('play_audio', False):
        if st.session_state.last_audio and os.path.exists(st.session_state.last_audio):
            st.success("🔊 Playing response...")
            autoplay_audio(st.session_state.last_audio)
            st.session_state.play_audio = False  # Reset flag
    
    # Input area
    st.divider()
    
    # Quick test buttons
    st.subheader("🎯 Quick Test Queries")
    col_a, col_b, col_c = st.columns(3)
    
    with col_a:
        if st.button("Check Order ORD2025000001"):
            if check_agent():
                query = "What's the status of order ORD2025000001?"
                st.session_state.conversation.append({'role': 'user', 'content': query})
                response = st.session_state.agent.process_text_query(query)
                st.session_state.conversation.append({'role': 'agent', 'content': response})
                st.rerun()
    
    with col_b:
        if st.button("Check by Phone 555-0101"):
            if check_agent():
                query = "Check orders for phone 555-0101"
                st.session_state.conversation.append({'role': 'user', 'content': query})
                response = st.session_state.agent.process_text_query(query)
                st.session_state.conversation.append({'role': 'agent', 'content': response})
                st.rerun()
    
    with col_c:
        if st.button("Check John Smith"):
            if check_agent():
                query = "I'm John Smith, what's my order status?"
                st.session_state.conversation.append({'role': 'user', 'content': query})
                response = st.session_state.agent.process_text_query(query)
                st.session_state.conversation.append({'role': 'agent', 'content': response})
                st.rerun()
    
    st.divider()
    
    # Voice Input Section
    st.subheader("🎤 Voice Input")
    
    voice_response = st.checkbox("🔊 Get Voice Response", value=True, key="voice_checkbox")
    
    uploaded_audio = st.file_uploader(
        "Upload audio file (WAV, MP3, M4A)", 
        type=['wav', 'mp3', 'm4a'],
        help="Record on your phone/computer and upload",
        key="audio_uploader"
    )
    
    if uploaded_audio is not None:
        if not check_agent():
            st.stop()
        
        st.info("🎤 Processing your voice...")
        
        # Save uploaded file with unique name to avoid caching issues
        temp_file = f"temp_audio_{uploaded_audio.name}"
        with open(temp_file, "wb") as f:
            f.write(uploaded_audio.getbuffer())
        
        try:
            # Transcribe using Whisper
            from faster_whisper import WhisperModel
            model = WhisperModel("base", device="cpu", compute_type="int8")
            segments, _ = model.transcribe(temp_file)
            transcribed_text = " ".join([s.text for s in segments])
            
            st.success(f"📝 You said: **{transcribed_text}**")
            
            # Add to conversation
            st.session_state.conversation.append({'role': 'user', 'content': transcribed_text})
            
            # Get response
            if voice_response:
                import time
                audio_filename = f"response_{int(time.time())}.mp3"
                response, audio_file = st.session_state.agent.process_voice_query(
                    transcribed_text, 
                    audio_filename
                )
                st.session_state.last_audio = audio_file
                st.session_state.play_audio = True  # Set flag to play after rerun
            else:
                response = st.session_state.agent.process_text_query(transcribed_text)
            
            st.session_state.conversation.append({'role': 'agent', 'content': response})
            
            # Clean up
            if os.path.exists(temp_file):
                os.remove(temp_file)
            
            # Rerun to display conversation and play audio
            st.rerun()
            
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")
            if os.path.exists(temp_file):
                os.remove(temp_file)
    
    st.divider()
    
    # Text Input with Voice Option
    st.subheader("⌨️ Text Input")
    
    with st.form("query_form", clear_on_submit=True):
        col_input1, col_input2 = st.columns([5, 1])
        
        with col_input1:
            user_input = st.text_input("Type your query:", placeholder="e.g., What's my order status?")
        
        with col_input2:
            st.write("")
            text_voice = st.checkbox("🔊", value=True, help="Voice response")
        
        submit = st.form_submit_button("📤 Send")
        
        if submit and user_input:
            if not check_agent():
                st.stop()
            
            st.session_state.conversation.append({'role': 'user', 'content': user_input})
            
            if text_voice:
                # Generate unique audio filename
                import time
                audio_filename = f"response_text_{int(time.time())}.mp3"
                response, audio_file = st.session_state.agent.process_voice_query(
                    user_input, 
                    audio_filename
                )
                st.session_state.last_audio = audio_file
                st.session_state.play_audio = True
            else:
                response = st.session_state.agent.process_text_query(user_input)
            
            st.session_state.conversation.append({'role': 'agent', 'content': response})
            st.rerun()
    
    # Show all previous audio responses
    if st.session_state.conversation:
        audio_files = [f for f in os.listdir('.') if f.startswith('response_') and f.endswith('.mp3')]
        if audio_files:
            with st.expander(f"🔊 Previous Voice Responses ({len(audio_files)})"):
                for i, audio_file in enumerate(sorted(audio_files, reverse=True)[:5]):
                    col_audio1, col_audio2 = st.columns([4, 1])
                    with col_audio1:
                        st.write(f"Response {len(audio_files) - i}")
                    with col_audio2:
                        if st.button("▶️", key=f"play_{audio_file}"):
                            autoplay_audio(audio_file)

with col2:
    st.header("📦 Orders Database")
    
    # Show all orders
    try:
        conn = sqlite3.connect("online_sales.db")
        df = pd.read_sql_query("SELECT * FROM orders", conn)
        conn.close()
        
        # Display compact view
        st.dataframe(
            df[['order_number', 'cust_name', 'order_status', 'amount']],
            hide_index=True,
            use_container_width=True
        )
        
        # Expandable full view
        with st.expander("🔍 View Full Order Details"):
            selected_order = st.selectbox(
                "Select Order",
                df['order_number'].tolist()
            )
            
            if selected_order:
                order_data = df[df['order_number'] == selected_order].iloc[0]
                st.write("**Customer:**", order_data['cust_name'])
                st.write("**Phone:**", order_data['phone'])
                st.write("**Amount:**", f"${order_data['amount']}")
                st.write("**Payment:**", order_data['payment_status'])
                st.write("**Status:**", order_data['order_status'])
                st.write("**Expected:**", order_data['expected_delivery_date'])
                if order_data['delivery_date']:
                    st.write("**Delivered:**", order_data['delivery_date'])
                if order_data['delay_reason']:
                    st.warning(f"**Delay Reason:** {order_data['delay_reason']}")
        
    except Exception as e:
        st.error(f"Error loading database: {str(e)}")
        st.info("💡 Run db_model.py first to create the database")

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: #666; padding: 1rem;">
    <p>🎤 Voice Agent: Groq + ElevenLabs + Whisper | 📦 Order Tracking System</p>
</div>
""", unsafe_allow_html=True)