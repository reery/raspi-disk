from flask import Flask, render_template, request, jsonify
import subprocess
import re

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

def get_drives():
    """Parses system commands to build a list of drives."""
    drives = []
    try:
        df_output = subprocess.check_output(['df', '-h']).decode('utf-8').splitlines()
        
        for line in df_output[1:]:
            parts = line.split()
            if len(parts) >= 6 and parts[0].startswith('/dev/sd'):
                device = parts[0]
                base_dev = device.rstrip('0123456789') # Turns /dev/sda1 into /dev/sda
                status = get_drive_status(base_dev)
                
                drives.append({
                    "device": device,
                    "base_device": base_dev, # Added this so the frontend knows what to test
                    "total": parts[1],
                    "free": parts[3],
                    "mount": parts[5],
                    "status": status
                })
    except Exception as e:
        print(f"Error reading drives: {e}")
        
    return drives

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