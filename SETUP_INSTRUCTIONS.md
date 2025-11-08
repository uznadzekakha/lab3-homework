# Setup and Running Instructions

## Prerequisites

1. **Python 3.10+** installed
2. **FFmpeg** installed (for audio processing)
   - Windows: `choco install ffmpeg`
   - macOS: `brew install ffmpeg`
   - Linux: `sudo apt-get install ffmpeg`
3. **Google Cloud Account** with Speech-to-Text and Text-to-Speech APIs enabled

## Setup Steps

1. **Create virtual environment:**
   ```bash
   py  # Windows
   # or: source .venv/bin/activate  # Linux/Mac
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   python -m spacy download en_core_web_sm
   ```

3. **Set up Google Cloud authentication:**
   ```bash
   gcloud auth application-default login
   gcloud services enable speech.googleapis.com texttospeech.googleapis.com
   ```

4. **Create test audio file:**
   
   **Option A (Recommended):** Record yourself using your phone or Audacity:
   - Say your name clearly twice
   - Read a 3-4 sentence paragraph about AI
   - Say: "four five three two, one two three four, five six seven eight, nine zero one zero"
   - Include some background noise (fan, quiet music)
   - Save as `test_audio.mp3`
   
   **Option B:** Use the generator script (modify with your name first):
   ```bash
   # Edit generate_test_audio.py and replace "Your Name" with your actual name
   python generate_test_audio.py
   ```

5. **Run the pipeline:**
   ```bash
   python audio_pipeline.py test_audio.mp3
   ```

6. **Review outputs:**
   - `output_transcript.txt` - Redacted transcript
   - `output_summary.mp3` - Audio summary
   - `audit.log` - Processing log

7. **Complete reflection.md:**
   - Review the outputs
   - Compare transcript to what you actually said
   - Answer the reflection questions (approximately 300 words)

## Expected Output Files

After running the pipeline, you should have:
- `output_transcript.txt` - Final redacted transcript
- `output_summary.mp3` - Audio summary generated from transcript
- `audit.log` - Structured log of all processing steps

## Troubleshooting

- **Import errors:** Make sure virtual environment is activated and all packages are installed
- **Google Cloud errors:** Verify authentication with `gcloud auth application-default login`
- **Audio format issues:** Ensure audio is in MP3 or WAV format, 16kHz sample rate preferred
- **spaCy model:** Run `python -m spacy download en_core_web_sm` if you get model errors

