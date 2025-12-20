"""
Update class names in the trained model
"""
import torch

# Load the model checkpoint with weights_only=False (trusted source)
checkpoint = torch.load('best.pt', map_location='cpu', weights_only=False)

# Update class names
new_names = {
    0: 'Car',
    1: 'Number Plate',
    2: 'Blur Number Plate',
    3: 'Two Wheeler',
    4: 'Auto',
    5: 'Bus',
    6: 'Truck'
}

# Update the names in the checkpoint
if 'model' in checkpoint:
    if hasattr(checkpoint['model'], 'names'):
        checkpoint['model'].names = new_names
    # Also update in the model's state if it exists
    if hasattr(checkpoint['model'], 'model') and hasattr(checkpoint['model'].model, 'names'):
        checkpoint['model'].model.names = new_names

# Update in the checkpoint dict as well
if 'names' in checkpoint:
    checkpoint['names'] = new_names

# Save the updated model
torch.save(checkpoint, 'best.pt')

print("✅ Model class names updated successfully!")
print(f"New classes: {new_names}")
print("\nRestart the Flask app to see the changes!")
