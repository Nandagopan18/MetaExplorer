import os
import hashlib
from flask import Flask, render_template, request, jsonify
from exif import Image

app = Flask(__name__)

def calculate_md5(file_bytes):
    """Calculates the MD5 hash of the file to ensure data integrity."""
    return hashlib.md5(file_bytes).hexdigest()

def convert_to_degrees(value):
    """Helper function to convert EXIF DMS coordinates to decimal degrees."""
    if not value:
        return None
    d = float(value[0])
    m = float(value[1])
    s = float(value[2])
    return d + (m / 60.0) + (s / 3600.0)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    file_bytes = file.read()
    
    # 1. Integrity Feature: Calculate MD5 Hash
    file_hash = calculate_md5(file_bytes)
    
    metadata = {
        "filename": file.filename,
        "file_size_bytes": len(file_bytes),
        "md5_hash": file_hash,
        "exif_data": {},
        "location": {"latitude": None, "longitude": None}
    }

    # 2. Forensic Feature: Extract EXIF Metadata
    try:
        image = Image(file_bytes)
        if image.has_exif:
            # Gather common EXIF attributes safely
            for attribute in dir(image):
                if not attribute.startswith('_') and attribute not in ['html', 'get']:
                    try:
                        val = image.get(attribute)
                        if val and not isinstance(val, (bytes, tuple, list)):
                            metadata["exif_data"][attribute] = str(val)
                    except Exception:
                        continue
            
            # 3. Extra Feature: GPS Location Extraction
            try:
                lat = convert_to_degrees(image.get('gps_latitude'))
                lat_ref = image.get('gps_latitude_ref')
                lon = convert_to_degrees(image.get('gps_longitude'))
                lon_ref = image.get('gps_longitude_ref')

                if lat and lat_ref and lon and lon_ref:
                    if lat_ref != 'N': lat = -lat
                    if lon_ref != 'E': lon = -lon
                    metadata["location"] = {"latitude": lat, "longitude": lon}
            except Exception as e:
                print(f"GPS Parsing Error: {e}")
                
    except Exception as e:
        metadata["exif_error"] = "Could not parse EXIF data (File might not be a JPEG/TIFF or lacks metadata)."

    return jsonify(metadata)

if __name__ == '__main__':
    app.run(debug=True)
