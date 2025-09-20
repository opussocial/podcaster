import yaml
import os
import sys
from pathlib import Path

def load_config(config_path):
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)

def main():
    if len(sys.argv) < 2:
        print("Usage: python generate_tts.py <config_path>")
        sys.exit(1)
    
    config_path = sys.argv[1]
    config = load_config(config_path)
    
    output_dir = config['metadata']['output_dir']
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"Generating TTS audio for {config['metadata']['title']}")
    
    for segment in config['segments']:
        if 'text' in segment:
            # Your TTS generation logic here
            output_file = segment['output_file']
            print(f"Generating: {output_file}")
            # ... TTS generation code ...
    
    print("TTS generation complete!")

if __name__ == "__main__":
    main()
