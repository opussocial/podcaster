from pydub import AudioSegment
from pydub.effects import low_pass_filter, high_pass_filter
import yaml
import math

class SegmentProcessor:
    def __init__(self, config_path="config/segment_identities.yml"):
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        self.segments = self.config['segments']
    
    def apply_segment_identity(self, audio_segment, segment_name, position_in_segment=0):
        """Apply segment-specific processing to audio"""
        segment_config = self.segments[segment_name]
        processed = audio_segment
        
        # Apply segment-specific EQ
        if 'eq' in segment_config['processing']:
            eq_profile = segment_config['processing']['eq']
            processed = self.apply_eq(processed, eq_profile)
        
        # Apply segment-specific effects
        if 'bitcrusher' in segment_config['processing']:
            processed = self.apply_bitcrusher(processed, segment_config['processing']['bitcrusher'])
        
        # Apply filter automation based on position in segment
        if 'filter_automation' in segment_config['processing']:
            for automation in segment_config['processing']['filter_automation']:
                if automation['time'] == 'start' and position_in_segment < 1000:
                    processed = self.apply_filter_automation(processed, automation)
        
        return processed
    
    def create_segment_atmosphere(self, segment_name, duration_ms):
        """Create the background atmosphere for a segment"""
        segment_config = self.segments[segment_name]
        atmosphere = AudioSegment.silent(duration=duration_ms)
        
        # Add music bed
        if 'music' in segment_config:
            music = AudioSegment.from_file(segment_config['music']['file'])
            music = music + segment_config['music']['gain']
            music = self.loop_to_duration(music, duration_ms)
            atmosphere = atmosphere.overlay(music)
        
        # Add soundscape
        if 'soundscape' in segment_config:
            ambience = AudioSegment.from_file(segment_config['soundscape']['file'])
            ambience = ambience + segment_config['soundscape']['gain']
            ambience = self.loop_to_duration(ambience, duration_ms)
            atmosphere = atmosphere.overlay(ambience)
        
        return atmosphere
    
    def get_segment_transition(self, segment_name, transition_type):
        """Get transition sound for segment start/end"""
        segment_config = self.segments[segment_name]
        transition_key = f'transition_{transition_type}'
        
        if transition_key in segment_config:
            transition = AudioSegment.from_file(segment_config[transition_key]['file'])
            return transition + segment_config[transition_key]['gain']
        return None
    
    def apply_bitcrusher(self, audio, settings):
        """Apply bitcrushing effect for digital degradation"""
        # Simplified bitcrusher effect
        samples = np.array(audio.get_array_of_samples())
        reduction = settings['amount']
        mix = settings['mix']
        
        # Reduce bit depth
        crushed = (samples // reduction) * reduction
        # Mix with original
        result = samples * (1 - mix) + crushed * mix
        
        return AudioSegment(
            result.astype(np.int16).tobytes(),
            frame_rate=audio.frame_rate,
            sample_width=audio.sample_width,
            channels=audio.channels
        )
    
    def apply_filter_automation(self, audio, automation):
        """Apply automated filter changes"""
        if automation['type'] == 'lpf':
            return low_pass_filter(audio, automation['freq'])
        elif automation['type'] == 'hpf':
            return high_pass_filter(audio, automation['freq'])
        return audio
    
    def loop_to_duration(self, audio, duration_ms):
        """Loop audio to specific duration"""
        num_loops = (duration_ms // len(audio)) + 1
        looped = audio * num_loops
        return looped[:duration_ms]

# Usage
# processor = SegmentProcessor()

# # Create 30 seconds of news segment atmosphere
# news_atmosphere = processor.create_segment_atmosphere("news_bulletin", 30000)

# # Process a voice segment with news identity
# voice = AudioSegment.from_wav("voice.wav")
# processed_voice = processor.apply_segment_identity(voice, "news_bulletin")

# # Get transition sounds
# news_intro_sfx = processor.get_segment_transition("news_bulletin", "in")
# news_outro_sfx = processor.get_segment_transition("news_bulletin", "out")
