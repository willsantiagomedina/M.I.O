#!/usr/bin/env python3
"""
Automated Wake-Word Engine Sensitivity Tuning for Porcupine/Snowboy
This script evaluates wake-word detection performance across different sensitivity levels.
Goal: ≥95% recall, ≤2% false positives
"""

import difflib
import string
import numpy as np
import json
import time
from typing import List, Tuple, Dict

# Define test utterances - split into expected wake words and non-wake words
positive_test_cases = [
    # Perfect matches
    "mio", "Mio", "MIO", "m.i.o.", "M.I.O.", 
    "wakey wakey", "WAKEY WAKEY", "hey mio", "Hey Mio!", 
    "wake up", "Wake up!", "neo", "Neo", "meo", "MEO",
    
    # With context (should still be detected)
    "okay mio", "hello mio there", "wakey wakey everyone", "please wake up now",
    
    # Speech recognition errors requiring fuzzy matching
    "meio", "mjo", "mii", "nea", "waky waky", "wakie wakie", "hay mio", "wake ap"
]

negative_test_cases = [
    # Should NOT match - common false positives
    "hello there", "computer", "assistant", "jarvis", "alexa", "siri", "google", 
    "mi", "oh", "hello", "yes", "no", "okay", "thanks", "please", "excuse me",
    "what time is it", "how are you", "good morning", "good night", "see you later",
    "play music", "turn on lights", "set timer", "remind me", "what's the weather"
]

# Sensitivity range for testing
sensitivity_values = np.linspace(0.4, 0.7, 7)

# Core wake words for detection
wake_words = [
    "mio", "meo", "neo", "wakey wakey", "m.i.o.", "hey mio", "wake up"
]

def normalize_transcript(text: str) -> str:
    """Normalize transcript by converting to lowercase and stripping punctuation."""
    if not text:
        return ""
    normalized = text.lower().translate(str.maketrans('', '', string.punctuation))
    normalized = ' '.join(normalized.split())
    return normalized

def detect_wake_word_with_sensitivity(text: str, sensitivity: float) -> Tuple[bool, str, str]:
    """Detect wake word using configurable sensitivity (fuzzy matching threshold)."""
    normalized_text = normalize_transcript(text)
    
    # First check exact matches
    for wake in wake_words:
        normalized_wake = normalize_transcript(wake)
        if normalized_wake in normalized_text:
            return True, wake, "exact"
    
    # Use fuzzy matching based on sensitivity
    text_words = normalized_text.split()
    
    for wake in wake_words:
        normalized_wake = normalize_transcript(wake)
        wake_words_split = normalized_wake.split()
        
        # Check if any word in the transcript closely matches any wake word
        for text_word in text_words:
            for wake_word in wake_words_split:
                # Use sensitivity as cutoff for fuzzy matching
                matches = difflib.get_close_matches(
                    text_word, [wake_word], n=1, cutoff=sensitivity
                )
                if matches:
                    return True, wake, f"fuzzy ({text_word} -> {wake_word})"
        
        # Also check the full phrase for multi-word wake words
        if len(wake_words_split) > 1:
            matches = difflib.get_close_matches(
                normalized_text, [normalized_wake], n=1, cutoff=sensitivity
            )
            if matches:
                return True, wake, "fuzzy_phrase"
    
    return False, "", ""

def evaluate_sensitivity(sensitivity: float, num_iterations: int = 100) -> Dict:
    """Evaluate wake word detection at given sensitivity level."""
    total_positives = len(positive_test_cases)
    total_negatives = len(negative_test_cases)
    
    true_positives = 0
    false_negatives = 0
    true_negatives = 0
    false_positives = 0
    
    # Test positive cases (should be detected)
    for test_text in positive_test_cases:
        detected, matched_word, match_type = detect_wake_word_with_sensitivity(test_text, sensitivity)
        if detected:
            true_positives += 1
        else:
            false_negatives += 1
    
    # Test negative cases (should NOT be detected)
    for test_text in negative_test_cases:
        detected, matched_word, match_type = detect_wake_word_with_sensitivity(test_text, sensitivity)
        if not detected:
            true_negatives += 1
        else:
            false_positives += 1
    
    # Calculate metrics
    recall = (true_positives / total_positives) * 100 if total_positives > 0 else 0
    precision = (true_positives / (true_positives + false_positives)) * 100 if (true_positives + false_positives) > 0 else 0
    false_positive_rate = (false_positives / total_negatives) * 100 if total_negatives > 0 else 0
    
    return {
        "sensitivity": sensitivity,
        "true_positives": true_positives,
        "false_negatives": false_negatives,
        "true_negatives": true_negatives,
        "false_positives": false_positives,
        "recall": recall,
        "precision": precision,
        "false_positive_rate": false_positive_rate,
        "total_positive_tests": total_positives,
        "total_negative_tests": total_negatives
    }

def run_sensitivity_evaluation():
    """Run comprehensive sensitivity evaluation."""
    print("🎯 Wake-Word Engine Sensitivity Evaluation")
    print("=" * 60)
    print(f"Target: ≥95% recall, ≤2% false positives")
    print(f"Positive test cases: {len(positive_test_cases)}")
    print(f"Negative test cases: {len(negative_test_cases)}")
    print("=" * 60)
    
    results = []
    best_sensitivity = None
    best_score = 0
    
    for sensitivity in sensitivity_values:
        result = evaluate_sensitivity(sensitivity)
        results.append(result)
        
        # Print results
        print(f"Sensitivity: {sensitivity:.2f}")
        print(f"  Recall: {result['recall']:.1f}% ({result['true_positives']}/{result['total_positive_tests']})")
        print(f"  False Positive Rate: {result['false_positive_rate']:.1f}% ({result['false_positives']}/{result['total_negative_tests']})")
        print(f"  Precision: {result['precision']:.1f}%")
        
        # Check if this meets our criteria and is better than previous
        if result['recall'] >= 95.0 and result['false_positive_rate'] <= 2.0:
            score = result['recall'] - result['false_positive_rate']  # Simple scoring
            if score > best_score:
                best_score = score
                best_sensitivity = sensitivity
            print(f"  ✅ MEETS CRITERIA (score: {score:.1f})")
        else:
            print(f"  ❌ Does not meet criteria")
        print()
    
    print("=" * 60)
    if best_sensitivity is not None:
        print(f"🏆 OPTIMAL SENSITIVITY: {best_sensitivity:.2f}")
        optimal_result = next(r for r in results if r['sensitivity'] == best_sensitivity)
        print(f"   Recall: {optimal_result['recall']:.1f}%")
        print(f"   False Positive Rate: {optimal_result['false_positive_rate']:.1f}%")
        print(f"   Precision: {optimal_result['precision']:.1f}%")
    else:
        print("❌ No sensitivity level met the criteria (≥95% recall, ≤2% false positives)")
        print("   Consider:")
        print("   - Adding more training data")
        print("   - Expanding wake word variations")
        print("   - Adjusting normalization logic")
        
        # Find best compromise
        best_compromise = max(results, key=lambda x: x['recall'] - x['false_positive_rate'])
        print(f"   Best compromise: sensitivity {best_compromise['sensitivity']:.2f}")
        print(f"   (Recall: {best_compromise['recall']:.1f}%, FP Rate: {best_compromise['false_positive_rate']:.1f}%)")
    
    # Save detailed results
    with open('wake_word_sensitivity_results.json', 'w') as f:
        json.dump({
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'target_criteria': {'recall': 95.0, 'false_positive_rate': 2.0},
            'best_sensitivity': best_sensitivity,
            'results': results
        }, f, indent=2)
    
    print(f"\n📊 Detailed results saved to 'wake_word_sensitivity_results.json'")
    return best_sensitivity, results

if __name__ == "__main__":
    best_sensitivity, all_results = run_sensitivity_evaluation()
