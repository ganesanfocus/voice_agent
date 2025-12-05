from faster_whisper import WhisperModel
# from langchain import create_react_agent
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_groq import ChatGroq
from elevenlabs import ElevenLabs
from qdrant_client import QdrantClient, models
from sentence_transformers import SentenceTransformer
import os
from dotenv import load_dotenv

load_dotenv()

import uuid

# ===========================
# FIXED Classes
# ===========================

class SpeechToText:
    def __init__(self):
        self.model = WhisperModel("large-v3", device="cpu", compute_type="int8")
    
    def transcribe_audio(self, audio_file_path):
        """Convert audio file to text"""
        segments, _ = self.model.transcribe(audio_file_path, beam_size=1)
        return " ".join([s.text for s in segments])


class ConversationalAgent:
    def __init__(self, groq_api_key):
        self.llm = ChatGroq(
            api_key=groq_api_key,
            model="llama-3.3-70b-versatile",
            temperature=0.7
        )
        
        # System prompt
        self.system_prompt = "You are a helpful, concise voice assistant. Keep responses brief and natural."
        
        # Conversation history
        self.conversation_history = [
            SystemMessage(content=self.system_prompt)
        ]
    
    def get_reply(self, user_text):
        """Get AI response with conversation memory"""
        # Add user message to history
        self.conversation_history.append(
            HumanMessage(content=user_text)
        )
        
        # Get response from LLM with full history
        response = self.llm.invoke(self.conversation_history)
        
        # Add assistant response to history
        self.conversation_history.append(response)
        
        return response.content
    
    def clear_history(self):
        """Reset conversation history"""
        self.conversation_history = [
            SystemMessage(content=self.system_prompt)
        ]


class TextToSpeech:
    def __init__(self, api_key):
        self.client = ElevenLabs(api_key=api_key)
        self.voice_id = "JBFqnCBsd6RMkjVDRZzb"  # George voice
    
    def synthesize_speech(self, text, output_file="output.mp3"):
        """Convert text to speech and save to file"""
        audio_generator = self.client.text_to_speech.convert(
            voice_id=self.voice_id,
            model_id="eleven_multilingual_v2",
            text=text
        )
        
        # Save to file
        with open(output_file, "wb") as f:
            for chunk in audio_generator:
                f.write(chunk)
        
        print(f"Audio saved to {output_file}")
        return output_file


class VoiceMemory:
    def __init__(self):
        self.qdrant = QdrantClient(":memory:")
        self.embedder = SentenceTransformer("all-MiniLM-L6-v2")
        
        self.qdrant.create_collection(
            "voice_mem",
            vectors_config=models.VectorParams(
                size=384, 
                distance=models.Distance.COSINE
            )
        )
    
    def remember(self, text):
        """Store a conversation in memory"""
        vec = self.embedder.encode([text])[0].tolist()
        self.qdrant.upsert(
            "voice_mem",
            [models.PointStruct(
                id=str(uuid.uuid4()),
                vector=vec,
                payload={"text": text}
            )]
        )
    
    def recall(self, query, limit=3):
        """Retrieve relevant past conversations"""
        query_vec = self.embedder.encode([query])[0].tolist()
        results = self.qdrant.search(
            collection_name="voice_mem",
            query_vector=query_vec,
            limit=limit
        )
        return [hit.payload["text"] for hit in results]


class VoiceAgent:
    def __init__(self, eleven_api_key, groq_api_key):
        print("Initializing Speech-to-Text...")
        self.stt = SpeechToText()
        
        print("Initializing Conversational Agent...")
        self.agent = ConversationalAgent(groq_api_key)
        
        print("Initializing Text-to-Speech...")
        self.tts = TextToSpeech(eleven_api_key)
        
        print("Initializing Memory System...")
        self.memory = VoiceMemory()
        
        print("✅ Voice Agent Ready!")
    
    def process_audio_file(self, audio_file_path, output_file="response.mp3"):
        """Process audio file and generate response"""
        print(f"\n📁 Processing: {audio_file_path}")
        
        # Step 1: Transcribe
        print("🎤 Transcribing...")
        user_text = self.stt.transcribe_audio(audio_file_path)
        print(f"User said: '{user_text}'")
        
        # Step 2: Recall memory
        print("🧠 Checking memory...")
        past_context = self.memory.recall(user_text)
        if past_context:
            print(f"Recalled: {past_context}")
        
        # Step 3: Get response
        print("💭 Generating response...")
        response_text = self.agent.get_reply(user_text)
        print(f"Agent response: '{response_text}'")
        
        # Step 4: Remember
        print("💾 Saving to memory...")
        self.memory.remember(f"User: {user_text}")
        self.memory.remember(f"Agent: {response_text}")
        
        # Step 5: Synthesize speech
        print("🔊 Converting to speech...")
        audio_file = self.tts.synthesize_speech(response_text, output_file)
        
        print(f"✅ Done! Play: {audio_file}\n")
        return response_text, audio_file


# ===========================
# TESTS
# ===========================

def test_text_only(agent):
    """Test without audio - just text in/out"""
    print("\n=== TEST 1: Text-Only Conversation ===")
    
    test_queries = [
        "Hello! My name is John.",
        "What's my name?",
        "Tell me a fun fact about space."
    ]
    
    for query in test_queries:
        print(f"\n👤 User: {query}")
        response = agent.agent.get_reply(query)
        print(f"🤖 Agent: {response}")
        
        # Save to memory
        agent.memory.remember(f"User: {query}")
        agent.memory.remember(f"Agent: {response}")


def test_tts_only(agent):
    """Test just text-to-speech"""
    print("\n=== TEST 2: Text-to-Speech ===")
    test_text = "Hello! This is a test of the text to speech system."
    agent.tts.synthesize_speech(test_text, "test_tts.mp3")
    print("✅ Play test_tts.mp3 to hear the result")


def test_with_audio(agent, audio_file):
    """Test complete pipeline with audio file"""
    print("\n=== TEST 3: Full Voice Pipeline ===")
    agent.process_audio_file(audio_file, "full_test_response.mp3")

# ===========================
# MAIN TEST RUNNER
# ===========================

if __name__ == "__main__":
    # ⚠️ REPLACE WITH YOUR API KEYS
    ELEVEN_API_KEY = os.getenv("ELEVEN_API_KEY")
    GROQ_API_KEY =os.getenv("GROQ_API_KEY")
    
    # Initialize agent
    print("🚀 Starting Voice Agent Tests...\n")
    agent = VoiceAgent(
        eleven_api_key=os.getenv("ELEVEN_API_KEY"),
        groq_api_key=os.getenv("GROQ_API_KEY")
    )
    
    # Run tests
    test_text_only(agent)
    test_tts_only(agent)


    # If you have an audio file, test with it:
    # test_with_audio(agent, "your_audio.wav")
    
    print("\n✅ All tests completed!")