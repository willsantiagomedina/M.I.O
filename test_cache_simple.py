#!/usr/bin/env python3
"""
Simple test script for the 2-layer caching system methods in M.I.O.
Tests the core caching functionality without full assistant initialization.
"""

import os
import sys
import tempfile
import shutil
import hashlib
import shelve
from concurrent.futures import ThreadPoolExecutor

def test_cache_methods():
    """Test the caching methods directly."""
    print("🧪 Testing M.I.O.'s 2-layer caching methods...")
    
    # Create a test class with just the caching methods
    class CacheTest:
        def __init__(self):
            import os
            import tempfile
            self._memory_cache = {}
            self._memory_cache_maxsize = 200
            self._memory_cache_lru = []
            self._disk_cache_path = os.path.join(tempfile.mkdtemp(), '.mio_cache')
            self._disk_cache = None
            self._background_refresh_active = False
            self.executor = ThreadPoolExecutor(max_workers=4)
            self._init_disk_cache()
        
        def _init_disk_cache(self):
            """Initialize the disk cache using shelve."""
            try:
                self._disk_cache = shelve.open(self._disk_cache_path, writeback=True)
                print(f"💾 Disk cache initialized: {self._disk_cache_path}")
            except Exception as e:
                print(f"⚠️ Failed to initialize disk cache: {e}")
                self._disk_cache = None
        
        def _get_prompt_hash(self, prompt: str) -> str:
            """Generate SHA1 hash of the prompt for caching."""
            return hashlib.sha1(prompt.strip().lower().encode('utf-8')).hexdigest()
        
        def _update_lru_cache(self, key: str):
            """Update LRU order for memory cache."""
            if key in self._memory_cache_lru:
                self._memory_cache_lru.remove(key)
            self._memory_cache_lru.append(key)
            
            # Evict oldest items if cache is full
            while len(self._memory_cache_lru) > self._memory_cache_maxsize:
                oldest_key = self._memory_cache_lru.pop(0)
                if oldest_key in self._memory_cache:
                    del self._memory_cache[oldest_key]
        
        def _get_cached_response(self, prompt: str):
            """Get cached response using 2-layer caching system."""
            prompt_hash = self._get_prompt_hash(prompt)
            
            # Layer 1: Check memory cache first
            if prompt_hash in self._memory_cache:
                self._update_lru_cache(prompt_hash)
                print("⚡ MEMORY CACHE HIT: Using in-memory cached response")
                return self._memory_cache[prompt_hash]
            
            # Layer 2: Check disk cache
            if self._disk_cache is not None and prompt_hash in self._disk_cache:
                response = self._disk_cache[prompt_hash]
                # Add to memory cache for faster future access
                self._memory_cache[prompt_hash] = response
                self._update_lru_cache(prompt_hash)
                print("💾 DISK CACHE HIT: Using disk cached response")
                return response
            
            return None
        
        def _cache_response(self, prompt: str, response: str):
            """Cache response in both memory and disk cache."""
            prompt_hash = self._get_prompt_hash(prompt)
            
            # Store in memory cache
            self._memory_cache[prompt_hash] = response
            self._update_lru_cache(prompt_hash)
            
            # Store in disk cache
            if self._disk_cache is not None:
                try:
                    self._disk_cache[prompt_hash] = response
                    self._disk_cache.sync()  # Force write to disk
                except Exception as e:
                    print(f"⚠️ Failed to write to disk cache: {e}")
        
        def cleanup(self):
            """Clean up resources."""
            if self._disk_cache:
                self._disk_cache.close()
    
    # Run tests
    cache = CacheTest()
    
    try:
        print("📝 Test 1: No cache hit (fresh query)")
        test_prompt = "What is the weather like today?"
        cached_response = cache._get_cached_response(test_prompt)
        assert cached_response is None, "Expected cache miss on first call"
        print("✅ Cache miss confirmed")
        
        print("📝 Test 2: Cache storage")
        test_response = "The weather is sunny and 72°F."
        cache._cache_response(test_prompt, test_response)
        print("✅ Response cached successfully")
        
        print("📝 Test 3: Memory cache hit")
        cached_response = cache._get_cached_response(test_prompt)
        assert cached_response == test_response, f"Expected '{test_response}', got '{cached_response}'"
        print("✅ Memory cache hit confirmed")
        
        print("📝 Test 4: LRU eviction")
        original_maxsize = cache._memory_cache_maxsize
        cache._memory_cache_maxsize = 3
        
        # Save the original test prompt first
        original_test_hash = cache._get_prompt_hash(test_prompt)
        
        for i in range(5):
            prompt = f"test prompt {i}"
            response = f"test response {i}"
            cache._cache_response(prompt, response)
        
        assert len(cache._memory_cache) <= 3, f"Expected ≤3 items, got {len(cache._memory_cache)}"
        print("✅ LRU eviction working correctly")
        
        # Restore original maxsize
        cache._memory_cache_maxsize = original_maxsize
        
        print("📝 Test 5: Disk cache persistence")
        # Verify original test prompt is still in disk cache even if evicted from memory
        if original_test_hash not in cache._memory_cache:
            print("   (Original prompt was evicted from memory - testing disk cache)")
        
        # Debug: Check what's in disk cache
        print(f"   Debug: Disk cache object: {cache._disk_cache}")
        print(f"   Debug: Disk cache is None: {cache._disk_cache is None}")
        print(f"   Debug: Disk cache bool: {bool(cache._disk_cache)}")
        if cache._disk_cache is not None:
            print(f"   Debug: Disk cache keys: {list(cache._disk_cache.keys())}")
            print(f"   Debug: Hash in disk cache: {original_test_hash in cache._disk_cache}")
        else:
            print("   Debug: Disk cache is None - reinitializing...")
            cache._init_disk_cache()
        print(f"   Debug: Looking for hash: {original_test_hash}")
        
        cache._memory_cache.clear()
        cache._memory_cache_lru.clear()
        
        cached_response = cache._get_cached_response(test_prompt)
        assert cached_response == test_response, f"Expected '{test_response}', got '{cached_response}'"
        print("✅ Disk cache hit confirmed")
        
        print("📝 Test 6: SHA1 hash generation")
        hash1 = cache._get_prompt_hash("Hello World")
        hash2 = cache._get_prompt_hash("hello world")
        hash3 = cache._get_prompt_hash("  Hello World  ")
        hash4 = cache._get_prompt_hash("Different prompt")
        
        assert hash1 == hash2, "Hash should be case-insensitive"
        assert hash1 == hash3, "Hash should ignore leading/trailing whitespace"
        assert hash1 != hash4, "Different prompts should have different hashes"
        assert len(hash1) == 40, "SHA1 hash should be 40 characters"
        print("✅ SHA1 hash generation working correctly")
        
        print("📝 Test 7: Cache file persistence")
        # Create a new cache instance with same path
        cache2 = CacheTest()
        cache2._disk_cache_path = cache._disk_cache_path
        cache2._init_disk_cache()
        
        # Should find the cached response
        cached_response = cache2._get_cached_response(test_prompt)
        assert cached_response == test_response, f"Expected '{test_response}', got '{cached_response}'"
        print("✅ Cache persistence across instances confirmed")
        
        cache2.cleanup()
        
        print("\n🎉 All caching tests passed successfully!")
        print("🔥 2-layer caching system is working perfectly!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        cache.cleanup()
        # Clean up test files
        try:
            import os
            cache_dir = os.path.dirname(cache._disk_cache_path)
            shutil.rmtree(cache_dir)
        except:
            pass

if __name__ == "__main__":
    success = test_cache_methods()
    sys.exit(0 if success else 1)
