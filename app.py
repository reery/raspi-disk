import subprocess
import re
import json
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

def remount_drives():
    """Remount all drives stated in the /etc/fstab file."""
    try:
        result = subprocess.run(['sudo', 'mount', '-a'], capture_output=True, text=True)
    except Exception as e:
        return 'Unknown error'
    return

def get_drive_status(device_path):
    """Checks drive state using smartctl."""
    try:
        #result = subprocess.run(['sudo', 'smartctl', '-i', '-n', 'standby', device_path], capture_output=True, text=True)
        result = subprocess.run(['sudo', 'hdparm', '-C', device_path], capture_output=True, text=True)
        if 'standby' in result.stdout.lower():
            return 'Sleep'
        elif 'active' in result.stdout.lower() and 'idle' in result.stdout.lower():
            return 'Active/Idle'
        else:
            return 'Unknown'
    except Exception as e:
        return 'Error'

@app.route('/api/drives')
def get_drives():
    try:
        # Run lsblk with JSON output
        result = subprocess.run(
            ['lsblk', '-o', 'NAME,SIZE,TYPE,MOUNTPOINT,FSTYPE,MODEL', '--json'],
            capture_output=True,
            text=True,
            check=True
        )
        
        # Parse the JSON string into a Python dictionary
        drives_data = json.loads(result.stdout)
        
        # Send it to your frontend!
        return jsonify(drives_data)
        
    except subprocess.CalledProcessError as e:
        return jsonify({"error": "Failed to retrieve drive info", "details": str(e)}), 500


# --- NEW ROUTE FOR SPEED TESTS ---
@app.route('/api/speedtest')
def speedtest():
    """Runs hdparm -t on a requested drive and returns the speed."""
    device = request.args.get('device')
    
    # Security check: only allow commands on /dev/sd* devices
    if not device or not device.startswith('/dev/sd'):
        return jsonify({"speed": "Invalid Drive"}), 400
        
    try:
        # Run the speed test
        result = subprocess.run(['sudo', 'hdparm', '-t', device], capture_output=True, text=True)
        
        # Search the output for the speed (e.g., "... = 110.45 MB/sec")
        match = re.search(r'=\s+([0-9.]+)\s*MB/sec', result.stdout)
        
        if match:
            speed = match.group(1) + " MB/s"
            return jsonify({"speed": speed})
        else:
            return jsonify({"speed": "N/A"})
            
    except Exception as e:
        return jsonify({"speed": "Error"})

def api_drives():
    """Returns the current drive status as JSON for background refreshing."""
    return jsonify(get_drives())

@app.route('/')
def index():
    return render_template('index.html', drives=get_drives())

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)