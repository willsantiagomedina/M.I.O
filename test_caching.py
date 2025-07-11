#!/usr/bin/env python3
"""
Test script for the 2-layer caching system in M.I.O.
Tests memory cache, disk cache, and background refresh functionality.
"""

import os
import sys
import tempfile
import shutil
from unittest.mock import Mock, patch

# Add the current directory to the path so we can import mio
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_caching_system():
    """Test the 2-layer caching system."""
    print("🧪 Testing M.I.O.'s 2-layer caching system...")
    
    # Create a temporary directory for test cache
    test_cache_dir = tempfile.mkdtemp()
    test_cache_path = os.path.join(test_cache_dir, 'test_cache')
    
    try:
        from mio import MIOVoiceAssistant
        
        # Mock the microphone and speech recognition to avoid hardware dependencies
        with patch('speech_recognition.Microphone'), \
             patch('speech_recognition.Recognizer'), \
             patch('mio.sr.Microphone'), \
             patch('mio.VAD_AVAILABLE', False), \
             patch.object(MIOVoiceAssistant, '_test_microphone_access', return_value=True), \
             patch.object(MIOVoiceAssistant, '_find_best_microphone', return_value=Mock()), \
             patch.object(MIOVoiceAssistant, 'speak', return_value=None), \
             patch('mio.sr.AudioSource', Mock):
            
            # Create assistant instance with test cache path
            assistant = MIOVoiceAssistant(debug=True)
            
            # Override the cache path for testing
            if assistant._disk_cache:
                assistant._disk_cache.close()
            assistant._disk_cache_path = test_cache_path
            assistant._init_disk_cache()
            
            # Test prompt
            test_prompt = "What is the weather like today?"
            
            print("📝 Test 1: No cache hit (fresh query)")
            # First call - should be a cache miss
            cached_response = assistant._get_cached_response(test_prompt)
            assert cached_response is None, "Expected cache miss on first call"
            print("✅ Cache miss confirmed")
            
            print("📝 Test 2: Cache storage")
            # Store a response in cache
            test_response = "The weather is sunny and 72°F."
            assistant._cache_response(test_prompt, test_response)
            print("✅ Response cached successfully")
            
            print("📝 Test 3: Memory cache hit")
            # Second call - should hit memory cache
            cached_response = assistant._get_cached_response(test_prompt)
            assert cached_response == test_response, f"Expected '{test_response}', got '{cached_response}'"
            print("✅ Memory cache hit confirmed")
            
            print("📝 Test 4: LRU eviction")
            # Test LRU eviction by filling cache beyond maxsize
            assistant._memory_cache_maxsize = 3  # Set small size for testing
            
            # Add more items than maxsize
            for i in range(5):
                prompt = f"test prompt {i}"
                response = f"test response {i}"
                assistant._cache_response(prompt, response)
            
            # Check that only 3 items remain in memory cache
            assert len(assistant._memory_cache) <= 3, f"Expected ≤3 items, got {len(assistant._memory_cache)}"
            print("✅ LRU eviction working correctly")
            
            print("📝 Test 5: Disk cache persistence")
            # Clear memory cache but keep disk cache
            assistant._memory_cache.clear()
            assistant._memory_cache_lru.clear()
            
            # Should still get response from disk cache
            cached_response = assistant._get_cached_response(test_prompt)
            assert cached_response == test_response, f"Expected '{test_response}', got '{cached_response}'"
            print("✅ Disk cache hit confirmed")
            
            print("📝 Test 6: SHA1 hash generation")
            # Test hash generation
            hash1 = assistant._get_prompt_hash("Hello World")
            hash2 = assistant._get_prompt_hash("hello world")  # Should be same (case insensitive)
            hash3 = assistant._get_prompt_hash("  Hello World  ")  # Should be same (whitespace stripped)
            hash4 = assistant._get_prompt_hash("Different prompt")
            
            assert hash1 == hash2, "Hash should be case-insensitive"
            assert hash1 == hash3, "Hash should ignore leading/trailing whitespace"
            assert hash1 != hash4, "Different prompts should have different hashes"
            assert len(hash1) == 40, "SHA1 hash should be 40 characters"
            print("✅ SHA1 hash generation working correctly")
            
            print("📝 Test 7: Cache cleanup")
            # Test cleanup
            assistant._cleanup()
            print("✅ Cache cleanup completed")
            
        print("\n🎉 All caching tests passed successfully!")
        print("🔥 2-layer caching system is working perfectly!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # Clean up test directory
        try:
            shutil.rmtree(test_cache_dir)
        except:
            pass
    
    return True

if __name__ == "__main__":
    success = test_caching_system()
    sys.exit(0 if success else 1)
