"""
Update Class Names in Trained YOLO Model

This script modifies the class names in a trained YOLO checkpoint file
without retraining. Useful for:
- Replacing generic names (class_0, class_1) with descriptive names
- Fixing typos in class names
- Translating class names to different languages

WARNING: This overwrites the original best.pt file!
Make a backup before running: cp best.pt best_backup.pt

Usage:
    python update_model_classes.py
    
After running:
    1. Restart Flask app: python app.py
    2. OR call reload endpoint: POST /api/reload-model
"""

import torch  # PyTorch - used to load/save YOLO checkpoints

# ============================================================================
# LOAD MODEL CHECKPOINT
# ============================================================================

# Load the trained model checkpoint
# YOLO models are PyTorch objects saved with torch.save()
checkpoint = torch.load(
    'best.pt',              # Path to model file
    map_location='cpu',     # Load to CPU (works on machines without GPU)
    weights_only=False      # Load full checkpoint (not just weights)
)                           # Required to access class names and metadata
                            # WARNING: Only use with trusted models!

# ============================================================================
# DEFINE NEW CLASS NAMES
# ============================================================================

# Map class IDs to descriptive names
# IMPORTANT: Order must match training data!
# Class 0 = first class in training dataset, etc.
new_names = {
    0: 'Car',                  # Four-wheeled vehicles
    1: 'Number Plate',         # Vehicle license plates
    2: 'Blur Number Plate',    # Blurred/obscured plates (privacy)
    3: 'Two Wheeler',          # Motorcycles, scooters, bicycles
    4: 'Auto',                 # Auto-rickshaws, tuk-tuks
    5: 'Bus',                  # Large passenger vehicles
    6: 'Truck'                 # Cargo/delivery trucks
}

# ============================================================================
# UPDATE CHECKPOINT WITH NEW NAMES
# ============================================================================

# YOLO checkpoints store class names in multiple locations
# depending on version and training framework.
# We update all possible locations to ensure compatibility.

# Location 1: Model object's names attribute
if 'model' in checkpoint:
    if hasattr(checkpoint['model'], 'names'):
        checkpoint['model'].names = new_names
        print("✓ Updated checkpoint['model'].names")
    
    # Location 2: Nested model object (some YOLO versions)
    if hasattr(checkpoint['model'], 'model') and hasattr(checkpoint['model'].model, 'names'):
        checkpoint['model'].model.names = new_names
        print("✓ Updated checkpoint['model'].model.names")

# Location 3: Top-level names key in checkpoint dict
# This is the most reliable location for Ultralytics YOLO
if 'names' in checkpoint:
    checkpoint['names'] = new_names
    print("✓ Updated checkpoint['names']")

# ============================================================================
# SAVE UPDATED MODEL
# ============================================================================

# Overwrite original model file with updated checkpoint
# WARNING: Original file is replaced! Make backup first!
torch.save(checkpoint, 'best.pt')

# ============================================================================
# CONFIRMATION MESSAGE
# ============================================================================

print("\n" + "="*60)
print("✅ Model class names updated successfully!")
print("="*60)
print(f"\nNew classes: {new_names}")
print("\nNext steps:")
print("1. Restart the Flask app: python app.py")
print("2. OR call reload endpoint: curl -X POST http://localhost:5000/api/reload-model")
print("\nThe detection API will now return descriptive class names instead of generic ones.")
print("="*60 + "\n")
