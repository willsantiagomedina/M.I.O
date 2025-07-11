#!/usr/bin/env python3
"""
Test script for enhanced wake-word detection with fuzzy matching
"""

import difflib
import string

def normalize_transcript(text: str) -> str:
    """Normalize transcript by converting to lowercase and stripping punctuation."""
    if not text:
        return ""
    # Convert to lowercase and remove punctuation
    normalized = text.lower().translate(str.maketrans('', '', string.punctuation))
    # Remove extra whitespace
    normalized = ' '.join(normalized.split())
    return normalized

def test_wake_word_detection():
    """Test the enhanced wake-word detection logic."""
    
    # Enhanced wake word list with expanded variations
    wake_words = [
        "mio", "meo", "neo", "wakey wakey", "m.i.o.", "hey mio", "wake up"
    ]
    
    # Test cases with various speech recognition errors
    test_cases = [
        # Perfect matches
        "mio",
        "Mio",
        "MIO",
        "m.i.o.",
        "M.I.O.",
        "wakey wakey",
        "WAKEY WAKEY",
        "hey mio",
        "Hey Mio!",
        "wake up",
        "Wake up!",
        "neo",
        "Neo",
        "meo",
        "MEO",
        
        # With noise/extra words
        "okay mio",
        "hello mio there",
        "wakey wakey everyone",
        "please wake up now",
        
        # Speech recognition errors requiring fuzzy matching
        "meio",  # Should match "mio" with fuzzy
        "mjo",   # Should match "mio" with fuzzy
        "mii",   # Should match "mio" with fuzzy (close)
        "neo",   # Exact match
        "nea",   # Should match "neo" with fuzzy
        "waky waky",  # Should match "wakey wakey" with fuzzy
        "wakie wakie", # Should match "wakey wakey" with fuzzy
        "hay mio",     # Should match "hey mio" with fuzzy
        "wake ap",     # Should match "wake up" with fuzzy
        
        # Should NOT match
        "hello there",
        "computer",
        "assistant", 
        "jarvis",
        "alexa",
        "siri",
        "google",
        "mi",  # Too short/different
        "oh",  # Too short
    ]
    
    print("Testing enhanced wake-word detection with fuzzy matching...")
    print("=" * 60)
    
    for test_text in test_cases:
        print(f"\nTesting: '{test_text}'")
        
        # Normalize transcript for better matching
        normalized_text = normalize_transcript(test_text)
        print(f"Normalized: '{normalized_text}'")
        
        wake_word_found = False
        matched_word = None
        match_type = None
        
        # Check for exact matches first (after normalization)
        for wake in wake_words:
            normalized_wake = normalize_transcript(wake)
            if normalized_wake in normalized_text:
                wake_word_found = True
                matched_word = wake
                match_type = "exact"
                break
        
        # Use fuzzy matching if no exact match found
        if not wake_word_found:
            # Split normalized text into words for individual word matching
            text_words = normalized_text.split()
            
            for wake in wake_words:
                if wake_word_found:
                    break
                    
                normalized_wake = normalize_transcript(wake)
                wake_words_split = normalized_wake.split()
                
                # Check if any word in the transcript closely matches any wake word
                for text_word in text_words:
                    for wake_word in wake_words_split:
                        # Use difflib for fuzzy matching
                        matches = difflib.get_close_matches(
                            text_word, [wake_word], n=1, cutoff=0.8
                        )
                        if matches:
                            wake_word_found = True
                            matched_word = wake
                            match_type = f"fuzzy ('{text_word}' -> '{wake_word}')"
                            break
                    if wake_word_found:
                        break
                
                # Also check the full phrase for multi-word wake words
                if not wake_word_found and len(wake_words_split) > 1:
                    matches = difflib.get_close_matches(
                        normalized_text, [normalized_wake], n=1, cutoff=0.8
                    )
                    if matches:
                        wake_word_found = True
                        matched_word = wake
                        match_type = "fuzzy phrase"
                        break
        
        if wake_word_found:
            print(f"✅ WAKE WORD DETECTED: '{matched_word}' ({match_type})")
        else:
            print("❌ No wake word detected")

if __name__ == "__main__":
    test_wake_word_detection()
