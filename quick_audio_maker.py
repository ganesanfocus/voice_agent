# quick_audio_maker.py
from elevenlabs import ElevenLabs

client = ElevenLabs(api_key="sk_48f0c8915940a4fad4251361b23a229205e154f788668c5f")
audio = client.text_to_speech.convert(
    voice_id="JBFqnCBsd6RMkjVDRZzb",
    text="Hello, my name is John. What is the weather like today?"
)

with open("test_input.mp3", "wb") as f:
    for chunk in audio:
        f.write(chunk)