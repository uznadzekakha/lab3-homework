# Test Audio File (test_audio.mp3)

## Important Note

According to the homework requirements, you need to **record the test audio yourself** as "proof of work". The recording must include:

1. ✅ Your name spoken clearly **twice**
2. ✅ A short paragraph (3-4 sentences) about AI
3. ✅ The fake credit card number spoken aloud: "four five three two, one two three four, five six seven eight, nine zero one zero"
4. ✅ Some mild background noise (a fan, quiet music, etc.)

## Recording Options

### Option 1: Record with Your Phone
- Use your phone's voice recorder
- Record the required content
- Transfer to computer and save as `test_audio.mp3`

### Option 2: Use Audacity (Free Audio Editor)
1. Download Audacity from https://www.audacityteam.org/
2. Click Record and speak the required content
3. Add background noise if needed (Effects > Noise Generator)
4. Export as MP3 (File > Export > Export as MP3)

### Option 3: Use the Generator Script (For Testing Only)
**Note:** This is not recommended for submission as it doesn't demonstrate "proof of work", but you can use it for testing the pipeline:

1. Edit `generate_test_audio.py` and replace "Your Name" with your actual name
2. Run: `python generate_test_audio.py`
3. This will create `test_audio.mp3` (or `test_audio.wav` if FFmpeg is not available)

## File Requirements

- Format: MP3 (or WAV)
- Sample rate: 16kHz (preferred, but the pipeline will resample if needed)
- Location: Save in the same directory as `audio_pipeline.py`

## Next Steps

Once you have `test_audio.mp3`:
1. Run the pipeline: `python audio_pipeline.py test_audio.mp3`
2. Review the generated outputs
3. Complete your reflection.md based on the results

