from elevenlabs import ElevenLabs
import os

# Your ElevenLabs API key
ELEVEN_API_KEY = "sk_48f0c8915940a4fad4251361b23a229205e154f788668c5f"

print("🎤 Creating Tamil Test Audio Files\n")

# Initialize ElevenLabs
client = ElevenLabs(api_key=ELEVEN_API_KEY)

# Tamil test sentences
tamil_sentences = {
    "tamil_audio.wav": "என் ஆர்டர் எண் ORD2025000001. நிலை என்ன?",
    "tamil_greeting.wav": "வணக்கம். என் பெயர் ராஜ்.",
    "tamil_order_check.wav": "ஆர்டர் ORD2025000005 எப்போது டெலிவரி ஆகும்?",
}

for filename, text in tamil_sentences.items():
    print(f"📝 Creating: {filename}")
    print(f"   Text: {text}")
    
    try:
        # Generate audio
        audio = client.text_to_speech.convert(
            voice_id="JBFqnCBsd6RMkjVDRZzb",  # George voice
            model_id="eleven_multilingual_v2",
            text=text
        )
        
        # Save to file
        with open(filename, "wb") as f:
            for chunk in audio:
                f.write(chunk)
        
        print(f"   ✅ Saved: {filename}\n")
        
    except Exception as e:
        print(f"   ❌ Error: {str(e)}\n")

print("="*60)
print("✅ Tamil audio files created!")
print("="*60)
print("\nCreated files:")
for filename in tamil_sentences.keys():
    if os.path.exists(filename):
        print(f"  ✅ {filename}")
    else:
        print(f"  ❌ {filename} (failed)")

print("\n💡 Now run: python test_tamil_agent.py")