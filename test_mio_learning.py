#!/usr/bin/env python3
"""
Test M.I.O.'s Learning System
"""

import json
import os
import sys

def simulate_learning_interactions():
    """Simulate some learning interactions for testing"""
    
    # Create some sample learning data
    wake_word_stats = {
        "mio": 15,
        "wakey wakey": 3,
        "M.I.O.": 8,
        "hey mio": 12,
        "wake up": 2,
        "meo": 7,
        "meho": 1,
        "miyo": 4,
        "mee-oh": 2,
        "mee yo": 1,
        "meyo": 3
    }
    
    emotional_tendencies = {
        "sarcasm_level": 0.75,
        "patience_level": 0.6,
        "formality_level": 0.4,
        "user_interaction_count": 47,
        "preferred_response_types": {
            "general_query": 25,
            "weather": 8,
            "system_info": 7,
            "app_launch": 5,
            "web_search": 2
        }
    }
    
    # Save the data
    with open("wake_word_stats.json", "w") as f:
        json.dump(wake_word_stats, f, indent=2)
    
    with open("emotional_tendencies.json", "w") as f:
        json.dump(emotional_tendencies, f, indent=2)
    
    print("✅ Created sample learning data")
    print("📊 Wake word usage:")
    for word, count in sorted(wake_word_stats.items(), key=lambda x: x[1], reverse=True):
        print(f"   {word}: {count} times")
    
    print(f"\n🎭 Emotional tendencies:")
    print(f"   Sarcasm level: {emotional_tendencies['sarcasm_level']*100:.0f}%")
    print(f"   Formality level: {emotional_tendencies['formality_level']*100:.0f}%")
    print(f"   Total interactions: {emotional_tendencies['user_interaction_count']}")

def view_learning_data():
    """View current learning data"""
    print("🔍 Current Learning Data:")
    
    try:
        with open("wake_word_stats.json", "r") as f:
            wake_data = json.load(f)
        print("\n📊 Wake Word Statistics:")
        for word, count in sorted(wake_data.items(), key=lambda x: x[1], reverse=True):
            print(f"   {word}: {count} times")
    except FileNotFoundError:
        print("❌ No wake word statistics found")
    
    try:
        with open("emotional_tendencies.json", "r") as f:
            emotion_data = json.load(f)
        print("\n🎭 Emotional Tendencies:")
        print(f"   Sarcasm: {emotion_data['sarcasm_level']*100:.0f}%")
        print(f"   Formality: {emotion_data['formality_level']*100:.0f}%")
        print(f"   Interactions: {emotion_data['user_interaction_count']}")
    except FileNotFoundError:
        print("❌ No emotional tendency data found")

def clear_learning_data():
    """Clear all learning data"""
    files_to_remove = ["wake_word_stats.json", "emotional_tendencies.json"]
    
    for file_name in files_to_remove:
        if os.path.exists(file_name):
            os.remove(file_name)
            print(f"🗑️ Removed {file_name}")
        else:
            print(f"⚠️ {file_name} not found")

def main():
    """Main test function"""
    print("🧪 M.I.O. Learning System Test")
    print("=" * 50)
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "simulate":
            simulate_learning_interactions()
        elif command == "view":
            view_learning_data()
        elif command == "clear":
            clear_learning_data()
        else:
            print("❌ Unknown command. Use: simulate, view, or clear")
    else:
        print("Usage:")
        print("  python3 test_mio_learning.py simulate  # Create sample data")
        print("  python3 test_mio_learning.py view      # View current data")
        print("  python3 test_mio_learning.py clear     # Clear all data")

if __name__ == "__main__":
    main()
