from tamil_voice_agent import TamilVoiceAgent
import os
from dotenv import load_dotenv
load_dotenv()

agent = TamilVoiceAgent(
    eleven_api_key=os.getenv("ELEVEN_API_KEY"),
    groq_api_key=os.getenv("GROQ_API_KEY")
)


# Tamil query
agent.process_text_query("என் ஆர்டர் நிலை என்ன?")

# Tamil audio file
agent.process_voice_query("tamil_audio.wav", language="ta")