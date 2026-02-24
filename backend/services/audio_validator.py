# LabelOS - Audio Validator Service
# Validates audio files for DSP distribution requirements

import os
import io
import logging
import tempfile
from typing import Tuple, Dict, Optional, List
from enum import Enum
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Try to import mutagen for audio analysis
try:
    from mutagen import File as MutagenFile
    from mutagen.wave import WAVE
    from mutagen.flac import FLAC
    from mutagen.mp3 import MP3
    from mutagen.aiff import AIFF
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False
    logger.warning("Mutagen not available - audio validation limited")


class AudioFormat(str, Enum):
    """Supported audio formats for DSP distribution"""
    WAV = "wav"
    FLAC = "flac"
    AIFF = "aiff"
    # MP3 not recommended for masters but accepted
    MP3 = "mp3"


@dataclass
class AudioSpecs:
    """Audio file specifications"""
    format: str
    sample_rate: int
    bit_depth: int
    channels: int
    duration: float  # seconds
    bitrate: Optional[int] = None  # for lossy formats
    file_size: int = 0


class AudioValidationResult:
    """Result of audio validation"""
    
    def __init__(self):
        self.is_valid = True
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.specs: Optional[AudioSpecs] = None
    
    def add_error(self, message: str):
        self.is_valid = False
        self.errors.append(message)
    
    def add_warning(self, message: str):
        self.warnings.append(message)
    
    def to_dict(self) -> Dict:
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "specs": {
                "format": self.specs.format if self.specs else None,
                "sample_rate": self.specs.sample_rate if self.specs else None,
                "bit_depth": self.specs.bit_depth if self.specs else None,
                "channels": self.specs.channels if self.specs else None,
                "duration": self.specs.duration if self.specs else None,
                "bitrate": self.specs.bitrate if self.specs else None,
                "file_size": self.specs.file_size if self.specs else None
            } if self.specs else None
        }


# DSP Requirements
DSP_REQUIREMENTS = {
    "min_sample_rate": 44100,  # 44.1 kHz minimum
    "recommended_sample_rate": 48000,  # 48 kHz recommended
    "min_bit_depth": 16,  # 16-bit minimum
    "recommended_bit_depth": 24,  # 24-bit recommended
    "min_channels": 1,  # Mono minimum
    "max_channels": 2,  # Stereo maximum for most DSPs
    "allowed_formats": [AudioFormat.WAV, AudioFormat.FLAC, AudioFormat.AIFF],
    "max_file_size": 500 * 1024 * 1024,  # 500 MB
    "min_duration": 1,  # 1 second minimum
    "max_duration": 7200  # 2 hours maximum
}


class AudioValidator:
    """
    Audio Validator for DSP Distribution
    
    Validates:
    - File format (WAV, FLAC, AIFF)
    - Sample rate (44.1kHz minimum)
    - Bit depth (16-bit minimum)
    - Channels (mono/stereo)
    - Duration bounds
    """
    
    def __init__(self, requirements: Dict = None):
        self.requirements = requirements or DSP_REQUIREMENTS
    
    def validate_file(
        self,
        file_data: bytes,
        filename: str,
        strict: bool = True
    ) -> AudioValidationResult:
        """
        Validate audio file data
        
        Args:
            file_data: Raw file bytes
            filename: Original filename for format detection
            strict: If True, fail on warnings too
        
        Returns:
            AudioValidationResult with validation details
        """
        result = AudioValidationResult()
        
        if not MUTAGEN_AVAILABLE:
            result.add_warning("Audio validation library not available - skipping detailed checks")
            return result
        
        # Check file size
        file_size = len(file_data)
        if file_size > self.requirements["max_file_size"]:
            result.add_error(
                f"File too large: {file_size / (1024*1024):.1f}MB "
                f"(max: {self.requirements['max_file_size'] / (1024*1024)}MB)"
            )
            return result
        
        # Detect format from extension
        ext = filename.lower().split(".")[-1] if "." in filename else ""
        
        # Write to temp file for mutagen analysis
        try:
            with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as tmp:
                tmp.write(file_data)
                tmp_path = tmp.name
            
            # Analyze with mutagen
            specs = self._analyze_audio(tmp_path, ext)
            
            if specs is None:
                result.add_error(f"Could not analyze audio file. Unsupported format: {ext}")
                return result
            
            specs.file_size = file_size
            result.specs = specs
            
            # Validate format
            self._validate_format(specs, result)
            
            # Validate sample rate
            self._validate_sample_rate(specs, result)
            
            # Validate bit depth
            self._validate_bit_depth(specs, result)
            
            # Validate channels
            self._validate_channels(specs, result)
            
            # Validate duration
            self._validate_duration(specs, result)
            
        except Exception as e:
            logger.error(f"Audio validation error: {e}")
            result.add_error(f"Failed to analyze audio: {str(e)}")
        
        finally:
            # Clean up temp file
            try:
                os.unlink(tmp_path)
            except:
                pass
        
        return result
    
    def _analyze_audio(self, filepath: str, ext: str) -> Optional[AudioSpecs]:
        """Analyze audio file and extract specifications"""
        try:
            audio = MutagenFile(filepath)
            
            if audio is None:
                return None
            
            # Get format-specific info
            if ext == "wav" or isinstance(audio, WAVE):
                return self._analyze_wav(audio)
            elif ext == "flac" or isinstance(audio, FLAC):
                return self._analyze_flac(audio)
            elif ext == "aiff" or ext == "aif" or isinstance(audio, AIFF):
                return self._analyze_aiff(audio)
            elif ext == "mp3" or isinstance(audio, MP3):
                return self._analyze_mp3(audio)
            else:
                # Try generic analysis
                return self._analyze_generic(audio, ext)
                
        except Exception as e:
            logger.error(f"Audio analysis failed: {e}")
            return None
    
    def _analyze_wav(self, audio: WAVE) -> AudioSpecs:
        """Analyze WAV file"""
        info = audio.info
        return AudioSpecs(
            format="wav",
            sample_rate=info.sample_rate,
            bit_depth=info.bits_per_sample,
            channels=info.channels,
            duration=info.length
        )
    
    def _analyze_flac(self, audio: FLAC) -> AudioSpecs:
        """Analyze FLAC file"""
        info = audio.info
        return AudioSpecs(
            format="flac",
            sample_rate=info.sample_rate,
            bit_depth=info.bits_per_sample,
            channels=info.channels,
            duration=info.length
        )
    
    def _analyze_aiff(self, audio: AIFF) -> AudioSpecs:
        """Analyze AIFF file"""
        info = audio.info
        return AudioSpecs(
            format="aiff",
            sample_rate=info.sample_rate,
            bit_depth=info.bits_per_sample,
            channels=info.channels,
            duration=info.length
        )
    
    def _analyze_mp3(self, audio: MP3) -> AudioSpecs:
        """Analyze MP3 file"""
        info = audio.info
        return AudioSpecs(
            format="mp3",
            sample_rate=info.sample_rate,
            bit_depth=0,  # MP3 is lossy, no bit depth
            channels=info.channels,
            duration=info.length,
            bitrate=info.bitrate
        )
    
    def _analyze_generic(self, audio, ext: str) -> Optional[AudioSpecs]:
        """Generic audio analysis fallback"""
        try:
            info = audio.info
            return AudioSpecs(
                format=ext,
                sample_rate=getattr(info, 'sample_rate', 0),
                bit_depth=getattr(info, 'bits_per_sample', 0),
                channels=getattr(info, 'channels', 0),
                duration=getattr(info, 'length', 0)
            )
        except:
            return None
    
    def _validate_format(self, specs: AudioSpecs, result: AudioValidationResult):
        """Validate audio format"""
        allowed = [f.value for f in self.requirements["allowed_formats"]]
        
        if specs.format not in allowed:
            if specs.format == "mp3":
                result.add_warning(
                    f"MP3 format detected. For best quality, use WAV or FLAC. "
                    f"Accepted formats: {', '.join(allowed)}"
                )
            else:
                result.add_error(
                    f"Invalid format: {specs.format}. "
                    f"Accepted formats: {', '.join(allowed)}"
                )
    
    def _validate_sample_rate(self, specs: AudioSpecs, result: AudioValidationResult):
        """Validate sample rate"""
        min_rate = self.requirements["min_sample_rate"]
        rec_rate = self.requirements["recommended_sample_rate"]
        
        if specs.sample_rate < min_rate:
            result.add_error(
                f"Sample rate too low: {specs.sample_rate}Hz "
                f"(minimum: {min_rate}Hz)"
            )
        elif specs.sample_rate < rec_rate:
            result.add_warning(
                f"Sample rate {specs.sample_rate}Hz is acceptable but "
                f"{rec_rate}Hz or higher is recommended"
            )
    
    def _validate_bit_depth(self, specs: AudioSpecs, result: AudioValidationResult):
        """Validate bit depth"""
        min_depth = self.requirements["min_bit_depth"]
        rec_depth = self.requirements["recommended_bit_depth"]
        
        # Skip for lossy formats
        if specs.format in ["mp3", "aac", "ogg"]:
            return
        
        if specs.bit_depth < min_depth:
            result.add_error(
                f"Bit depth too low: {specs.bit_depth}-bit "
                f"(minimum: {min_depth}-bit)"
            )
        elif specs.bit_depth < rec_depth:
            result.add_warning(
                f"Bit depth {specs.bit_depth}-bit is acceptable but "
                f"{rec_depth}-bit is recommended for best quality"
            )
    
    def _validate_channels(self, specs: AudioSpecs, result: AudioValidationResult):
        """Validate channel count"""
        min_ch = self.requirements["min_channels"]
        max_ch = self.requirements["max_channels"]
        
        if specs.channels < min_ch:
            result.add_error(f"Invalid channel count: {specs.channels} (minimum: {min_ch})")
        elif specs.channels > max_ch:
            result.add_warning(
                f"Channel count {specs.channels} exceeds typical stereo. "
                f"Most DSPs expect mono (1) or stereo (2)"
            )
    
    def _validate_duration(self, specs: AudioSpecs, result: AudioValidationResult):
        """Validate audio duration"""
        min_dur = self.requirements["min_duration"]
        max_dur = self.requirements["max_duration"]
        
        if specs.duration < min_dur:
            result.add_error(
                f"Audio too short: {specs.duration:.1f}s "
                f"(minimum: {min_dur}s)"
            )
        elif specs.duration > max_dur:
            result.add_error(
                f"Audio too long: {specs.duration:.1f}s "
                f"(maximum: {max_dur/3600:.1f}h)"
            )


# Singleton instance
audio_validator = AudioValidator()


def validate_audio(file_data: bytes, filename: str, strict: bool = True) -> AudioValidationResult:
    """Convenience function to validate audio"""
    return audio_validator.validate_file(file_data, filename, strict)


def get_audio_specs(file_data: bytes, filename: str) -> Optional[Dict]:
    """Get audio specifications without full validation"""
    result = audio_validator.validate_file(file_data, filename, strict=False)
    return result.specs.__dict__ if result.specs else None
