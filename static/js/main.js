/*
 * Traffic Detection System - Frontend JavaScript
 *
 * This file handles:
 * - File upload and validation
 * - Model status checking
 * - Detection request submission
 * - Results display and formatting
 * - User interactions (buttons, sliders)
 *
 * Architecture:
 * - Event-driven: Listens for user actions (file select, button clicks)
 * - Async/await: Non-blocking API requests
 * - DOM manipulation: Updates UI based on server responses
 */

// ============================================================================
// GLOBAL VARIABLES
// ============================================================================

// Store selected file for upload
// Type: File object from input element
let selectedFile = null;

// Store model information from server
// Type: {loaded: bool, classes: object, num_classes: int}
let modelInfo = null;

// ============================================================================
// PAGE INITIALIZATION
// ============================================================================

// Wait for DOM to be fully loaded before running initialization
// Ensures all HTML elements exist before JavaScript accesses them
document.addEventListener("DOMContentLoaded", () => {
  initializeApp(); // Log startup message
  setupEventListeners(); // Attach event handlers to UI elements
  checkModelStatus(); // Check if YOLO model is loaded on server
});

// ============================================================================
// INITIALIZATION FUNCTIONS
// ============================================================================

function initializeApp() {
  // Log startup message for debugging
  // Can be extended to load settings, check browser compatibility, etc.
  console.log("Traffic Detection System initialized");
}

function setupEventListeners() {
  // Attach event handlers to UI elements
  // Called once at page load

  // File input change event
  // Triggers when user selects file from file picker
  const fileInput = document.getElementById("fileInput");

  if (fileInput) {
    fileInput.addEventListener("change", handleFileSelect);
    console.log("File input event listener attached");
  } else {
    console.error("File input element not found!");
  }

  // Confidence slider input event
  // Updates display value in real-time as user drags slider
  const confidenceSlider = document.getElementById("confidenceSlider");

  if (confidenceSlider) {
    confidenceSlider.addEventListener("input", (e) => {
      // Format slider value (0.1-1.0) to 2 decimal places (e.g., "0.50")
      const valueDisplay = document.getElementById("confidenceValue");
      if (valueDisplay) {
        valueDisplay.textContent = parseFloat(e.target.value).toFixed(2);
      }
    });
    console.log("Confidence slider event listener attached");
  }
}

// ============================================================================
// MODEL STATUS CHECKING
// ============================================================================

async function checkModelStatus() {
  // Check if YOLO model is loaded on server
  // Updates status indicator in header (green dot = loaded, red = error)
  // Disables upload if model not available

  const statusElement = document.getElementById("modelStatus");

  try {
    // Make GET request to model info endpoint
    const response = await fetch("/api/model-info");
    const data = await response.json();

    if (data.loaded) {
      // SUCCESS: Model is loaded and ready
      // Show green indicator with class count
      statusElement.innerHTML = `
                <div class="status-indicator loaded"></div>
                <span>Model loaded: ${data.num_classes} classes</span>
            `;

      // Store model info globally for potential future use
      modelInfo = data;
    } else {
      // FAILURE: Model not loaded (needs training)
      // Show red indicator and error notification
      statusElement.innerHTML = `
                <div class="status-indicator error"></div>
                <span>Model not loaded</span>
            `;

      // Show popup notification to user
      showNotification(
        "Model not loaded. Please train the model first.",
        "error"
      );
    }
  } catch (error) {
    // NETWORK ERROR: Server offline or API endpoint not accessible
    // Show red indicator
    statusElement.innerHTML = `
            <div class="status-indicator error"></div>
            <span>Error checking model</span>
        `;

    // Log error to console for debugging
    console.error("Error checking model status:", error);
  }
}

// ============================================================================
// FILE HANDLING
// ============================================================================

function handleFileSelect(e) {
  // Called when user selects file from file picker
  // Updates UI to show selected filename and enable detect button

  // Get first selected file (input allows only one file)
  const file = e.target.files[0];

  // Early exit if no file selected (user cancelled)
  if (!file) return;

  // Store file globally for later upload
  selectedFile = file;

  // Update UI to show file info
  const fileInfo = document.getElementById("fileInfo");
  const fileName = document.getElementById("fileName");

  // Validate elements exist
  if (!fileInfo || !fileName) {
    console.error("File info elements not found!");
    return;
  }

  // Display filename to user
  fileName.textContent = file.name;

  // Show file info container (remove inline display:none)
  fileInfo.style.display = "flex";
  fileInfo.style.visibility = "visible";

  // Enable detect button (was disabled)
  const detectBtn = document.getElementById("detectBtn");
  if (detectBtn) {
    detectBtn.disabled = false;
  }

  // Log file details for debugging
  console.log("File selected:", file.name, file.type, file.size);
  console.log("File info displayed:", fileInfo.style.display);
}

function removeFile() {
  // Called when user clicks X button on file info
  // Resets file selection and disables detect button

  // Clear stored file
  selectedFile = null;

  // Reset file input (clears selection)
  document.getElementById("fileInput").value = "";

  // Hide file info display
  document.getElementById("fileInfo").style.display = "none";

  // Disable detect button
  document.getElementById("detectBtn").disabled = true;
}

// ============================================================================
// DETECTION WORKFLOW
// ============================================================================

async function detectObjects() {
  // Main detection function - sends file to server and displays results
  // Workflow:
  // 1. Validate file selected
  // 2. Show loading UI
  // 3. Send file + confidence to /api/detect
  // 4. Display results or error

  // Safety check - should never trigger (button disabled without file)
  if (!selectedFile) {
    showNotification("Please select a file first", "error");
    return;
  }

  // ========================================
  // STEP 1: Show loading UI
  // ========================================

  // Get references to UI elements
  const resultsSection = document.getElementById("resultsSection");
  const loadingContainer = document.getElementById("loadingContainer");
  const resultsDisplay = document.getElementById("resultsDisplay");
  const loadingDetail = document.getElementById("loadingDetail");

  // Show results section with loading spinner
  resultsSection.style.display = "block";
  loadingContainer.style.display = "block";
  resultsDisplay.style.display = "none"; // Hide results until processing completes

  // Auto-scroll page to results section
  resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });

  // ========================================
  // STEP 2: Set loading message based on file type
  // ========================================

  // Check if file is video (vs image)
  const isVideo = selectedFile.type.startsWith("video/");

  if (isVideo) {
    // Videos take longer - set appropriate message
    loadingDetail.textContent =
      "Processing video... This may take several minutes";
  } else {
    // Images are fast
    loadingDetail.textContent = "Analyzing image...";
  }

  // ========================================
  // STEP 3: Prepare and send API request
  // ========================================

  // Create FormData for multipart/form-data upload
  const formData = new FormData();

  // Add file (binary data)
  formData.append("file", selectedFile);

  // Add confidence threshold from slider
  formData.append(
    "confidence",
    document.getElementById("confidenceSlider").value
  );

  try {
    // Send POST request to detection endpoint
    const response = await fetch("/api/detect", {
      method: "POST",
      body: formData,
      // Note: Don't set Content-Type header - browser sets it automatically
      // with correct boundary for multipart data
    });

    // Parse JSON response
    const data = await response.json();

    // ========================================
    // STEP 4: Handle response
    // ========================================

    if (data.success) {
      // SUCCESS: Display results
      displayResults(data);
    } else {
      // SERVER ERROR: Show error message from server
      showNotification(data.error || "Detection failed", "error");
      resultsSection.style.display = "none"; // Hide results section
    }
  } catch (error) {
    // NETWORK ERROR: Server offline, timeout, CORS issue
    console.error("Error during detection:", error);
    showNotification("An error occurred during detection", "error");
    resultsSection.style.display = "none";
  }
}

// ============================================================================
// RESULTS DISPLAY
// ============================================================================

function displayResults(data) {
  // Display detection results in UI
  // Handles both images (base64) and videos (URL)

  // Get UI element references
  const loadingContainer = document.getElementById("loadingContainer");
  const resultsDisplay = document.getElementById("resultsDisplay");
  const imageResult = document.getElementById("imageResult");
  const videoResult = document.getElementById("videoResult");

  // Hide loading spinner, show results
  loadingContainer.style.display = "none";
  resultsDisplay.style.display = "block";

  // Route to appropriate display based on type
  if (data.type === "image") {
    // ========================================
    // IMAGE RESULTS
    // ========================================

    // Show image container, hide video
    imageResult.style.display = "block";
    videoResult.style.display = "none";

    // Set image source to base64 data URI
    // Format: data:image/jpeg;base64,/9j/4AAQSkZJRg...
    // Browser decodes and displays immediately (no additional request)
    const resultImage = document.getElementById("resultImage");
    resultImage.src = data.image;

    // Display statistics (total, unique classes, avg confidence)
    displayImageStats(data);

    // Display detection list (each detected object)
    displayDetectionDetails(data.detections);
  } else if (data.type === "video") {
    // ========================================
    // VIDEO RESULTS
    // ========================================

    // Show video container, hide image
    imageResult.style.display = "none";
    videoResult.style.display = "block";

    // Set video source to server URL
    // Browser will fetch video file separately
    const resultVideo = document.getElementById("resultVideo");
    resultVideo.src = data.result_url;

    // Display statistics (frames, total detections, unique classes)
    displayVideoStats(data);

    // Display aggregated detection summary (across all frames)
    displayVideoDetectionSummary(data.detections);
  }

  // Add grid layout class on desktop (side-by-side upload/results)
  if (window.innerWidth >= 1024) {
    document.querySelector(".main-content").classList.add("has-results");
  }
}

// ============================================================================
// STATISTICS DISPLAY
// ============================================================================

function displayImageStats(data) {
  // Calculate and display image detection statistics
  // Shows: Total detections, unique classes, average confidence

  const statsContainer = document.getElementById("detectionStats");

  // Count detections by class
  // Example: {"Car": 5, "Truck": 2} means 5 cars and 2 trucks detected
  const classCounts = {};
  data.detections.forEach((det) => {
    classCounts[det.class] = (classCounts[det.class] || 0) + 1;
  });

  // Calculate statistics
  const totalDetections = data.detections.length;
  const uniqueClasses = Object.keys(classCounts).length;

  // Calculate average confidence across all detections
  // Returns 0 if no detections
  const avgConfidence =
    data.detections.length > 0
      ? (
          (data.detections.reduce((sum, det) => sum + det.confidence, 0) /
            data.detections.length) *
          100
        ) // Convert to percentage
          .toFixed(1)
      : 0;

  // Generate stat cards HTML
  statsContainer.innerHTML = `
        <div class="stat-card">
            <span class="stat-value">${totalDetections}</span>
            <span class="stat-label">Total Detections</span>
        </div>
        <div class="stat-card">
            <span class="stat-value">${uniqueClasses}</span>
            <span class="stat-label">Unique Classes</span>
        </div>
        <div class="stat-card">
            <span class="stat-value">${avgConfidence}%</span>
            <span class="stat-label">Avg Confidence</span>
        </div>
    `;
}

function displayVideoStats(data) {
  // Calculate and display video detection statistics
  // Shows: Total frames, total detections, unique classes

  const statsContainer = document.getElementById("detectionStats");

  // Count total detections across all frames
  let totalDetections = 0;

  // Use Set to automatically deduplicate class names
  const allClasses = new Set();

  // Iterate through all frames
  data.detections.forEach((frame) => {
    totalDetections += frame.detections.length;

    // Add each detected class to set (duplicates ignored)
    frame.detections.forEach((det) => allClasses.add(det.class));
  });

  // Generate stat cards HTML
  statsContainer.innerHTML = `
        <div class="stat-card">
            <span class="stat-value">${data.total_frames}</span>
            <span class="stat-label">Total Frames</span>
        </div>
        <div class="stat-card">
            <span class="stat-value">${totalDetections}</span>
            <span class="stat-label">Total Detections</span>
        </div>
        <div class="stat-card">
            <span class="stat-value">${allClasses.size}</span>
            <span class="stat-label">Unique Classes</span>
        </div>
    `;
}

// ============================================================================
// DETECTION DETAILS DISPLAY
// ============================================================================

function displayDetectionDetails(detections) {
  // Display list of detected objects for images
  // Sorted by confidence (highest first)

  const detailsContainer = document.getElementById("detectionDetails");

  // Handle case with no detections
  if (detections.length === 0) {
    detailsContainer.innerHTML = `
            <h3>Detection Details</h3>
            <p style="color: var(--text-secondary); text-align: center; padding: 2rem;">
                No objects detected. Try adjusting the confidence threshold.
            </p>
        `;
    return;
  }

  // Sort detections by confidence (descending)
  // Create copy to avoid mutating original array
  const sortedDetections = [...detections].sort(
    (a, b) => b.confidence - a.confidence
  );

  // Generate HTML for each detection
  // Format: "1. Car - 95.3%"
  const detectionHTML = sortedDetections
    .map(
      (det, index) => `
        <div class="detection-item">
            <span class="detection-class">
                ${index + 1}. ${formatClassName(det.class)}
            </span>
            <span class="detection-confidence">
                ${(det.confidence * 100).toFixed(1)}%
            </span>
        </div>
    `
    )
    .join(""); // Combine array into single HTML string

  // Insert into container
  detailsContainer.innerHTML = `
        <h3>Detection Details</h3>
        <div class="detection-list">
            ${detectionHTML}
        </div>
    `;
}

function displayVideoDetectionSummary(frameDetections) {
  // Display aggregated detection summary for videos
  // Shows total count per class across all frames

  const detailsContainer = document.getElementById("detectionDetails");

  // Aggregate detections by class across all frames
  // Example: {"Car": 150, "Truck": 45} = 150 cars, 45 trucks total
  const classCounts = {};
  let totalDetections = 0;

  frameDetections.forEach((frame) => {
    frame.detections.forEach((det) => {
      classCounts[det.class] = (classCounts[det.class] || 0) + 1;
      totalDetections++;
    });
  });

  // Handle case with no detections
  if (totalDetections === 0) {
    detailsContainer.innerHTML = `
            <h3>Detection Summary</h3>
            <p style="color: var(--text-secondary); text-align: center; padding: 2rem;">
                No objects detected in video. Try adjusting the confidence threshold.
            </p>
        `;
    return;
  }

  // Sort classes by frequency (most common first)
  // Object.entries converts {"Car": 150} to [["Car", 150], ...]
  const sortedClasses = Object.entries(classCounts).sort((a, b) => b[1] - a[1]);

  // Generate HTML for each class
  // Format: "Car - 150 (65.2%)"
  const summaryHTML = sortedClasses
    .map(([className, count]) => {
      // Calculate percentage of total detections
      const percentage = ((count / totalDetections) * 100).toFixed(1);
      return `
            <div class="detection-item">
                <span class="detection-class">
                    ${formatClassName(className)}
                </span>
                <span class="detection-confidence">
                    ${count} (${percentage}%)
                </span>
            </div>
        `;
    })
    .join("");

  // Insert into container
  detailsContainer.innerHTML = `
        <h3>Detection Summary</h3>
        <div class="detection-list">
            ${summaryHTML}
        </div>
    `;
}

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

function formatClassName(className) {
  // Format class name for display
  // Converts: "number_plate" -> "Number Plate"

  return className
    .replace(/_/g, " ") // Replace underscores with spaces
    .replace(/\b\w/g, (c) => c.toUpperCase()); // Capitalize first letter of each word
}

function resetDetection() {
  // Reset UI to initial state for new detection
  // Called when user clicks "New Detection" button

  // Hide results section
  document.getElementById("resultsSection").style.display = "none";

  // Remove grid layout class (desktop)
  document.querySelector(".main-content").classList.remove("has-results");

  // Clear selected file and reset UI
  removeFile();

  // Scroll back to top
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function showNotification(message, type = "info") {
  // Display toast notification popup
  // Auto-dismisses after 5 seconds
  //
  // Args:
  //   message: Text to display
  //   type: "info" (green) or "error" (red)

  // Create notification element dynamically
  const notification = document.createElement("div");

  // Apply inline styles for positioning and appearance
  notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: ${
          type === "error" ? "#ef4444" : "#10b981"
        };  /* Red or green */
        color: white;
        padding: 1rem 1.5rem;
        border-radius: 8px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        z-index: 1000;  /* Appear above all other content */
        animation: slideIn 0.3s ease-out;
    `;

  notification.textContent = message;

  // Add to page
  document.body.appendChild(notification);

  // Auto-remove after 5 seconds
  setTimeout(() => {
    // Play slide-out animation
    notification.style.animation = "slideOut 0.3s ease-out";

    // Remove from DOM after animation completes
    setTimeout(() => notification.remove(), 300);
  }, 5000);
}

// ============================================================================
// CSS ANIMATIONS
// ============================================================================

// Dynamically inject CSS keyframe animations for notifications
// Could be moved to style.css, but kept here for modularity

const style = document.createElement("style");
style.textContent = `
    /* Slide in from right */
    @keyframes slideIn {
        from {
            transform: translateX(100%);  /* Start off-screen right */
            opacity: 0;
        }
        to {
            transform: translateX(0);     /* End at normal position */
            opacity: 1;
        }
    }
    
    /* Slide out to right */
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);  /* Exit off-screen right */
            opacity: 0;
        }
    }
`;

// Add style element to document head
document.head.appendChild(style);
