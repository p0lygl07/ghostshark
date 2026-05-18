import subprocess
import json
from flask import Flask, Response, request, send_file, jsonify

app = Flask(__name__)
tshark_process = None

@app.route('/')
def index():
    return send_file('index.html')

@app.route('/api/start', methods=['POST'])
def start_capture():
    global tshark_process
    
    # Kill any existing capture before starting a new one
    if tshark_process:
        tshark_process.terminate()
        
    data = request.json
    capture_filter = data.get('filter', '').strip()
    
    # -l flushes output immediately (crucial for live streams)
    # -T ek outputs one JSON object per line (perfect for streaming)
    cmd = ['tshark', '-i', 'any', '-l', '-T', 'ek', '-x']
    
    if capture_filter:
        cmd.extend(['-f', capture_filter])
        
    try:
        tshark_process = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)
        return jsonify({"status": "Ghost Shark Started", "filter": capture_filter})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/stop', methods=['POST'])
def stop_capture():
    global tshark_process
    if tshark_process:
        tshark_process.terminate()
        tshark_process = None
    return jsonify({"status": "Ghost Shark Stopped"})

@app.route('/api/stream')
def stream():
    def generate():
        global tshark_process
        if not tshark_process:
            return
            
        # Read the live output line-by-line
        for line in iter(tshark_process.stdout.readline, ''):
            # The 'ek' format outputs metadata lines we don't need. 
            # We only yield lines that contain actual packet 'layers'.
            if '"layers":' in line:
                yield f"data: {line}\n\n"
                
    return Response(generate(), mimetype='text/event-stream')

if __name__ == '__main__':
    print("[+] Ghost Shark v2.0 Online: http://127.0.0.1:5000")
    app.run(host='127.0.0.1', port=5000, threaded=True)
