#!/bin/bash
# Ollama M4 Performance Optimization Script
export OLLAMA_NUM_PARALLEL=4
export OLLAMA_MAX_LOADED_MODELS=2  
export OLLAMA_FLASH_ATTENTION=1
export OLLAMA_KV_CACHE_TYPE=f16
export OLLAMA_NUMA=0

echo "🚀 Ollama optimized for Apple M4!"
echo "⚡ Parallel requests: 4"
echo "💾 Max loaded models: 2" 
echo "🔥 Flash attention: Enabled"
echo "💨 KV cache: f16 (faster)"

# Start Ollama with optimizations
ollama serve
