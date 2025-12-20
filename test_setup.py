"""
Quick Test Script - Verify Installation
Run this to check if everything is set up correctly
"""

import sys

def test_imports():
    """Test if all required packages are installed"""
    print("Testing imports...")
    errors = []
    
    try:
        import flask
        print("✓ Flask installed")
    except ImportError:
        errors.append("Flask")
        print("✗ Flask NOT installed")
    
    try:
        import cv2
        print("✓ OpenCV installed")
    except ImportError:
        errors.append("OpenCV")
        print("✗ OpenCV NOT installed")
    
    try:
        from ultralytics import YOLO
        print("✓ Ultralytics (YOLOv8) installed")
    except ImportError:
        errors.append("Ultralytics")
        print("✗ Ultralytics NOT installed")
    
    try:
        import torch
        print(f"✓ PyTorch installed (CUDA available: {torch.cuda.is_available()})")
    except ImportError:
        errors.append("PyTorch")
        print("✗ PyTorch NOT installed")
    
    try:
        import numpy
        print("✓ NumPy installed")
    except ImportError:
        errors.append("NumPy")
        print("✗ NumPy NOT installed")
    
    try:
        from PIL import Image
        print("✓ Pillow installed")
    except ImportError:
        errors.append("Pillow")
        print("✗ Pillow NOT installed")
    
    return errors

def test_files():
    """Test if required files and directories exist"""
    print("\nTesting file structure...")
    import os
    errors = []
    
    required_files = [
        'app.py',
        'train.py',
        'requirements.txt',
        'Traffic Dataset/traffic.yaml',
        'templates/index.html',
        'static/css/style.css',
        'static/js/main.js'
    ]
    
    for file_path in required_files:
        if os.path.exists(file_path):
            print(f"✓ {file_path}")
        else:
            print(f"✗ {file_path} NOT FOUND")
            errors.append(file_path)
    
    required_dirs = [
        'Traffic Dataset/images/train',
        'Traffic Dataset/images/val',
        'Traffic Dataset/labels/train',
        'Traffic Dataset/labels/val'
    ]
    
    for dir_path in required_dirs:
        if os.path.isdir(dir_path):
            # Count files
            import glob
            files = glob.glob(f"{dir_path}/*")
            print(f"✓ {dir_path} ({len(files)} files)")
        else:
            print(f"✗ {dir_path} NOT FOUND")
            errors.append(dir_path)
    
    return errors

def test_model():
    """Test if trained model exists"""
    print("\nTesting model...")
    import os
    
    model_path = 'runs/train/traffic_detection/weights/best.pt'
    if os.path.exists(model_path):
        print(f"✓ Trained model found: {model_path}")
        return []
    else:
        print(f"✗ Model not found: {model_path}")
        print("  You need to train the model first: python train.py")
        return ['Model']

def main():
    print("="*60)
    print("Traffic Detection System - Installation Test")
    print("="*60)
    print()
    
    all_errors = []
    
    # Test imports
    import_errors = test_imports()
    all_errors.extend(import_errors)
    
    # Test files
    file_errors = test_files()
    all_errors.extend(file_errors)
    
    # Test model
    model_errors = test_model()
    all_errors.extend(model_errors)
    
    print("\n" + "="*60)
    if not all_errors:
        print("SUCCESS! All tests passed!")
        print("="*60)
        print("\nYou can now:")
        if 'Model' in model_errors:
            print("1. Train the model: python train.py")
            print("2. Run the app: python app.py")
        else:
            print("Run the app: python app.py")
    else:
        print("ISSUES FOUND!")
        print("="*60)
        print("\nMissing components:")
        for error in all_errors:
            print(f"  - {error}")
        
        if import_errors:
            print("\nTo install missing packages:")
            print("  pip install -r requirements.txt")
        
        print("\nPlease fix the issues above and run this test again.")
    
    print("="*60)

if __name__ == "__main__":
    main()
