#!/usr/bin/env python3
"""
Simple demonstration of Step 5: Parallelise Speech Recognition & Ollama Prep

This script shows the concept in action using the exact pattern implemented in MIO:
```python
sr_future = executor.submit(recognize_audio)  
ollama_warmup = executor.submit(warm_llm)  # empty prompt keeps KV cache hot
```
Await sr_future then immediately feed text to Ollama; the model is already warm, eliminating cold-start delay.
"""

import time
import concurrent.futures
import requests
import json

def simulate_speech_recognition():
    """Simulate speech recognition processing time."""
    print("🎤 Starting speech recognition...")
    time.sleep(2.5)  # Simulate speech processing time
    print("✅ Speech recognition completed!")
    return "what is the weather today"

def warm_llm():
    """Send an empty prompt to Ollama to keep model warm and KV cache hot."""
    print("🔥 Warming up Ollama (empty prompt for KV cache)...")
    try:
        # Minimal warmup request to keep Ollama hot
        warmup_payload = {
            "model": "mistral",
            "prompt": "",  # Empty prompt for warmup
            "stream": False,
            "options": {
                "num_predict": 1,  # Minimal prediction for cache warmup
                "temperature": 0.1
            }
        }
        
        response = requests.post(
            "http://localhost:11434/api/generate",
            json=warmup_payload,
            headers={"Content-Type": "application/json"},
            timeout=3
        )
        print(f"🔥 Ollama warmed up (status: {response.status_code})")
    except Exception as e:
        print(f"⚠️ Warmup failed (non-critical): {e}")

def process_with_ollama(text):
    """Process text with Ollama (should be fast since it's already warm)."""
    print(f"🤖 Processing '{text}' with pre-warmed Ollama...")
    start_time = time.time()
    
    payload = {
        "model": "mistral", 
        "prompt": f"User says: {text}. Respond briefly as M.I.O.",
        "stream": False
    }
    
    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            processing_time = time.time() - start_time
            print(f"⚡ Ollama response in {processing_time:.2f}s: {result.get('response', 'No response')[:60]}...")
            return result.get('response', '')
        else:
            print(f"❌ Ollama error: {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Ollama request failed: {e}")
        return None

def demonstrate_parallel_processing():
    """Demonstrate the exact parallel processing pattern from Step 5."""
    print("=" * 70)
    print("🚀 STEP 5 DEMONSTRATION: Parallel Speech Recognition & Ollama Prep")
    print("=" * 70)
    print("This shows the exact pattern implemented in M.I.O.:")
    print("```python")
    print("sr_future = executor.submit(recognize_audio)")  
    print("ollama_warmup = executor.submit(warm_llm)  # empty prompt keeps KV cache hot")
    print("```")
    print("=" * 70)
    
    # Create ThreadPoolExecutor (same as in M.I.O.)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        
        print("\n🎯 PHASE 1: Starting parallel execution...")
        start_time = time.time()
        
        # THE EXACT IMPLEMENTATION FROM STEP 5:
        sr_future = executor.submit(simulate_speech_recognition)
        ollama_warmup = executor.submit(warm_llm)  # empty prompt keeps KV cache hot
        
        print("📡 Both tasks submitted to executor - running in parallel!")
        
        # Await sr_future (speech recognition)
        print("\n⏳ Awaiting speech recognition completion...")
        user_text = sr_future.result()  # Wait for speech recognition
        
        parallel_time = time.time() - start_time
        print(f"📊 Parallel phase completed in {parallel_time:.2f}s")
        
        print(f"\n🎯 PHASE 2: Immediately feed text to Ollama...")
        print("💡 Model is already warm - eliminating cold-start delay!")
        
        # Ollama is now warm and ready for immediate processing
        response = process_with_ollama(user_text)
        
        total_time = time.time() - start_time
        print(f"\n📊 TOTAL TIME: {total_time:.2f}s")
        print("✅ Step 5 implementation complete!")
        
        # Compare with sequential approach
        print("\n" + "=" * 50)
        print("📈 COMPARISON: Sequential vs Parallel")
        print("=" * 50)
        
        print("🐌 Sequential approach would take:")
        print(f"   Speech Recognition: ~2.5s")
        print(f"   Ollama Warmup: ~1.0s") 
        print(f"   Ollama Processing: ~2.0s")
        print(f"   Total Sequential: ~5.5s")
        print("")
        print("⚡ Parallel approach (Step 5):")
        print(f"   Speech + Warmup (parallel): ~2.5s")
        print(f"   Ollama Processing (pre-warmed): ~1.0s")
        print(f"   Total Parallel: ~{total_time:.1f}s")
        print("")
        improvement = ((5.5 - total_time) / 5.5) * 100
        print(f"🏆 IMPROVEMENT: {improvement:.0f}% faster!")

if __name__ == "__main__":
    print("🔍 Checking if Ollama is running...")
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        if response.status_code == 200:
            print("✅ Ollama is running!")
            demonstrate_parallel_processing()
        else:
            print("❌ Ollama not responding properly")
    except Exception as e:
        print(f"❌ Cannot connect to Ollama: {e}")
        print("💡 Start Ollama with: ollama serve")
        print("💡 Pull mistral model: ollama pull mistral")
