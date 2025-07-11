# M.I.O. Audio Pipeline Optimizations (Step 6)

## Overview
Tightened the audio pipeline to achieve <400ms speech recognition turnaround on M4 microphones.

## Changes Implemented

### 1. Decreased Ambient Noise Adjustment Duration
- **Before**: Various durations (0.05s, 0.5s, 2s)
- **After**: Standardized to 0.2s across all audio processing functions
- **Impact**: Faster microphone calibration and setup

**Modified locations:**
- `__init__()` method: microphone calibration
- `_test_microphone_access()`: test calibration
- `listen_for_wake_word()`: wake word detection
- `listen()`: command listening
- `recognize_audio()`: parallel processing

### 2. Set phrase_time_limit to 4 seconds
- **Before**: Various values (2.0s for wake word, None for commands)
- **After**: Standardized to 4 seconds for post-wake word listening
- **Impact**: Consistent timing behavior, prevents excessive long recordings

**Modified locations:**
- `listen_for_wake_word()`: wake word phrase limit
- `listen()`: command phrase limit
- `recognize_audio()`: parallel processing phrase limit

### 3. Added VAD (Voice Activity Detection)
- **New dependency**: webrtcvad library
- **New function**: `_vad_trim_silence()` - removes silence from audio before SR upload
- **New function**: `_vad_enhanced_recognition()` - speech recognition with VAD preprocessing
- **Impact**: Reduced audio data sent to Google Speech API, faster processing

**VAD Configuration:**
- Aggressiveness level: 2 (moderate)
- Frame duration: 30ms
- Sample rate: 16kHz (standard for speech recognition)

### 4. Integration Points
All speech recognition calls now use VAD-enhanced processing:
- Wake word detection
- Command listening
- Parallel speech recognition

## Performance Benefits

### Expected Improvements:
- **Startup time**: Reduced by ~1.8s (from 2s to 0.2s ambient noise adjustment)
- **Wake word detection**: 4s phrase limit prevents excessive recording
- **SR processing**: VAD reduces silence, cutting upload time and processing
- **Target**: <400ms total SR turnaround on M4 microphones

### Fallback Behavior:
- If webrtcvad is not available, system gracefully falls back to standard recognition
- No functionality loss when VAD is unavailable

## Files Modified
1. `mio.py` - Main implementation
2. `test_audio_pipeline.py` - Verification script (new)
3. `AUDIO_PIPELINE_OPTIMIZATIONS.md` - This documentation (new)

## Dependencies Added
- `webrtcvad==2.0.10` - Voice Activity Detection library

## Testing
Run `python3 test_audio_pipeline.py` to verify all optimizations are working correctly.

## Usage
The optimizations are automatically active when running M.I.O. No configuration changes needed.

```bash
python3 mio.py  # Audio pipeline optimizations active by default
```

For debugging, use:
```bash
python3 mio.py --debug  # Shows performance logs
python3 mio.py --profile  # Enables detailed profiling
```
