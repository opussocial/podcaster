from segment_processor import SegmentProcessor
from vocal_processor import VocalProcessor

class SegmentAwareMixer:
    def __init__(self):
        self.segment_processor = SegmentProcessor()
        self.vocal_processor = VocalProcessor()
        self.current_segment = None
        self.segment_start_time = 0
    
    def build_segmented_episode(self, script_path):
        """Build episode with segment-aware processing"""
        with open(script_path, 'r') as f:
            script = yaml.safe_load(f)
        
        final_mix = AudioSegment.silent(duration=100)
        segment_audio = None
        
        for segment in script['segments']:
            if 'segment' in segment:
                self._handle_segment_change(segment['segment'], final_mix)
            
            if segment['type'] == 'segment_intro':
                segment_audio = self._create_segment_intro(segment)
            elif 'persona' in segment:
                segment_audio = self._process_vocal_segment(segment)
            else:
                segment_audio = self._process_non_vocal_segment(segment)
            
            final_mix = final_mix.append(segment_audio, crossfade=300)
        
        return final_mix

    def _handle_segment_change(self, new_segment, final_mix):
        """Handle transition between segments"""
        if self.current_segment and self.current_segment != new_segment:
            # Add outgoing transition from previous segment
            outro_sfx = self.segment_processor.get_segment_transition(self.current_segment, "out")
            if outro_sfx:
                final_mix = final_mix.overlay(outro_sfx, position=len(final_mix)-100)
        
        self.current_segment = new_segment
        self.segment_start_time = len(final_mix)
    
    def _create_segment_intro(self, segment):
        """Create segment introduction with music and SFX"""
        segment_config = self.segments[segment['segment']]
        intro = AudioSegment.silent(duration=segment['duration'])
        
        # Add segment atmosphere
        atmosphere = self.segment_processor.create_segment_atmosphere(
            segment['segment'], segment['duration']
        )
        intro = intro.overlay(atmosphere)

        # Add intro SFX
        intro_sfx = self.segment_processor.get_segment_transition(segment['segment'], "in")
        if intro_sfx:
            intro = intro.overlay(intro_sfx, position=0)
        return intro
    
    def _process_vocal_segment(self, segment):
        """Process vocal segment with both persona and segment processing"""
        # First apply persona processing
        persona_audio = self.vocal_processor.process_vocal_segment(segment)
        
        # Then apply segment processing
        position_in_segment = len(self.final_mix) - self.segment_start_time
        segment_audio = self.segment_processor.apply_segment_identity(
            persona_audio, segment['segment'], position_in_segment
        )
        
        return segment_audio

# Main execution
# if __name__ == "__main__":
#     mixer = SegmentAwareMixer()
#     final_podcast = mixer.build_segmented_episode("config/podcast_script_with_segments.yml")
#     final_podcast.export("output/segmented_podcast.mp3", format="mp3")
