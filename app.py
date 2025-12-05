import streamlit as st
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from voice_agent_db import OrderVoiceAgent, OrderDatabaseTool
import sqlite3
import pandas as pd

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

# Header
st.markdown('<p class="main-header">📦 Order Tracking Voice Assistant</p>', unsafe_allow_html=True)

# Sidebar - Configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    
    eleven_key = st.text_input("ElevenLabs API Key", type="password", value="")
    groq_key = st.text_input("Groq API Key", type="password", value="")
    
    if st.button("🚀 Initialize Agent"):
        if eleven_key and groq_key:
            try:
                st.session_state.agent = OrderVoiceAgent(
                    eleven_api_key=eleven_key,
                    groq_api_key=groq_key,
                    db_name="online_sales.db"
                )
                st.success("✅ Agent initialized!")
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
    
    # Input area
    st.divider()
    
    # Quick test buttons
    st.subheader("🎯 Quick Test Queries")
    col_a, col_b, col_c = st.columns(3)
    
    with col_a:
        if st.button("Check Order ORD2025000001"):
            if st.session_state.agent:
                query = "What's the status of order ORD2025000001?"
                st.session_state.conversation.append({'role': 'user', 'content': query})
                response = st.session_state.agent.process_text_query(query)
                st.session_state.conversation.append({'role': 'agent', 'content': response})
                st.rerun()
    
    with col_b:
        if st.button("Check by Phone 555-0101"):
            if st.session_state.agent:
                query = "Check orders for phone 555-0101"
                st.session_state.conversation.append({'role': 'user', 'content': query})
                response = st.session_state.agent.process_text_query(query)
                st.session_state.conversation.append({'role': 'agent', 'content': response})
                st.rerun()
    
    with col_c:
        if st.button("Check John Smith"):
            if st.session_state.agent:
                query = "I'm John Smith, what's my order status?"
                st.session_state.conversation.append({'role': 'user', 'content': query})
                response = st.session_state.agent.process_text_query(query)
                st.session_state.conversation.append({'role': 'agent', 'content': response})
                st.rerun()
    
    st.divider()
    
    # Custom query input
    with st.form("query_form", clear_on_submit=True):
        user_input = st.text_input("Type your query:", placeholder="e.g., What's my order status?")
        submit = st.form_submit_button("📤 Send")
        
        if submit and user_input:
            if st.session_state.agent:
                st.session_state.conversation.append({'role': 'user', 'content': user_input})
                response = st.session_state.agent.process_text_query(user_input)
                st.session_state.conversation.append({'role': 'agent', 'content': response})
                st.rerun()
            else:
                st.error("⚠️ Please initialize the agent first (sidebar)")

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
    <p>🎤 Voice Agent powered by Groq + ElevenLabs | 📦 Order Tracking System</p>
</div>
""", unsafe_allow_html=True)