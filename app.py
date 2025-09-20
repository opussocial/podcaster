from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
import os
import yaml
import json
import subprocess
import threading
from datetime import datetime
from werkzeug.utils import secure_filename
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['ASSETS_FOLDER'] = 'assets'
app.config['CONFIG_FOLDER'] = 'config'
app.config['GENERATED_FOLDER'] = 'generated_audio'
app.config['FINAL_MIX_FOLDER'] = 'final_mix'

# Allowed file extensions
ALLOWED_EXTENSIONS = {'wav', 'mp3', 'ogg', 'flac', 'yml', 'yaml'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def run_script_async(script_name, args):
    """Run a Python script asynchronously"""
    def run_script():
        try:
            cmd = ['python', f'scripts/{script_name}'] + args
            result = subprocess.run(cmd, capture_output=True, text=True, cwd='.')
            
            logger.info(f"Script {script_name} completed")
            logger.info(f"STDOUT: {result.stdout}")
            if result.stderr:
                logger.error(f"STDERR: {result.stderr}")
                
        except Exception as e:
            logger.error(f"Error running script {script_name}: {str(e)}")
    
    thread = threading.Thread(target=run_script)
    thread.daemon = True
    thread.start()
    return thread

@app.route('/')
def index():
    return jsonify({
        "message": "Podcast Production API",
        "endpoints": {
            "assets": "/api/assets/<type>",
            "upload": "/api/upload",
            "config": "/api/config/<type>",
            "generate": "/api/generate",
            "mix": "/api/mix",
            "status": "/api/status"
        }
    })

# Asset Management Endpoints
@app.route('/api/assets/<asset_type>')
def list_assets(asset_type):
    """List available assets of a specific type"""
    if asset_type not in ['music', 'sfx', 'ambience', 'impulse_responses']:
        return jsonify({"error": "Invalid asset type"}), 400
    
    asset_path = os.path.join(app.config['ASSETS_FOLDER'], asset_type)
    
    if not os.path.exists(asset_path):
        return jsonify({"assets": []})
    
    assets = []
    for file in os.listdir(asset_path):
        if file.endswith(('.wav', '.mp3', '.ogg', '.flac')):
            assets.append({
                "name": file,
                "path": f"/api/assets/file/{asset_type}/{file}",
                "size": os.path.getsize(os.path.join(asset_path, file))
            })
    
    return jsonify({"asset_type": asset_type, "assets": assets})

@app.route('/api/assets/file/<asset_type>/<filename>')
def get_asset_file(asset_type, filename):
    """Serve an asset file"""
    if asset_type not in ['music', 'sfx', 'ambience', 'impulse_responses']:
        return jsonify({"error": "Invalid asset type"}), 400
    
    asset_path = os.path.join(app.config['ASSETS_FOLDER'], asset_type)
    return send_from_directory(asset_path, filename)

# File Upload Endpoint
@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Upload asset files or YAML configurations"""
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400
    
    file = request.files['file']
    file_type = request.form.get('type', 'asset')  # 'asset' or 'config'
    
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        
        if file_type == 'config':
            save_path = os.path.join(app.config['CONFIG_FOLDER'], filename)
        else:
            # Determine asset type from form data or filename
            asset_type = request.form.get('asset_type', 'sfx')
            if asset_type not in ['music', 'sfx', 'ambience', 'impulse_responses']:
                asset_type = 'sfx'
            
            save_path = os.path.join(app.config['ASSETS_FOLDER'], asset_type, filename)
        
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        file.save(save_path)
        
        return jsonify({
            "message": "File uploaded successfully",
            "filename": filename,
            "path": save_path,
            "type": file_type
        })
    
    return jsonify({"error": "Invalid file type"}), 400

# Configuration Management Endpoints
@app.route('/api/config/<config_type>', methods=['GET', 'POST', 'PUT'])
def manage_config(config_type):
    """Manage YAML configuration files"""
    valid_configs = ['vocal_personas', 'segment_identities', 'episode_script']
    
    if config_type not in valid_configs:
        return jsonify({"error": "Invalid config type"}), 400
    
    config_path = os.path.join(app.config['CONFIG_FOLDER'], f"{config_type}.yml")
    
    if request.method == 'GET':
        if not os.path.exists(config_path):
            return jsonify({"error": "Config file not found"}), 404
        
        try:
            with open(config_path, 'r') as f:
                config_data = yaml.safe_load(f)
            return jsonify(config_data)
        except Exception as e:
            return jsonify({"error": f"Error reading config: {str(e)}"}), 500
    
    elif request.method in ['POST', 'PUT']:
        try:
            config_data = request.get_json()
            if not config_data:
                return jsonify({"error": "No data provided"}), 400
            
            with open(config_path, 'w') as f:
                yaml.dump(config_data, f, default_flow_style=False)
            
            return jsonify({"message": "Config saved successfully", "config": config_type})
        except Exception as e:
            return jsonify({"error": f"Error saving config: {str(e)}"}), 500

# Script Execution Endpoints
@app.route('/api/generate', methods=['POST'])
def generate_audio():
    """Generate TTS audio from script"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        script_name = data.get('script_name', 'episode_script.yml')
        config_path = os.path.join(app.config['CONFIG_FOLDER'], script_name)
        
        if not os.path.exists(config_path):
            return jsonify({"error": "Script config not found"}), 404
        
        # Run TTS generation asynchronously
        run_script_async('generate_tts.py', [config_path])
        
        return jsonify({
            "message": "TTS generation started",
            "script": script_name,
            "status": "processing"
        })
        
    except Exception as e:
        return jsonify({"error": f"Error starting generation: {str(e)}"}), 500

@app.route('/api/mix', methods=['POST'])
def mix_show():
    """Mix the final podcast show"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        script_name = data.get('script_name', 'episode_script.yml')
        output_name = data.get('output_name', f"podcast_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp3")
        
        config_path = os.path.join(app.config['CONFIG_FOLDER'], script_name)
        
        if not os.path.exists(config_path):
            return jsonify({"error": "Script config not found"}), 404
        
        # Run mixing asynchronously
        run_script_async('mix_show.py', [config_path, output_name])
        
        return jsonify({
            "message": "Mixing started",
            "script": script_name,
            "output": output_name,
            "status": "processing"
        })
        
    except Exception as e:
        return jsonify({"error": f"Error starting mixing: {str(e)}"}), 500

# Status and Output Endpoints
@app.route('/api/status')
def get_status():
    """Get system status and available outputs"""
    status = {
        "generated_audio": {
            "count": len(os.listdir(app.config['GENERATED_FOLDER'])) 
                     if os.path.exists(app.config['GENERATED_FOLDER']) else 0,
            "files": []
        },
        "final_mixes": {
            "count": len(os.listdir(app.config['FINAL_MIX_FOLDER']))
                     if os.path.exists(app.config['FINAL_MIX_FOLDER']) else 0,
            "files": []
        }
    }
    
    # List generated audio files
    if os.path.exists(app.config['GENERATED_FOLDER']):
        for file in os.listdir(app.config['GENERATED_FOLDER']):
            if file.endswith(('.wav', '.mp3')):
                status["generated_audio"]["files"].append({
                    "name": file,
                    "url": f"/api/output/generated/{file}",
                    "size": os.path.getsize(os.path.join(app.config['GENERATED_FOLDER'], file))
                })
    
    # List final mix files
    if os.path.exists(app.config['FINAL_MIX_FOLDER']):
        for file in os.listdir(app.config['FINAL_MIX_FOLDER']):
            if file.endswith(('.wav', '.mp3')):
                status["final_mixes"]["files"].append({
                    "name": file,
                    "url": f"/api/output/final/{file}",
                    "size": os.path.getsize(os.path.join(app.config['FINAL_MIX_FOLDER'], file))
                })
    
    return jsonify(status)

@app.route('/api/output/generated/<filename>')
def get_generated_audio(filename):
    """Serve generated audio files"""
    return send_from_directory(app.config['GENERATED_FOLDER'], filename)

@app.route('/api/output/final/<filename>')
def get_final_mix(filename):
    """Serve final mix files"""
    return send_from_directory(app.config['FINAL_MIX_FOLDER'], filename)

# Health check endpoint
@app.route('/api/health')
def health_check():
    return jsonify({"status": "healthy", "timestamp": datetime.now().isoformat()})

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    # Create necessary directories
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['ASSETS_FOLDER'], exist_ok=True)
    os.makedirs(app.config['CONFIG_FOLDER'], exist_ok=True)
    os.makedirs(app.config['GENERATED_FOLDER'], exist_ok=True)
    os.makedirs(app.config['FINAL_MIX_FOLDER'], exist_ok=True)
    
    # Create asset subdirectories
    for asset_type in ['music', 'sfx', 'ambience', 'impulse_responses']:
        os.makedirs(os.path.join(app.config['ASSETS_FOLDER'], asset_type), exist_ok=True)
    
    print("Starting Podcast Production API...")
    print("Available at: http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
    