"""
Flask Web Application for Traffic Detection
Provides REST API and web interface for traffic object detection
"""

from flask import Flask, render_template, request, jsonify, send_file, Response
from werkzeug.utils import secure_filename
import os
import cv2
import numpy as np
from ultralytics import YOLO
from pathlib import Path
import json
from datetime import datetime
import base64
from io import BytesIO
from PIL import Image

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['RESULTS_FOLDER'] = 'results'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'mp4', 'avi', 'mov', 'mkv'}

# Create necessary folders
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['RESULTS_FOLDER'], exist_ok=True)

# Load the trained model - check multiple possible locations
MODEL_PATHS = [
    'best.pt',  # Root directory
    'runs/train/traffic_detection/weights/best.pt',  # After training
    'weights/best.pt'  # Alternative location
]

MODEL_PATH = None
for path in MODEL_PATHS:
    if os.path.exists(path):
        MODEL_PATH = path
        break

model = None

def load_model():
    """Load the trained YOLO model"""
    global model
    try:
        if os.path.exists(MODEL_PATH):
            model = YOLO(MODEL_PATH)
            print(f"Model loaded successfully from {MODEL_PATH}")
        else:
            print(f"Model not found at {MODEL_PATH}. Please train the model first.")
            model = None
    except Exception as e:
        print(f"Error loading model: {e}")
        model = None

# Load model on startup
load_model()

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def is_video_file(filename):
    """Check if file is a video"""
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in {'mp4', 'avi', 'mov', 'mkv'}

def detect_objects_image(image_path, confidence=0.5):
    """Detect objects in an image"""
    if model is None:
        return None, "Model not loaded"
    
    try:
        # Run inference
        results = model(image_path, conf=confidence)
        
        # Get the annotated image
        result = results[0]
        annotated_img = result.plot()
        
        # Convert BGR to RGB
        annotated_img_rgb = cv2.cvtColor(annotated_img, cv2.COLOR_BGR2RGB)
        
        # Extract detection information
        detections = []
        for box in result.boxes:
            detection = {
                'class': result.names[int(box.cls[0])],
                'confidence': float(box.conf[0]),
                'bbox': box.xyxy[0].tolist()
            }
            detections.append(detection)
        
        return annotated_img_rgb, detections
    
    except Exception as e:
        return None, f"Error during detection: {str(e)}"

def detect_objects_video(video_path, confidence=0.5, output_path=None):
    """Detect objects in a video and save the result"""
    if model is None:
        return None, "Model not loaded"
    
    try:
        cap = cv2.VideoCapture(video_path)
        
        # Get video properties
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Set up video writer
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        frame_count = 0
        all_detections = []
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            # Run inference
            results = model(frame, conf=confidence, verbose=False)
            
            # Get annotated frame
            annotated_frame = results[0].plot()
            
            # Write frame
            out.write(annotated_frame)
            
            # Collect detection info for this frame
            frame_detections = []
            for box in results[0].boxes:
                detection = {
                    'class': results[0].names[int(box.cls[0])],
                    'confidence': float(box.conf[0]),
                    'bbox': box.xyxy[0].tolist()
                }
                frame_detections.append(detection)
            
            all_detections.append({
                'frame': frame_count,
                'detections': frame_detections
            })
            
            frame_count += 1
            
            # Print progress
            if frame_count % 30 == 0:
                print(f"Processed {frame_count}/{total_frames} frames...")
        
        cap.release()
        out.release()
        
        print(f"Video processing complete! {frame_count} frames processed.")
        return output_path, all_detections
    
    except Exception as e:
        return None, f"Error during video detection: {str(e)}"

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/api/detect', methods=['POST'])
def detect():
    """API endpoint for object detection"""
    if model is None:
        return jsonify({
            'success': False,
            'error': 'Model not loaded. Please train the model first using train.py'
        }), 500
    
    # Check if file is present
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'success': False, 'error': 'File type not allowed'}), 400
    
    # Get confidence threshold
    confidence = float(request.form.get('confidence', 0.5))
    
    # Save uploaded file
    filename = secure_filename(file.filename)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    unique_filename = f"{timestamp}_{filename}"
    upload_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
    file.save(upload_path)
    
    try:
        if is_video_file(filename):
            # Process video
            result_filename = f"result_{unique_filename}"
            result_path = os.path.join(app.config['RESULTS_FOLDER'], result_filename)
            
            output_path, detections = detect_objects_video(upload_path, confidence, result_path)
            
            if output_path is None:
                return jsonify({'success': False, 'error': detections}), 500
            
            return jsonify({
                'success': True,
                'type': 'video',
                'result_url': f'/results/{result_filename}',
                'detections': detections,
                'total_frames': len(detections)
            })
        
        else:
            # Process image
            annotated_img, detections = detect_objects_image(upload_path, confidence)
            
            if annotated_img is None:
                return jsonify({'success': False, 'error': detections}), 500
            
            # Save result image
            result_filename = f"result_{unique_filename}"
            result_path = os.path.join(app.config['RESULTS_FOLDER'], result_filename)
            
            # Convert RGB to BGR for cv2
            annotated_img_bgr = cv2.cvtColor(annotated_img, cv2.COLOR_RGB2BGR)
            cv2.imwrite(result_path, annotated_img_bgr)
            
            # Convert image to base64 for JSON response
            pil_img = Image.fromarray(annotated_img)
            buffered = BytesIO()
            pil_img.save(buffered, format="JPEG")
            img_str = base64.b64encode(buffered.getvalue()).decode()
            
            return jsonify({
                'success': True,
                'type': 'image',
                'image': f'data:image/jpeg;base64,{img_str}',
                'result_url': f'/results/{result_filename}',
                'detections': detections,
                'num_detections': len(detections)
            })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    
    finally:
        # Clean up uploaded file
        if os.path.exists(upload_path):
            os.remove(upload_path)

@app.route('/results/<filename>')
def get_result(filename):
    """Serve result files"""
    return send_file(os.path.join(app.config['RESULTS_FOLDER'], filename))

@app.route('/api/model-info')
def model_info():
    """Get information about the loaded model"""
    if model is None:
        return jsonify({
            'loaded': False,
            'message': 'Model not loaded. Please train the model first.'
        })
    
    return jsonify({
        'loaded': True,
        'model_path': MODEL_PATH,
        'classes': model.names,
        'num_classes': len(model.names)
    })

@app.route('/api/reload-model', methods=['POST'])
def reload_model():
    """Reload the model"""
    load_model()
    if model is None:
        return jsonify({'success': False, 'error': 'Failed to load model'}), 500
    return jsonify({'success': True, 'message': 'Model reloaded successfully'})

if __name__ == '__main__':
    print("\n" + "="*60)
    print("Traffic Detection Web Application")
    print("="*60)
    
    if model is not None:
        print(f"\nModel loaded: {MODEL_PATH}")
        print(f"Classes: {model.names}")
        print(f"\nServer starting at http://localhost:5000")
    else:
        print("\nWARNING: Model not loaded!")
        print(f"Please train the model first by running: python train.py")
        print(f"Expected model path: {MODEL_PATH}")
        print("\nServer will start but detection will not work until model is loaded.")
    
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
