#!/usr/bin/env python3
"""
Audio AI Pipeline - Complete pipeline for transcribing, analyzing, and summarizing audio.

This script performs:
1. Speech-to-Text transcription using Google Cloud Speech-to-Text
2. Multi-factor confidence scoring (API confidence, SNR, word confidence)
3. PII detection and redaction (credit cards, phones, emails, names, dates)
4. Text summarization
5. Text-to-Speech conversion of summary
6. Audit logging of all operations
"""

import os
import sys
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Optional

# Google Cloud imports
from google.cloud import speech_v1
from google.cloud import texttospeech_v1

# Audio processing
import librosa
import numpy as np
import soundfile as sf

# NLP for PII detection
import spacy
import re

# Environment variables
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging for audit trail
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('audit.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class AudioPipeline:
    """Main pipeline class for audio processing."""
    
    def __init__(self):
        """Initialize the pipeline with Google Cloud clients."""
        self.speech_client = speech_v1.SpeechClient()
        self.tts_client = texttospeech_v1.TextToSpeechClient()
        self.nlp = spacy.load("en_core_web_sm")
        logger.info("Pipeline initialized")
    
    def load_audio(self, audio_path: str) -> Tuple[np.ndarray, int]:
        """
        Load audio file and resample to 16kHz if needed.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Tuple of (audio_data, sample_rate)
        """
        logger.info(f"Loading audio from {audio_path}")
        audio_data, sr = librosa.load(audio_path, sr=16000)
        logger.info(f"Audio loaded: {len(audio_data)} samples at {sr} Hz")
        return audio_data, sr
    
    def calculate_snr(self, audio_data: np.ndarray) -> float:
        """
        Calculate Signal-to-Noise Ratio (SNR) of audio.
        
        Args:
            audio_data: Audio signal array
            
        Returns:
            SNR in dB
        """
        # Simple SNR estimation: signal power vs noise floor
        signal_power = np.mean(audio_data ** 2)
        # Estimate noise as low-energy portions
        threshold = np.percentile(np.abs(audio_data), 10)
        noise_mask = np.abs(audio_data) < threshold
        if np.sum(noise_mask) > 0:
            noise_power = np.mean(audio_data[noise_mask] ** 2)
        else:
            noise_power = signal_power * 0.01  # Fallback
        
        if noise_power > 0:
            snr_db = 10 * np.log10(signal_power / noise_power)
        else:
            snr_db = 60.0  # High SNR if no noise detected
        
        logger.info(f"SNR calculated: {snr_db:.2f} dB")
        return snr_db
    
    def transcribe_audio(self, audio_path: str) -> Dict:
        """
        Transcribe audio using Google Cloud Speech-to-Text.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Dictionary with transcript, confidence, and word details
        """
        logger.info("Starting transcription")
        
        # Read audio file
        with open(audio_path, 'rb') as audio_file:
            content = audio_file.read()
        
        # Configure recognition
        config = speech_v1.RecognitionConfig(
            encoding=speech_v1.RecognitionConfig.AudioEncoding.ENCODING_UNSPECIFIED,
            sample_rate_hertz=16000,
            language_code="en-US",
            enable_word_confidence=True,
            enable_word_time_offsets=True,
            enable_automatic_punctuation=True,
        )
        
        audio = speech_v1.RecognitionAudio(content=content)
        
        # Perform recognition
        response = self.speech_client.recognize(config=config, audio=audio)
        
        if not response.results:
            logger.warning("No transcription results returned")
            return {
                'transcript': '',
                'confidence': 0.0,
                'words': []
            }
        
        # Extract results
        result = response.results[0]
        transcript = result.alternatives[0].transcript
        confidence = result.alternatives[0].confidence
        
        # Extract word-level information
        words = []
        for word_info in result.alternatives[0].words:
            words.append({
                'word': word_info.word,
                'confidence': word_info.confidence,
                'start_time': word_info.start_time.total_seconds(),
                'end_time': word_info.end_time.total_seconds()
            })
        
        logger.info(f"Transcription complete: {len(transcript)} characters, confidence: {confidence:.2f}")
        
        return {
            'transcript': transcript,
            'confidence': confidence,
            'words': words
        }
    
    def calculate_composite_confidence(self, api_confidence: float, snr: float, words: List[Dict]) -> float:
        """
        Calculate composite confidence score from multiple factors.
        
        Args:
            api_confidence: Confidence from Speech-to-Text API
            snr: Signal-to-Noise Ratio in dB
            words: List of word-level confidence scores
            
        Returns:
            Composite confidence score (0-1)
        """
        # Normalize SNR to 0-1 scale (assuming 0-60 dB range)
        snr_normalized = min(max(snr / 60.0, 0.0), 1.0)
        
        # Calculate average word confidence
        if words:
            avg_word_confidence = np.mean([w['confidence'] for w in words])
        else:
            avg_word_confidence = 0.0
        
        # Weighted combination
        composite = (
            0.5 * api_confidence +
            0.3 * snr_normalized +
            0.2 * avg_word_confidence
        )
        
        logger.info(f"Composite confidence: {composite:.3f} (API: {api_confidence:.3f}, SNR: {snr_normalized:.3f}, Words: {avg_word_confidence:.3f})")
        return composite
    
    def detect_pii(self, text: str) -> List[Dict]:
        """
        Detect Personally Identifiable Information in text.
        
        Args:
            text: Input text to analyze
            
        Returns:
            List of PII detections with type and position
        """
        pii_detections = []
        
        # Credit card numbers (Luhn algorithm check)
        cc_pattern = r'\b(?:\d[ -]?){13,19}\b'
        for match in re.finditer(cc_pattern, text):
            digits = re.sub(r'[^\d]', '', match.group())
            if self._luhn_check(digits) and len(digits) >= 13:
                pii_detections.append({
                    'type': 'credit_card',
                    'text': match.group(),
                    'start': match.start(),
                    'end': match.end()
                })
        
        # Phone numbers
        phone_pattern = r'\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b'
        for match in re.finditer(phone_pattern, text):
            pii_detections.append({
                'type': 'phone',
                'text': match.group(),
                'start': match.start(),
                'end': match.end()
            })
        
        # Email addresses
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        for match in re.finditer(email_pattern, text):
            pii_detections.append({
                'type': 'email',
                'text': match.group(),
                'start': match.start(),
                'end': match.end()
            })
        
        # Names using spaCy NER
        doc = self.nlp(text)
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                pii_detections.append({
                    'type': 'name',
                    'text': ent.text,
                    'start': ent.start_char,
                    'end': ent.end_char
                })
        
        # Dates
        date_pattern = r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b'
        for match in re.finditer(date_pattern, text):
            pii_detections.append({
                'type': 'date',
                'text': match.group(),
                'start': match.start(),
                'end': match.end()
            })
        
        logger.info(f"Detected {len(pii_detections)} PII entities")
        return pii_detections
    
    def _luhn_check(self, card_number: str) -> bool:
        """Check if a credit card number passes Luhn algorithm."""
        def luhn_sum(n):
            return sum(int(d) if i % 2 == 0 else sum(divmod(int(d) * 2, 10))
                      for i, d in enumerate(reversed(n)))
        return luhn_sum(card_number) % 10 == 0
    
    def redact_pii(self, text: str, pii_detections: List[Dict]) -> str:
        """
        Redact PII from text.
        
        Args:
            text: Original text
            pii_detections: List of PII detections
            
        Returns:
            Text with PII redacted
        """
        # Sort by position (reverse order to maintain indices)
        pii_detections.sort(key=lambda x: x['start'], reverse=True)
        
        redacted_text = text
        for pii in pii_detections:
            redaction = f"[{pii['type'].upper()}_REDACTED]"
            redacted_text = redacted_text[:pii['start']] + redaction + redacted_text[pii['end']:]
            logger.info(f"Redacted {pii['type']}: {pii['text']}")
        
        return redacted_text
    
    def summarize_text(self, text: str) -> str:
        """
        Generate a summary of the transcript.
        
        Args:
            text: Input text to summarize
            
        Returns:
            Summary text
        """
        logger.info("Generating summary")
        
        # Simple extractive summarization (can be enhanced with Google Cloud Natural Language API)
        doc = self.nlp(text)
        sentences = [sent.text for sent in doc.sents]
        
        # Simple approach: take first 2-3 sentences or create a brief summary
        if len(sentences) <= 3:
            summary = text
        else:
            # Take first sentence and key sentences
            summary = sentences[0]
            if len(sentences) > 1:
                summary += " " + sentences[-1]  # Add last sentence
        
        # Ensure summary is reasonable length
        if len(summary) > 200:
            summary = summary[:200] + "..."
        
        logger.info(f"Summary generated: {len(summary)} characters")
        return summary
    
    def text_to_speech(self, text: str, output_path: str):
        """
        Convert text to speech using Google Cloud Text-to-Speech.
        
        Args:
            text: Text to convert
            output_path: Path to save audio file
        """
        logger.info(f"Converting text to speech: {len(text)} characters")
        
        # Configure synthesis
        synthesis_input = texttospeech_v1.SynthesisInput(text=text)
        voice = texttospeech_v1.VoiceSelectionParams(
            language_code="en-US",
            ssml_gender=texttospeech_v1.SsmlVoiceGender.NEUTRAL,
        )
        audio_config = texttospeech_v1.AudioConfig(
            audio_encoding=texttospeech_v1.AudioEncoding.MP3
        )
        
        # Perform synthesis
        response = self.tts_client.synthesize_speech(
            input=synthesis_input,
            voice=voice,
            audio_config=audio_config
        )
        
        # Save audio
        with open(output_path, "wb") as out:
            out.write(response.audio_content)
        
        logger.info(f"Audio saved to {output_path}")
    
    def process(self, input_audio_path: str) -> Dict:
        """
        Run the complete pipeline.
        
        Args:
            input_audio_path: Path to input audio file
            
        Returns:
            Dictionary with all processing results
        """
        logger.info("=" * 60)
        logger.info("Starting audio pipeline processing")
        logger.info("=" * 60)
        
        start_time = datetime.now()
        
        # Step 1: Load and analyze audio
        audio_data, sample_rate = self.load_audio(input_audio_path)
        snr = self.calculate_snr(audio_data)
        
        # Step 2: Transcribe
        transcription_result = self.transcribe_audio(input_audio_path)
        transcript = transcription_result['transcript']
        api_confidence = transcription_result['confidence']
        words = transcription_result['words']
        
        # Step 3: Calculate composite confidence
        composite_confidence = self.calculate_composite_confidence(
            api_confidence, snr, words
        )
        
        # Step 4: Detect and redact PII
        pii_detections = self.detect_pii(transcript)
        redacted_transcript = self.redact_pii(transcript, pii_detections)
        
        # Step 5: Generate summary
        summary = self.summarize_text(redacted_transcript)
        
        # Step 6: Convert summary to speech
        self.text_to_speech(summary, "output_summary.mp3")
        
        # Step 7: Save outputs
        with open("output_transcript.txt", "w", encoding="utf-8") as f:
            f.write(redacted_transcript)
        
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        
        # Compile results
        results = {
            'input_file': input_audio_path,
            'processing_time_seconds': processing_time,
            'transcript': transcript,
            'redacted_transcript': redacted_transcript,
            'summary': summary,
            'api_confidence': api_confidence,
            'composite_confidence': composite_confidence,
            'snr_db': snr,
            'pii_detections': pii_detections,
            'word_count': len(words),
            'timestamp': start_time.isoformat()
        }
        
        logger.info("=" * 60)
        logger.info("Pipeline processing complete")
        logger.info(f"Processing time: {processing_time:.2f} seconds")
        logger.info("=" * 60)
        
        return results


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python audio_pipeline.py <audio_file>")
        sys.exit(1)
    
    audio_file = sys.argv[1]
    
    if not os.path.exists(audio_file):
        logger.error(f"Audio file not found: {audio_file}")
        sys.exit(1)
    
    # Initialize and run pipeline
    pipeline = AudioPipeline()
    results = pipeline.process(audio_file)
    
    # Log final summary
    logger.info("\n" + "=" * 60)
    logger.info("FINAL RESULTS SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Input: {results['input_file']}")
    logger.info(f"Transcript length: {len(results['transcript'])} characters")
    logger.info(f"Redacted transcript length: {len(results['redacted_transcript'])} characters")
    logger.info(f"Summary length: {len(results['summary'])} characters")
    logger.info(f"API Confidence: {results['api_confidence']:.3f}")
    logger.info(f"Composite Confidence: {results['composite_confidence']:.3f}")
    logger.info(f"SNR: {results['snr_db']:.2f} dB")
    logger.info(f"PII Detections: {len(results['pii_detections'])}")
    logger.info(f"Processing time: {results['processing_time_seconds']:.2f} seconds")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()

