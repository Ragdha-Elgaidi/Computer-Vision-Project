# 🚦 Traffic Detection Web Application

An AI-powered traffic object detection system using **YOLOv8**, featuring a modern web interface for real-time image and video analysis. Built with Flask, this application provides an intuitive way to detect and classify various traffic objects including vehicles, number plates, and more.

![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![Flask](https://img.shields.io/badge/flask-3.1.2-green.svg)
![YOLOv8](https://img.shields.io/badge/YOLOv8-ultralytics-orange.svg)
![OpenCV](https://img.shields.io/badge/OpenCV-4.12-red.svg)

## ✨ Features

### 🤖 AI-Powered Detection

- **YOLOv8 Model**: State-of-the-art object detection using YOLOv8 nano variant
- **7 Object Classes**: Car, Number Plate, Blur Number Plate, Two Wheeler, Auto, Bus, Truck
- **Real-time Processing**: Fast inference (~60-90ms per image)
- **High Accuracy**: Trained on 738 images with validation on 185 images

### 🖼️ Image & Video Support

- **Image Analysis**: Upload JPG, PNG, GIF, BMP formats
- **Video Processing**: Support for MP4, AVI, MOV, MKV formats
- **Batch Processing**: Handle multiple detections efficiently
- **Annotated Results**: Download processed images/videos with bounding boxes

### 🎨 Modern Web Interface

- **Responsive Design**: Works seamlessly on desktop and mobile
- **Drag & Drop Upload**: Easy file uploading
- **Adjustable Confidence**: Fine-tune detection sensitivity (0.1-1.0)
- **Real-time Statistics**: View detection counts and metrics
- **Beautiful UI**: Modern gradient design with smooth animations

### 📊 Detection Features

- **Bounding Boxes**: Visual representation of detected objects
- **Class Labels**: Clear identification of object types
- **Confidence Scores**: Shows detection certainty
- **Detection Counts**: Summary statistics for each class

## 🗂️ Project Structure

```
Computer-Vision-Project/
├── 📁 Traffic Dataset/           # YOLO-format training dataset
│   ├── images/                  # Training, validation, test images
│   │   ├── train/              # 738 training images
│   │   ├── val/                # 185 validation images
│   │   └── test/
│   ├── labels/                 # YOLO format annotations
│   │   ├── train/              # Training labels (.txt files)
│   │   └── val/                # Validation labels
│   └── data.yaml              # Dataset configuration
│
├── 📁 templates/                # HTML templates
│   └── index.html             # Main web interface
│
├── 📁 static/                   # Static web assets
│   ├── css/
│   │   └── style.css          # Modern responsive styling
│   └── js/
│       └── main.js            # Frontend JavaScript logic
│
├── 📁 uploads/                  # Temporary upload folder
├── 📁 results/                  # Processed results storage
│
├── 📄 Traffic_Detection_Training.ipynb  # Jupyter notebook for training
├── 📄 app.py                   # Flask web application
├── 📄 best.pt                  # Trained YOLOv8 model (6.2 MB)
├── 📄 update_model_classes.py  # Utility to update class names
├── 📄 test_setup.py            # Setup verification script
└── 📄 README.md                # This file
```

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+** (Python 3.8+ should work)
- **pip** (Python package manager)
- **GPU** (optional, recommended for faster inference)
- **Trained Model**: `best.pt` file (included in project)
- 4GB+ RAM
- 10GB+ free disk space

### Installation

1. **Clone or navigate to the project directory**

   ```bash
   cd "Computer-Vision-Project"
   ```

2. **Install dependencies**
   ```bash
   pip install flask ultralytics opencv-python pillow werkzeug
   ```

### Running the Web Application

Start the Flask web server:

```bash
python app.py
```

The application will be available at: **http://localhost:5000**

**You'll see:**

```
============================================================
Traffic Detection Web Application
============================================================

Model loaded: best.pt
Classes: {0: 'Car', 1: 'Number Plate', 2: 'Blur Number Plate',
          3: 'Two Wheeler', 4: 'Auto', 5: 'Bus', 6: 'Truck'}

Server starting at http://localhost:5000
============================================================
```

## 💻 Using the Web Interface

1. **Open your browser** and go to http://localhost:5000

2. **Upload File**

   - Click "Choose File" button
   - Select an image (JPG, PNG, GIF, BMP) or video (MP4, AVI, MOV)
   - File size limit: 100MB

3. **Adjust Settings**

   - Use the confidence threshold slider (default: 0.50)
   - Range: 0.10 (detect more) to 1.00 (detect only high-confidence)
   - Recommended: 0.40-0.60 for best results

4. **Start Detection**

   - Click "Start Detection" button
   - Wait for processing (typically 1-2 seconds for images)

5. **View Results**
   - See annotated image/video with bounding boxes
   - Review detection statistics by class
   - Check individual detection details with confidence scores
   - Download processed results

## 🎓 Training Your Own Model

### Option 1: Google Colab (Recommended)

1. Open `Traffic_Detection_Training.ipynb` in Google Colab
2. Enable GPU: Runtime → Change runtime type → GPU (T4)
3. Run all cells sequentially
4. Download `best.pt` after training completes
5. Place in project root directory

### Option 2: Kaggle

1. Upload `Traffic_Detection_Training.ipynb` to Kaggle
2. Add dataset: "Traffic Vehicles Object Detection"
3. Enable GPU accelerator
4. Run all cells
5. Download `best.pt` from output

### Option 3: Local Training

**Requirements:**

- CUDA-capable GPU (recommended)
- 8GB+ GPU memory
- 30-60 minutes training time

**Steps:**

1. Ensure dataset is in `Traffic Dataset/` folder
2. Open and run `Traffic_Detection_Training.ipynb` in Jupyter
3. Or create a training script and run it
4. Model will be saved to `runs/train/traffic_detection/weights/best.pt`

## 🔧 Configuration

### Update Class Names

To change detection class names, edit `update_model_classes.py`:

```python
new_names = {
    0: 'Car',
    1: 'Number Plate',
    2: 'Blur Number Plate',
    3: 'Two Wheeler',
    4: 'Auto',
    5: 'Bus',
    6: 'Truck'
}
```

Then run:

```bash
python update_model_classes.py
```

Restart the Flask app to see changes.

## 🔧 API Endpoints

### `POST /api/detect`

Detect objects in uploaded image or video

**Request:**

- `file`: Image or video file (multipart/form-data)
- `confidence`: Confidence threshold (0.1-1.0, default: 0.5)

**Response (Image):**

```json
{
  "success": true,
  "type": "image",
  "image": "data:image/jpeg;base64,...",
  "result_url": "/results/result_20251220_123456_image.jpg",
  "detections": [
    {
      "class": "Car",
      "confidence": 0.95,
      "bbox": [100, 200, 400, 500]
    }
  ],
  "num_detections": 5
}
```

**Response (Video):**

```json
{
  "success": true,
  "type": "video",
  "result_url": "/results/result_20251220_123456_video.mp4",
  "detections": [...],
  "total_frames": 120
}
```

### `GET /api/model-info`

Get information about the loaded model

**Response:**

```json
{
  "loaded": true,
  "model_path": "best.pt",
  "classes": {
    "0": "Car",
    "1": "Number Plate",
    "2": "Blur Number Plate",
    "3": "Two Wheeler",
    "4": "Auto",
    "5": "Bus",
    "6": "Truck"
  },
  "num_classes": 7
}
```

### `POST /api/reload-model`

Reload the model (useful after retraining)

**Response:**

```json
{
  "success": true,
  "message": "Model reloaded successfully"
}
```

### `GET /results/<filename>`

Serve processed result files (images/videos)

## 📊 Detection Classes

The model detects 7 traffic-related objects:

| Class                      | Description              | Use Case                      |
| -------------------------- | ------------------------ | ----------------------------- |
| **Car** 🚗                 | Passenger vehicles       | Traffic monitoring, counting  |
| **Number Plate** 🔢        | Vehicle license plates   | Registration tracking         |
| **Blur Number Plate** 🔢💫 | Obscured plates          | Privacy detection             |
| **Two Wheeler** 🏍️         | Motorcycles, scooters    | Two-wheeler traffic analysis  |
| **Auto** 🛺                | Auto rickshaws           | Public transport monitoring   |
| **Bus** 🚌                 | Large passenger vehicles | Public transit tracking       |
| **Truck** 🚚               | Heavy vehicles           | Commercial vehicle monitoring |

## 📈 Model Performance

**Training Statistics:**

- Training Images: 738
- Validation Images: 185
- Epochs: 100
- Model Size: 6.2 MB (YOLOv8n)
- Inference Speed: ~60-90ms per image (CPU)
- Classes: 7 traffic objects

**Expected Metrics:**

- mAP@50: 70-80% (varies by class)
- Precision: 75-85%
- Recall: 70-80%
- F1-Score: 72-82%

## 🛠️ Customization

### Modify Confidence Threshold in Code

Edit `app.py`:

```python
def detect_objects_image(image_path, confidence=0.5):  # Change default here
```

### Change Model Path

Edit `app.py`:

```python
MODEL_PATHS = [
    'best.pt',  # Root directory
    'your/custom/path/best.pt',  # Add custom path
    'runs/train/traffic_detection/weights/best.pt'
]
```

### Adjust Upload Limits

Edit `app.py`:

```python
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB (change as needed)
```

### Add New Classes

1. Retrain model with new classes in dataset
2. Update `update_model_classes.py` with new class names
3. Run: `python update_model_classes.py`
4. Restart Flask app

## 📱 Web Interface Features

### Design Highlights

- 🎨 Modern gradient background (purple-blue)
- 📱 Fully responsive (mobile, tablet, desktop)
- 🌗 Clean card-based layout
- ⚡ Smooth animations and transitions
- 📊 Real-time statistics visualization
- 🔄 Loading indicators for better UX

### User Experience

- Drag & drop file upload
- Instant model status checking
- Adjustable confidence slider with live value
- Detailed detection results
- Download processed files
- "New Detection" button for quick reset

## 🐛 Troubleshooting

### Model Not Loading

**Problem:** "Model not loaded" error

**Solutions:**

- Ensure `best.pt` exists in project root
- Check file permissions
- Verify model file is not corrupted (should be ~6.2 MB)
- Try running: `python update_model_classes.py`

### Upload Folder Error

**Problem:** `FileNotFoundError: [Errno 2] No such file or directory: 'uploads\...'`

**Solution:**

```bash
mkdir uploads
mkdir results
```

Or in Python (app.py already does this):

```python
os.makedirs('uploads', exist_ok=True)
os.makedirs('results', exist_ok=True)
```

### Port Already in Use

**Problem:** `Address already in use`

**Solutions:**

- Stop existing Flask process
- Change port in `app.py`: `app.run(port=5001)`
- Windows: `Get-Process | Where-Object {$_.ProcessName -like '*python*'} | Stop-Process -Force`

### Slow Detection Speed

**Optimizations:**

- Use GPU if available (CUDA)
- Reduce image resolution before upload
- Use YOLOv8n (nano) model
- Close other applications
- Upgrade hardware (GPU recommended)

### Poor Detection Quality

**Improvements:**

- Lower confidence threshold (0.5 → 0.3)
- Use better quality images
- Ensure good lighting
- Avoid blurry/low-resolution images
- Retrain with more diverse data

## 🚀 Deployment

### Local Development

Already configured! Just run `python app.py`

### Production Deployment

**Not recommended for production as-is.** For production:

1. Use production WSGI server:

   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 app:app
   ```

2. Use NGINX as reverse proxy
3. Enable HTTPS
4. Set up proper logging
5. Implement rate limiting
6. Add authentication if needed
7. Use cloud storage for uploads/results

### Cloud Deployment Options

- **Heroku**: Easy deployment with Procfile
- **AWS EC2**: Full control, GPU instances available
- **Google Cloud Run**: Serverless, auto-scaling
- **Azure App Service**: Managed platform
- **Docker**: Containerize for easy deployment

## 📚 Technologies Used

### Backend

- **Python 3.11+**: Programming language
- **Flask 3.1.2**: Web framework
- **Ultralytics**: YOLOv8 implementation
- **OpenCV 4.12**: Image processing
- **PyTorch 2.9**: Deep learning framework
- **Pillow**: Image manipulation

### Frontend

- **HTML5**: Structure
- **CSS3**: Modern styling with gradients
- **JavaScript**: Interactive functionality
- **Font**: Inter (Google Fonts)

### AI/ML

- **YOLOv8n**: Object detection model
- **CUDA**: GPU acceleration (optional)

## 📄 License

This project is provided as-is for educational and research purposes.

## 🤝 Contributing

Contributions welcome! Feel free to:

- Report bugs
- Suggest features
- Submit pull requests
- Improve documentation

## 📧 Support

For issues or questions:

1. Check the Troubleshooting section
2. Review existing issues
3. Create a new issue with details

## 🌟 Acknowledgments

- **Ultralytics**: YOLOv8 implementation
- **Dataset**: Traffic Vehicles Object Detection dataset
- **Flask**: Web framework
- **OpenCV**: Computer vision library

## 📝 Version History

### v1.0.0 (Current)

- ✅ YOLOv8 object detection
- ✅ Web interface with drag & drop
- ✅ Image and video support
- ✅ Real-time statistics
- ✅ Adjustable confidence threshold
- ✅ 7 traffic object classes
- ✅ Model class name customization
- ✅ REST API endpoints

---

**Made with ❤️ for Traffic Detection**

_Last Updated: December 20, 2025_
