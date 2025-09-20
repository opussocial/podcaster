from pydub import AudioSegment
from pydub.effects import compress_dynamic_range, normalize
import yaml
import random

class VocalProcessor:
    def __init__(self, config_path="config/vocal_personas.yml"):
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        self.personas = self.config['personas']
    
    def process_vocal(self, audio_segment, persona_name, segment_id=None):
        """Apply complete vocal processing for a specific persona"""
        persona = self.personas[persona_name]
        
        # Apply persona-specific processing chain
        processed = audio_segment
        
        # 1. Apply EQ profile
        if 'eq_profile' in persona:
            processed = self.apply_eq_profile(processed, persona['eq_profile'])
        
        # 2. Apply compression
        if 'compression' in persona:
            comp = persona['compression']
            # Simplified compression using pydub's built-in
            processed = compress_dynamic_range(processed, 
                                             threshold=comp.get('threshold', -20.0),
                                             ratio=comp.get('ratio', 4.0))
        
        # 3. Apply reverb
        if 'reverb_preset' in persona:
            processed = self.apply_reverb(processed, persona['reverb_preset'])
        
        # 4. Apply spatial positioning
        if 'spatial_position' in persona:
            processed = self.apply_spatial_effects(processed, persona['spatial_position'])
        
        # 5. Apply default panning
        pan = persona.get('default_pan', 0.0)
        processed = self.apply_panning(processed, pan)
        
        # 6. Add texture/ambience layer
        if 'texture_layer' in persona:
            processed = self.add_texture_layer(processed, persona['texture_layer'])
        
        # 7. Add identifier SFX if this is the first segment from this persona
        if segment_id and segment_id.endswith("_intro"):
            if 'identifier_sfx' in persona:
                processed = self.add_identifier_sfx(processed, persona['identifier_sfx'])
        
        return processed
    
    def apply_eq_profile(self, audio, profile_name):
        """Apply predefined EQ profile"""
        profile = self.config['eq_profiles'][profile_name]
        # Implementation from previous advanced EQ section
        return audio  # Placeholder
    
    def apply_reverb(self, audio, preset_name):
        """Apply reverb from impulse response"""
        preset = self.config['reverb_presets'][preset_name]
        # Implementation from previous reverb section
        return audio  # Placeholder
    
    def apply_spatial_effects(self, audio, spatial_config):
        """Create spatial perception"""
        width = spatial_config.get('width', 0.5)
        depth = spatial_config.get('depth', 0.5)
        
        # Apply Haas effect for width
        if width > 0.5:
            delay = int(10 + (width - 0.5) * 30)  # 10-25ms delay
            audio = self.apply_haas_effect(audio, delay_ms=delay)
        
        # Adjust volume for depth perception (quieter = further away)
        depth_gain = -6 * (1 - depth)  # -0 to -6 dB
        audio = audio + depth_gain
        
        return audio
    
    def apply_panning(self, audio, pan_position):
        """Apply stereo panning"""
        if audio.channels == 1:
            audio = audio.set_channels(2)
        
        left, right = audio.split_to_mono()
        
        if pan_position < 0:  # Pan left
            right = right + (20 * pan_position)  # Reduce right channel
        elif pan_position > 0:  # Pan right
            left = left - (20 * pan_position)   # Reduce left channel
        
        return AudioSegment.from_mono_audiosegments(left, right)
    
    def add_texture_layer(self, audio, texture_path):
        """Add subtle background texture specific to this persona"""
        try:
            texture = AudioSegment.from_file(texture_path)
            texture = texture - 28  # Very quiet
            # Loop texture to match audio length
            looped_texture = texture * (len(audio) // len(texture) + 1)
            looped_texture = looped_texture[:len(audio)]
            return audio.overlay(looped_texture)
        except:
            return audio  # Skip if texture file not found
    
    def add_identifier_sfx(self, audio, sfx_path):
        """Add identifying sound effect at beginning"""
        try:
            sfx = AudioSegment.from_file(sfx_path)
            sfx = sfx - 12  # Mixed fairly low
            # Place SFX at the beginning, slightly overlapping the voice
            return audio.overlay(sfx, position=-100)  # 100ms before start
        except:
            return audio  # Skip if SFX file not found

# Usage example
# processor = VocalProcessor()

# # Process TTS audio with news anchor persona
# tts_audio = AudioSegment.from_wav("raw_tts.wav")
# processed_audio = processor.process_vocal(tts_audio, "news_anchor", "ai_intro")

# # Process recorded human audio
# human_audio = AudioSegment.from_wav("recorded_host.wav")
# processed_human = processor.process_vocal(human_audio, "human_host", "host_intro")
