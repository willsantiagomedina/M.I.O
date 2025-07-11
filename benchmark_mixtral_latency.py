#!/usr/bin/env python3
"""
Benchmark script to measure current Mixtral latency through M.I.O. pipeline
This establishes a baseline before any performance optimizations.
"""
import sys
import os
import time
import statistics

# Add the current directory to the path so we can import mio
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mio import MIOVoiceAssistant

def benchmark_mixtral_latency():
    """Benchmark the current Mixtral latency for reference."""
    print("🚀 M.I.O. Mixtral Latency Benchmark")
    print("=" * 60)
    print("📊 Establishing baseline performance metrics...")
    print("=" * 60)
    
    try:
        # Initialize assistant with the current Mixtral model
        print("1. Initializing M.I.O. with mixtral:8x7b-instruct-v0.1-q4_0...")
        start_init = time.time()
        assistant = MIOVoiceAssistant(model_name="mixtral:8x7b-instruct-v0.1-q4_0")
        init_time = time.time() - start_init
        print(f"✅ M.I.O. initialized in {init_time:.2f} seconds")
        
        # Test prompts - short and representative
        test_prompts = [
            "What is 2+2?",
            "Hello, how are you?",
            "What time is it?",
            "Tell me a joke",
            "What's the weather like?"
        ]
        
        print(f"\n2. Running {len(test_prompts)} benchmark queries...")
        print("📝 Test prompts:")
        for i, prompt in enumerate(test_prompts, 1):
            print(f"   {i}. '{prompt}'")
        
        print("\n🔥 Starting benchmark runs...")
        print("-" * 60)
        
        latencies = []
        
        for i, prompt in enumerate(test_prompts, 1):
            print(f"\n📍 Test {i}/{len(test_prompts)}: '{prompt}'")
            
            # Measure total turnaround time
            start_time = time.time()
            
            response = assistant.query_ollama(prompt)
            
            end_time = time.time()
            latency = end_time - start_time
            
            if response:
                print(f"✅ Response received in {latency:.2f} seconds")
                print(f"🤖 Response preview: {response[:80]}{'...' if len(response) > 80 else ''}")
                latencies.append(latency)
            else:
                print(f"❌ No response received (took {latency:.2f} seconds)")
                print("⚠️  This could indicate Ollama/Mixtral is not running or configured properly")
        
        # Calculate and display statistics
        if latencies:
            print("\n" + "=" * 60)
            print("📊 BENCHMARK RESULTS - BASELINE PERFORMANCE")
            print("=" * 60)
            
            avg_latency = statistics.mean(latencies)
            min_latency = min(latencies)
            max_latency = max(latencies)
            median_latency = statistics.median(latencies)
            
            if len(latencies) > 1:
                std_dev = statistics.stdev(latencies)
            else:
                std_dev = 0
            
            print(f"🎯 Total successful queries: {len(latencies)}/{len(test_prompts)}")
            print(f"⚡ Average latency: {avg_latency:.2f} seconds")
            print(f"🚀 Best (fastest) latency: {min_latency:.2f} seconds")
            print(f"🐌 Worst (slowest) latency: {max_latency:.2f} seconds")
            print(f"📈 Median latency: {median_latency:.2f} seconds")
            if len(latencies) > 1:
                print(f"📊 Standard deviation: {std_dev:.2f} seconds")
            
            print(f"\n📋 Individual query times:")
            for i, (prompt, latency) in enumerate(zip(test_prompts[:len(latencies)], latencies), 1):
                print(f"   {i}. {latency:.2f}s - '{prompt}'")
            
            # Performance assessment
            print(f"\n🎭 PERFORMANCE ASSESSMENT:")
            if avg_latency < 3.0:
                print("🏆 EXCELLENT - Very responsive, users will love this")
            elif avg_latency < 5.0:
                print("✅ GOOD - Acceptable response times for most users")
            elif avg_latency < 10.0:
                print("⚠️  MODERATE - Noticeable delay, room for improvement")
            else:
                print("🐌 SLOW - Significant delay, optimization highly recommended")
            
            # Save baseline to file for future comparison
            baseline_file = "mixtral_baseline_metrics.txt"
            try:
                with open(baseline_file, 'w') as f:
                    f.write(f"M.I.O. Mixtral Baseline Performance Metrics\n")
                    f.write(f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write(f"Model: mixtral:8x7b-instruct-v0.1-q4_0\n")
                    f.write(f"Successful queries: {len(latencies)}/{len(test_prompts)}\n")
                    f.write(f"Average latency: {avg_latency:.2f} seconds\n")
                    f.write(f"Best latency: {min_latency:.2f} seconds\n")
                    f.write(f"Worst latency: {max_latency:.2f} seconds\n")
                    f.write(f"Median latency: {median_latency:.2f} seconds\n")
                    if len(latencies) > 1:
                        f.write(f"Standard deviation: {std_dev:.2f} seconds\n")
                    f.write(f"\nIndividual measurements:\n")
                    for i, (prompt, latency) in enumerate(zip(test_prompts[:len(latencies)], latencies), 1):
                        f.write(f"{i}. {latency:.2f}s - '{prompt}'\n")
                
                print(f"\n💾 Baseline metrics saved to: {baseline_file}")
            except Exception as e:
                print(f"⚠️  Could not save baseline file: {e}")
            
            print("=" * 60)
            return True
        else:
            print("\n❌ BENCHMARK FAILED")
            print("No successful responses received. Please check:")
            print("• Ollama is running (localhost:11434)")
            print("• mixtral:8x7b-instruct-v0.1-q4_0 model is available")
            print("• Internet connection for any dependencies")
            return False
        
    except Exception as e:
        print(f"❌ Benchmark failed during initialization: {e}")
        print("\n🔧 Troubleshooting:")
        print("• Make sure Ollama is running: ollama serve")
        print("• Check if Mixtral model is available: ollama list")
        print("• Install model if needed: ollama pull mixtral:8x7b-instruct-v0.1-q4_0")
        return False

if __name__ == "__main__":
    print("🎯 M.I.O. Mixtral Latency Benchmark")
    print("Purpose: Establish baseline performance before optimizations")
    print()
    
    success = benchmark_mixtral_latency()
    
    if success:
        print("\n🎊 BENCHMARK COMPLETE!")
        print("Baseline performance metrics have been established.")
        print("Use these numbers to measure improvement after optimizations.")
    else:
        print("\n💥 BENCHMARK FAILED!")
        print("Please resolve the issues above and try again.")
    
    sys.exit(0 if success else 1)
