# M.I.O. Speech Recognition Pipeline Audit

## Overview
Completed comprehensive audit of the speech recognition pipeline in `mio.py`, focusing on the three key functions and their interaction with Google Speech Recognition API.

## Key Functions Analyzed

### 1. `_vad_enhanced_recognition()` (Lines 1004-1110)
**Purpose**: Core speech recognition function with optional WebRTC VAD preprocessing

**Audio Processing Flow**:
1. **AudioData Validation**: Extracts duration, sample rate, and sample width from AudioData object
2. **VAD Processing** (if available):
   - Extracts raw audio bytes from AudioData
   - Applies WebRTC VAD silence trimming via `_vad_trim_silence()`
   - Creates new AudioData object with trimmed audio
3. **Speech Recognition**: Calls `recognizer.recognize_google()` with processed audio

**Call Parameters**:
- `language='en-US'` (fixed parameter)
- `show_all=True` (to get full hypothesis with confidence scores)
- No explicit `timeout` parameter (uses default)
- No `phrase_time_limit` parameter at SR level

**AudioData Format Validation**:
- Duration calculated as: `len(raw_data) / (sample_rate * sample_width)`
- Sample rate and width extracted from AudioData object
- VAD trimming can reduce audio duration significantly

### 2. `listen_for_wake_word()` (Lines 889-974)
**Purpose**: Detect wake words using short audio bursts

**Audio Capture Parameters**:
- `timeout=1.0` seconds (short burst for privacy)
- `phrase_time_limit=4` seconds (maximum phrase duration)
- Ambient noise adjustment: 0.2 seconds

**Recognition Process**:
- Uses `_vad_enhanced_recognition()` for processing
- Flexible wake word matching with normalization
- Supports multiple wake word variants: "mio", "meo", "wakey wakey", etc.

### 3. `listen()` (Lines 976-1035)
**Purpose**: Capture full user commands after wake word detection

**Audio Capture Parameters**:
- `timeout=None` (unlimited - waits indefinitely)
- `phrase_time_limit=4` seconds
- Temporarily adjusts recognizer settings:
  - `pause_threshold=4.0` seconds
  - `non_speaking_duration=4.0` seconds

**Recognition Process**:
- Uses `_vad_enhanced_recognition()` for processing
- Returns lowercase text for command processing
- Restores original recognizer settings after completion

### 4. `recognize_audio()` (Lines 1296-1363)
**Purpose**: Parallel speech recognition for performance optimization

**Features**:
- Identical parameters to `listen()` method
- Designed for concurrent execution with Ollama warmup
- Uses same `_vad_enhanced_recognition()` pipeline

## WebRTC VAD Integration

### `_vad_trim_silence()` (Lines 287-340)
**Configuration**:
- VAD aggressiveness level: 2 (scale 0-3)
- Frame duration: 30ms
- Sample rate: 16kHz (assumed)
- Frame processing: Keeps voiced frames + some context

**Benefits**:
- Reduces audio data size before SR upload
- Can significantly reduce processing time
- Maintains speech quality while removing silence

## Speech Recognition Call Analysis

### Google Speech Recognition API Usage
- **Service**: `recognizer.recognize_google()`
- **Language**: Fixed to 'en-US'
- **Output Format**: Both string and detailed hypothesis with confidence
- **Network Dependency**: Requires internet connection
- **Error Handling**: Catches UnknownValueError and RequestError

### AudioData Format Requirements
- **Sample Rate**: Typically 16kHz (from microphone)
- **Sample Width**: Usually 2 bytes (16-bit)
- **Format**: PCM audio data
- **Duration**: Variable (1-4 seconds based on context)

## Verbose Logging Implementation

### Added Comprehensive Logging
- **AudioData Validation**: Duration, sample rate, width verification
- **VAD Processing**: Before/after audio size comparison
- **SR Call Details**: Parameters, timing, full hypothesis capture
- **Exception Handling**: Detailed error logging for all exception types
- **Performance Tracking**: Call timing and success/failure rates

### Logging Outputs
- Console output with `🔍 [VERBOSE XX]` prefixes
- Performance logger for file-based tracking
- Structured logging for debugging analysis

## Identified Parameters

### Timeout Values
- **Wake Word Detection**: 1.0 second timeout
- **Command Listening**: No timeout (unlimited)
- **Parallel Recognition**: No timeout (unlimited)

### Phrase Time Limits
- **All Recognition Calls**: 4 seconds maximum phrase duration
- **Applied At**: Microphone listen level, not SR API level

### Recognizer Settings
- **Energy Threshold**: 200 (configurable, auto-adjusted)
- **Pause Threshold**: 0.8s (wake word), 4.0s (commands)
- **Non-Speaking Duration**: 0.6s (wake word), 4.0s (commands)

## Potential Issues & Recommendations

### AudioData Duration Validation
- **Current**: Basic duration calculation
- **Recommendation**: Add minimum/maximum duration checks
- **Target**: Ensure 0.1-4.0 second audio clips for optimal SR

### Error Recovery
- **Current**: Logs errors but limited retry logic
- **Recommendation**: Implement exponential backoff for RequestError
- **Target**: Improve reliability during network issues

### VAD Configuration
- **Current**: Fixed aggressiveness level (2)
- **Recommendation**: Make VAD settings configurable
- **Target**: Optimize for different noise environments

### Performance Monitoring
- **Current**: Basic timing logs
- **Recommendation**: Add SR success rate tracking
- **Target**: Monitor recognition accuracy over time

## Conclusion

The speech recognition pipeline is well-structured with good separation of concerns. The VAD integration provides performance benefits, and the verbose logging additions will enable detailed troubleshooting of recognition issues. The parameter configurations are appropriate for the use case, with room for fine-tuning based on performance data.
