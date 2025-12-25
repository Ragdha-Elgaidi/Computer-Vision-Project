"""
Flask Web Application for Traffic Detection
Provides REST API and web interface for traffic object detection
"""

# ============================================================================
# IMPORTS
# ============================================================================

# Flask framework - web server and routing
from flask import Flask, render_template, request, jsonify, send_file

# Security - sanitizes uploaded filenames to prevent path traversal attacks
from werkzeug.utils import secure_filename

# File system operations
import os

# OpenCV - video/image processing and reading frames
import cv2

# NumPy - array operations for image data
import numpy as np

# YOLO - object detection model from Ultralytics
from ultralytics import YOLO

# Datetime - generates timestamps for unique filenames
from datetime import datetime

# Base64 - encodes images as strings for JSON responses
import base64

# BytesIO - in-memory file buffer for image encoding
from io import BytesIO

# PIL/Pillow - image format conversion for base64 encoding
from PIL import Image

# ============================================================================
# FLASK APPLICATION SETUP
# ============================================================================

app = Flask(__name__)

# Folder for temporary uploaded files (cleaned up after processing)
app.config['UPLOAD_FOLDER'] = 'uploads'

# Folder for processed results (annotated images/videos)
app.config['RESULTS_FOLDER'] = 'results'

# Maximum upload size - prevents DoS attacks via huge files
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB

# Whitelist of allowed file extensions for security
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'mp4', 'avi', 'mov', 'mkv'}

# Create necessary folders if they don't exist
# exist_ok=True prevents errors if folders already present
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['RESULTS_FOLDER'], exist_ok=True)

# ============================================================================
# MODEL LOADING
# ============================================================================

# Path to trained YOLO model weights
# This file contains:
# - Model architecture
# - Trained weights
# - Class names
# - Training metadata
MODEL_PATH = 'best.pt'

# Global model variable - loaded once at startup and shared across all requests
# Avoids reloading model for each detection (expensive operation)
model = None

def load_model():
    """Load the trained YOLO model into memory
    
    This function:
    1. Checks if model file exists
    2. Loads model using Ultralytics YOLO API
    3. Sets global model variable for use by detection functions
    
    Can be called again to reload model after updating weights
    """
    global model
    try:
        if os.path.exists(MODEL_PATH):
            # Load YOLO model from checkpoint file
            model = YOLO(MODEL_PATH)
            print(f"Model loaded successfully from {MODEL_PATH}")
        else:
            # Model file not found - user needs to train or copy model
            print(f"Model not found at {MODEL_PATH}. Please train the model first.")
            model = None
    except Exception as e:
        # Catch errors like corrupted model file, missing dependencies
        print(f"Error loading model: {e}")
        model = None

# Load model immediately when application starts
load_model()

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def allowed_file(filename):
    """Check if uploaded file has an allowed extension
    
    Security measure to prevent uploading executable files or
    unsupported formats that could cause processing errors.
    
    Args:
        filename: Name of uploaded file
        
    Returns:
        bool: True if extension is in ALLOWED_EXTENSIONS, False otherwise
        
    Example:
        allowed_file('traffic.mp4') -> True
        allowed_file('virus.exe') -> False
    """
    # Check if filename has extension and extension is in whitelist
    # rsplit('.', 1) splits from right: 'file.tar.gz' -> ['file.tar', 'gz']
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def is_video_file(filename):
    """Determine if file is a video (vs image)
    
    Used to route to appropriate detection function:
    - Videos: frame-by-frame processing
    - Images: single inference
    
    Args:
        filename: Name of file
        
    Returns:
        bool: True if video format, False otherwise
    """
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in {'mp4', 'avi', 'mov', 'mkv'}

# ============================================================================
# DETECTION FUNCTIONS
# ============================================================================

def detect_objects_image(image_path, confidence=0.5):
    """Run YOLO object detection on a single image
    
    Process:
    1. Load image and run inference
    2. Draw bounding boxes and labels on image
    3. Extract detection metadata (class, confidence, bbox)
    
    Args:
        image_path: Path to image file on disk
        confidence: Detection threshold (0.0-1.0)
                   Objects below this confidence are filtered out
    
    Returns:
        tuple: (annotated_image, detections_list)
               - annotated_image: RGB numpy array with drawn boxes
               - detections_list: List of dicts with detection info
               Returns (None, error_message) on failure
    """
    # Safety check - model must be loaded
    if model is None:
        return None, "Model not loaded"
    
    try:
        # Run YOLO inference on image
        # Returns list of Results objects (one per image)
        results = model(image_path, conf=confidence)
        
        # Get first result (single image)
        result = results[0]
        
        # Generate annotated image with bounding boxes and labels
        # Returns numpy array in BGR format (OpenCV convention)
        annotated_img = result.plot()
        
        # Convert BGR to RGB for PIL/web display
        # OpenCV uses BGR, but browsers and PIL expect RGB
        annotated_img_rgb = cv2.cvtColor(annotated_img, cv2.COLOR_BGR2RGB)
        
        # Extract detection information for JSON response
        detections = []
        for box in result.boxes:
            detection = {
                'class': result.names[int(box.cls[0])],      # Class name (e.g., "Car")
                'confidence': float(box.conf[0]),            # Confidence score (0-1)
                'bbox': box.xyxy[0].tolist()                 # [x1, y1, x2, y2] coordinates
            }
            detections.append(detection)
        
        return annotated_img_rgb, detections
    
    except Exception as e:
        # Catch errors like corrupted image, unsupported format
        return None, f"Error during detection: {str(e)}"

def detect_objects_video(video_path, confidence=0.5, output_path=None):
    """Run YOLO object detection on video frames
    
    Process:
    1. Open video file and read properties (width, height, fps)
    2. Create output video writer with same properties
    3. Loop through frames:
       - Run YOLO inference on each frame
       - Draw bounding boxes
       - Write annotated frame to output video
       - Collect detection metadata
    4. Save complete annotated video
    
    Args:
        video_path: Path to input video file
        confidence: Detection threshold (0.0-1.0)
        output_path: Path where annotated video will be saved
    
    Returns:
        tuple: (output_path, all_detections)
               - output_path: Path to saved annotated video
               - all_detections: List of per-frame detection data
               Returns (None, error_message) on failure
    
    Note:
        Video processing is CPU-intensive. For faster processing,
        use GPU-enabled OpenCV and CUDA-enabled PyTorch.
    """
    # Safety check - model must be loaded
    if model is None:
        return None, "Model not loaded"
    
    try:
        # Open video file for reading
        cap = cv2.VideoCapture(video_path)
        
        # Validate video opened successfully
        if not cap.isOpened():
            return None, "Failed to open video file. File may be corrupted or unsupported format."
        
        # Read video properties to replicate in output
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))    # Frame width in pixels
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))  # Frame height in pixels
        fps = int(cap.get(cv2.CAP_PROP_FPS))              # Frames per second
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))  # Total frame count
        
        # Validate video properties (corrupt videos may return 0)
        if width == 0 or height == 0 or fps == 0:
            cap.release()
            return None, "Invalid video properties. Video may be corrupted."
        
        # Set up video writer for output
        # Try H.264 codec first (best browser compatibility)
        fourcc = cv2.VideoWriter_fourcc(*'avc1')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        # If H.264 fails, fallback to mp4v codec
        if not out.isOpened():
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        # Check if video writer initialized successfully
        if not out.isOpened():
            cap.release()
            return None, "Failed to initialize video writer. Codec not available or invalid output path."
        
        frame_count = 0
        all_detections = []  # Store detections for all frames
        
        # Process video frame by frame
        while cap.isOpened():
            # Read next frame
            ret, frame = cap.read()
            
            # Break if no more frames (end of video)
            if not ret:
                break
            
            # Run YOLO inference on current frame
            # verbose=False suppresses per-frame console output
            results = model(frame, conf=confidence, verbose=False)
            
            # Get annotated frame with bounding boxes drawn
            annotated_frame = results[0].plot()
            
            # Write annotated frame to output video
            out.write(annotated_frame)
            
            # Collect detection info for this frame
            frame_detections = []
            for box in results[0].boxes:
                detection = {
                    'class': results[0].names[int(box.cls[0])],  # Class name
                    'confidence': float(box.conf[0]),            # Confidence
                    'bbox': box.xyxy[0].tolist()                 # Bounding box
                }
                frame_detections.append(detection)
            
            # Store frame number and its detections
            all_detections.append({
                'frame': frame_count,
                'detections': frame_detections
            })
            
            frame_count += 1
            
            # Print progress every 30 frames to avoid console spam
            if frame_count % 30 == 0:
                print(f"Processed {frame_count}/{total_frames} frames...")
        
        # Release video resources
        cap.release()
        out.release()
        cv2.destroyAllWindows()  # Ensure cleanup
        
        # Verify output file was created and is not empty
        if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
            return None, "Video processing failed. Output file not created or is empty."
        
        print(f"Video processing complete! {frame_count} frames processed.")
        print(f"Output saved to: {output_path}")
        return output_path, all_detections
    
    except Exception as e:
        # Catch errors like codec issues, disk space, corrupted frames
        return None, f"Error during video detection: {str(e)}"

# ============================================================================
# FLASK ROUTES (API ENDPOINTS)
# ============================================================================

@app.route('/')
def index():
    """Serve main HTML page
    
    Returns:
        Rendered index.html template with upload form and results display
    """
    return render_template('index.html')

@app.route('/api/detect', methods=['POST'])
def detect():
    """Main detection API endpoint - processes uploaded images/videos
    
    Request:
        POST multipart/form-data
        - file: Image or video file (binary)
        - confidence: Detection threshold (optional, default 0.5)
    
    Response:
        JSON with detection results:
        
        For images:
        {
            "success": true,
            "type": "image",
            "image": "data:image/jpeg;base64,...",  // Base64 encoded
            "result_url": "/results/result_...",
            "detections": [{"class": "Car", "confidence": 0.95, ...}],
            "num_detections": 3
        }
        
        For videos:
        {
            "success": true,
            "type": "video",
            "result_url": "/results/result_...",
            "detections": [{"frame": 0, "detections": [...]}],
            "total_frames": 150
        }
        
        On error:
        {
            "success": false,
            "error": "Error message"
        }
    """
    # Check if model is loaded before processing
    if model is None:
        return jsonify({
            'success': False,
            'error': 'Model not loaded. Please train the model first using train.py'
        }), 500
    
    # Validate file was uploaded in request
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    # Check file was actually selected (not empty)
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'}), 400
    
    # Validate file extension is in whitelist
    if not allowed_file(file.filename):
        return jsonify({'success': False, 'error': 'File type not allowed'}), 400
    
    # Get confidence threshold from form data (default 0.5)
    confidence = float(request.form.get('confidence', 0.5))
    
    # Generate unique filename to prevent collisions
    # Format: YYYYMMDD_HHMMSS_originalname.ext
    filename = secure_filename(file.filename)  # Remove dangerous characters
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    unique_filename = f"{timestamp}_{filename}"
    upload_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
    
    # Save uploaded file temporarily
    file.save(upload_path)
    
    try:
        # Route to video or image processing based on file type
        if is_video_file(filename):
            # === VIDEO PROCESSING ===
            
            # Generate output filename with .mp4 extension for browser compatibility
            result_filename = f"result_{timestamp}_{os.path.splitext(filename)[0]}.mp4"
            result_path = os.path.join(app.config['RESULTS_FOLDER'], result_filename)
            
            # Run video detection (frame-by-frame processing)
            output_path, detections = detect_objects_video(upload_path, confidence, result_path)
            
            # Check for processing errors
            if output_path is None:
                return jsonify({'success': False, 'error': detections}), 500
            
            # Return video URL and per-frame detection data
            return jsonify({
                'success': True,
                'type': 'video',
                'result_url': f'/results/{result_filename}',  # Download/stream URL
                'detections': detections,                     # Frame-by-frame data
                'total_frames': len(detections)               # Total processed frames
            })
        
        else:
            # === IMAGE PROCESSING ===
            
            # Run image detection (single inference)
            annotated_img, detections = detect_objects_image(upload_path, confidence)
            
            # Check for processing errors
            if annotated_img is None:
                return jsonify({'success': False, 'error': detections}), 500
            
            # Save annotated image to results folder
            result_filename = f"result_{unique_filename}"
            result_path = os.path.join(app.config['RESULTS_FOLDER'], result_filename)
            
            # Convert RGB back to BGR for OpenCV saving
            annotated_img_bgr = cv2.cvtColor(annotated_img, cv2.COLOR_RGB2BGR)
            cv2.imwrite(result_path, annotated_img_bgr)
            
            # Convert image to base64 for immediate display in frontend
            # Avoids additional HTTP request for image
            pil_img = Image.fromarray(annotated_img)
            buffered = BytesIO()  # In-memory buffer
            pil_img.save(buffered, format="JPEG")
            img_str = base64.b64encode(buffered.getvalue()).decode()
            
            # Return base64 image, download URL, and detection metadata
            return jsonify({
                'success': True,
                'type': 'image',
                'image': f'data:image/jpeg;base64,{img_str}',  # For immediate display
                'result_url': f'/results/{result_filename}',   # For download
                'detections': detections,                      # Detection list
                'num_detections': len(detections)              # Count
            })
    
    except Exception as e:
        # Catch any unexpected errors during processing
        return jsonify({'success': False, 'error': str(e)}), 500
    
    finally:
        # OPTIONAL: Clean up uploaded file to save disk space
        # Comment out the lines below if you want to keep original uploads
        # Processed results are always kept in results/ folder
        pass
        
        # Uncomment to enable automatic cleanup:
        # if os.path.exists(upload_path):
        #     os.remove(upload_path)

@app.route('/results/<filename>')
def get_result(filename):
    """Serve processed result files (images/videos)
    
    This endpoint allows downloading or streaming processed files.
    Flask automatically sets correct MIME type based on extension.
    
    Args:
        filename: Name of file in results folder
        
    Returns:
        File response with appropriate MIME type:
        - video/mp4 for .mp4 files
        - video/x-msvideo for .avi files
        - image/* for image files (auto-detected)
    
    Example:
        GET /results/result_20251225_120000_traffic.mp4
    """
    file_path = os.path.join(app.config['RESULTS_FOLDER'], filename)
    
    # Set explicit MIME type for video files (browser compatibility)
    if filename.endswith('.mp4'):
        return send_file(file_path, mimetype='video/mp4')
    elif filename.endswith('.avi'):
        return send_file(file_path, mimetype='video/x-msvideo')
    else:
        # For images, Flask auto-detects MIME type
        return send_file(file_path)

@app.route('/api/model-info')
def model_info():
    """Get information about loaded YOLO model
    
    Used by frontend to:
    - Check if model is loaded before allowing uploads
    - Display available classes
    - Show model status indicator
    
    Returns:
        JSON:
        If loaded:
        {
            "loaded": true,
            "model_path": "best.pt",
            "classes": {0: "Car", 1: "Truck", ...},
            "num_classes": 7
        }
        
        If not loaded:
        {
            "loaded": false,
            "message": "Model not loaded. Please train the model first."
        }
    """
    if model is None:
        return jsonify({
            'loaded': False,
            'message': 'Model not loaded. Please train the model first.'
        })
    
    return jsonify({
        'loaded': True,
        'model_path': MODEL_PATH,           # Path where model was loaded from
        'classes': model.names,             # Class ID -> name mapping
        'num_classes': len(model.names)     # Total number of classes
    })

@app.route('/api/reload-model', methods=['POST'])
def reload_model():
    """Reload YOLO model from disk
    
    Use cases:
    - After training new model
    - After updating class names with update_model_classes.py
    - After replacing best.pt file
    
    This allows hot-reloading without restarting Flask server.
    
    Returns:
        JSON:
        Success:
        {
            "success": true,
            "message": "Model reloaded successfully"
        }
        
        Failure:
        {
            "success": false,
            "error": "Failed to load model"
        }
    """
    load_model()  # Call global load_model function
    
    if model is None:
        return jsonify({'success': False, 'error': 'Failed to load model'}), 500
    
    return jsonify({'success': True, 'message': 'Model reloaded successfully'})

# ============================================================================
# APPLICATION STARTUP
# ============================================================================

if __name__ == '__main__':
    # Print startup banner with model status information
    print("\n" + "="*60)
    print("Traffic Detection Web Application")
    print("="*60)
    
    if model is not None:
        # Model loaded successfully - show details
        print(f"\nModel loaded: {MODEL_PATH}")
        print(f"Classes: {model.names}")
        print(f"\nServer starting at http://localhost:5000")
    else:
        # Model not loaded - show warning but start server anyway
        # This allows using /api/reload-model endpoint later
        print("\nWARNING: Model not loaded!")
        print(f"Please train the model first by running: python train.py")
        print(f"Expected model path: {MODEL_PATH}")
        print("\nServer will start but detection will not work until model is loaded.")
    
    print("="*60 + "\n")
    
    # Start Flask development server
    # WARNING: For production, use WSGI server (Gunicorn, uWSGI, etc.)
    app.run(
        debug=True,         # Auto-reload on code changes, detailed error pages
        host='0.0.0.0',     # Listen on all network interfaces (allows LAN access)
        port=5000           # Default Flask port
    )
