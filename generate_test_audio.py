#!/usr/bin/env python3
"""
Generate test audio file for homework submission.
This creates test_audio.mp3 with the required content:
- Name spoken twice
- Paragraph about AI
- Fake credit card number
- Background noise
"""

from google.cloud import texttospeech_v1
import numpy as np
import soundfile as sf
import os
from dotenv import load_dotenv

load_dotenv()

def generate_test_audio():
    """Generate test audio file with required content."""
    
    # Initialize TTS client
    client = texttospeech_v1.TextToSpeechClient()
    
    # Required content (user should replace "Your Name" with their actual name)
    name = "Your Name"  # User should replace this
    content = f"""
    {name}. {name}.
    
    Artificial intelligence is transforming the way we interact with technology and solve complex problems. 
    Machine learning algorithms can now process vast amounts of data to identify patterns and make predictions 
    with remarkable accuracy. As AI continues to evolve, it promises to revolutionize industries from healthcare 
    to transportation, making our lives more efficient and connected.
    
    The fake credit card number is four five three two, one two three four, five six seven eight, nine zero one zero.
    """
    
    # Configure TTS
    synthesis_input = texttospeech_v1.SynthesisInput(text=content)
    voice = texttospeech_v1.VoiceSelectionParams(
        language_code="en-US",
        ssml_gender=texttospeech_v1.SsmlVoiceGender.NEUTRAL,
    )
    audio_config = texttospeech_v1.AudioConfig(
        audio_encoding=texttospeech_v1.AudioEncoding.LINEAR16,
        sample_rate_hertz=16000
    )
    
    # Generate speech
    response = client.synthesize_speech(
        input=synthesis_input,
        voice=voice,
        audio_config=audio_config
    )
    
    # Convert audio content to numpy array
    import struct
    audio_bytes = response.audio_content
    audio_data = np.array(struct.unpack(f'<{len(audio_bytes)//2}h', audio_bytes), dtype=np.float32) / 32768.0
    
    # Add background noise (simulated fan noise)
    noise = np.random.normal(0, 0.02, len(audio_data))
    audio_with_noise = audio_data + noise
    
    # Normalize
    audio_with_noise = audio_with_noise / np.max(np.abs(audio_with_noise)) * 0.9
    
    # Save as WAV first, then convert to MP3
    sf.write("test_audio_temp.wav", audio_with_noise, 16000)
    
    # Convert to MP3 using ffmpeg (if available)
    import subprocess
    try:
        subprocess.run(
            ["ffmpeg", "-i", "test_audio_temp.wav", "-codec:a", "libmp3lame", "-qscale:a", "2", "test_audio.mp3"],
            check=True,
            capture_output=True
        )
        os.remove("test_audio_temp.wav")
        print("test_audio.mp3 generated successfully!")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("FFmpeg not found. Saving as WAV instead. Please convert to MP3 manually.")
        os.rename("test_audio_temp.wav", "test_audio.wav")
        print("Note: For submission, you need test_audio.mp3. Please record it yourself or convert this file.")

if __name__ == "__main__":
    generate_test_audio()

