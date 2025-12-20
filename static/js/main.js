// Global variables
let selectedFile = null;
let modelInfo = null;

// Initialize on page load
document.addEventListener("DOMContentLoaded", () => {
  initializeApp();
  setupEventListeners();
  checkModelStatus();
});

// Initialize application
function initializeApp() {
  console.log("Traffic Detection System initialized");
}

// Setup event listeners
function setupEventListeners() {
  // File input change
  document
    .getElementById("fileInput")
    .addEventListener("change", handleFileSelect);

  // Confidence slider
  const confidenceSlider = document.getElementById("confidenceSlider");
  confidenceSlider.addEventListener("input", (e) => {
    document.getElementById("confidenceValue").textContent = parseFloat(
      e.target.value
    ).toFixed(2);
  });
}

// Check model status
async function checkModelStatus() {
  const statusElement = document.getElementById("modelStatus");

  try {
    const response = await fetch("/api/model-info");
    const data = await response.json();

    if (data.loaded) {
      statusElement.innerHTML = `
                <div class="status-indicator loaded"></div>
                <span>Model loaded: ${data.num_classes} classes</span>
            `;
      modelInfo = data;
    } else {
      statusElement.innerHTML = `
                <div class="status-indicator error"></div>
                <span>Model not loaded</span>
            `;
      showNotification(
        "Model not loaded. Please train the model first.",
        "error"
      );
    }
  } catch (error) {
    statusElement.innerHTML = `
            <div class="status-indicator error"></div>
            <span>Error checking model</span>
        `;
    console.error("Error checking model status:", error);
  }
}

// Handle file selection
function handleFileSelect(e) {
  const file = e.target.files[0];
  if (!file) return;

  selectedFile = file;

  // Show file info
  const fileInfo = document.getElementById("fileInfo");
  const fileName = document.getElementById("fileName");

  fileName.textContent = file.name;
  fileInfo.style.display = "flex";

  // Enable detect button
  document.getElementById("detectBtn").disabled = false;

  console.log("File selected:", file.name, file.type);
}

// Remove selected file
function removeFile() {
  selectedFile = null;
  document.getElementById("fileInput").value = "";
  document.getElementById("fileInfo").style.display = "none";
  document.getElementById("detectBtn").disabled = true;
}

// Detect objects
async function detectObjects() {
  if (!selectedFile) {
    showNotification("Please select a file first", "error");
    return;
  }

  // Show results section and loading
  const resultsSection = document.getElementById("resultsSection");
  const loadingContainer = document.getElementById("loadingContainer");
  const resultsDisplay = document.getElementById("resultsDisplay");
  const loadingDetail = document.getElementById("loadingDetail");

  resultsSection.style.display = "block";
  loadingContainer.style.display = "block";
  resultsDisplay.style.display = "none";

  // Scroll to results
  resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });

  // Check if video
  const isVideo = selectedFile.type.startsWith("video/");
  if (isVideo) {
    loadingDetail.textContent =
      "Processing video... This may take several minutes";
  } else {
    loadingDetail.textContent = "Analyzing image...";
  }

  // Prepare form data
  const formData = new FormData();
  formData.append("file", selectedFile);
  formData.append(
    "confidence",
    document.getElementById("confidenceSlider").value
  );

  try {
    const response = await fetch("/api/detect", {
      method: "POST",
      body: formData,
    });

    const data = await response.json();

    if (data.success) {
      displayResults(data);
    } else {
      showNotification(data.error || "Detection failed", "error");
      resultsSection.style.display = "none";
    }
  } catch (error) {
    console.error("Error during detection:", error);
    showNotification("An error occurred during detection", "error");
    resultsSection.style.display = "none";
  }
}

// Display results
function displayResults(data) {
  const loadingContainer = document.getElementById("loadingContainer");
  const resultsDisplay = document.getElementById("resultsDisplay");
  const imageResult = document.getElementById("imageResult");
  const videoResult = document.getElementById("videoResult");

  // Hide loading, show results
  loadingContainer.style.display = "none";
  resultsDisplay.style.display = "block";

  if (data.type === "image") {
    // Display image
    imageResult.style.display = "block";
    videoResult.style.display = "none";

    const resultImage = document.getElementById("resultImage");
    resultImage.src = data.image;

    // Display stats
    displayImageStats(data);

    // Display detection details
    displayDetectionDetails(data.detections);
  } else if (data.type === "video") {
    // Display video
    imageResult.style.display = "none";
    videoResult.style.display = "block";

    const resultVideo = document.getElementById("resultVideo");
    resultVideo.src = data.result_url;

    // Display stats
    displayVideoStats(data);

    // Display detection summary
    displayVideoDetectionSummary(data.detections);
  }

  // Add grid layout class if on desktop
  if (window.innerWidth >= 1024) {
    document.querySelector(".main-content").classList.add("has-results");
  }
}

// Display image statistics
function displayImageStats(data) {
  const statsContainer = document.getElementById("detectionStats");

  // Count detections by class
  const classCounts = {};
  data.detections.forEach((det) => {
    classCounts[det.class] = (classCounts[det.class] || 0) + 1;
  });

  const totalDetections = data.detections.length;
  const uniqueClasses = Object.keys(classCounts).length;
  const avgConfidence =
    data.detections.length > 0
      ? (
          (data.detections.reduce((sum, det) => sum + det.confidence, 0) /
            data.detections.length) *
          100
        ).toFixed(1)
      : 0;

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

// Display video statistics
function displayVideoStats(data) {
  const statsContainer = document.getElementById("detectionStats");

  // Count total detections across all frames
  let totalDetections = 0;
  const allClasses = new Set();

  data.detections.forEach((frame) => {
    totalDetections += frame.detections.length;
    frame.detections.forEach((det) => allClasses.add(det.class));
  });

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

// Display detection details for images
function displayDetectionDetails(detections) {
  const detailsContainer = document.getElementById("detectionDetails");

  if (detections.length === 0) {
    detailsContainer.innerHTML = `
            <h3>Detection Details</h3>
            <p style="color: var(--text-secondary); text-align: center; padding: 2rem;">
                No objects detected. Try adjusting the confidence threshold.
            </p>
        `;
    return;
  }

  // Sort by confidence
  const sortedDetections = [...detections].sort(
    (a, b) => b.confidence - a.confidence
  );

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
    .join("");

  detailsContainer.innerHTML = `
        <h3>Detection Details</h3>
        <div class="detection-list">
            ${detectionHTML}
        </div>
    `;
}

// Display video detection summary
function displayVideoDetectionSummary(frameDetections) {
  const detailsContainer = document.getElementById("detectionDetails");

  // Aggregate detections by class across all frames
  const classCounts = {};
  let totalDetections = 0;

  frameDetections.forEach((frame) => {
    frame.detections.forEach((det) => {
      classCounts[det.class] = (classCounts[det.class] || 0) + 1;
      totalDetections++;
    });
  });

  if (totalDetections === 0) {
    detailsContainer.innerHTML = `
            <h3>Detection Summary</h3>
            <p style="color: var(--text-secondary); text-align: center; padding: 2rem;">
                No objects detected in video. Try adjusting the confidence threshold.
            </p>
        `;
    return;
  }

  // Sort by count
  const sortedClasses = Object.entries(classCounts).sort((a, b) => b[1] - a[1]);

  const summaryHTML = sortedClasses
    .map(([className, count]) => {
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

  detailsContainer.innerHTML = `
        <h3>Detection Summary</h3>
        <div class="detection-list">
            ${summaryHTML}
        </div>
    `;
}

// Format class name
function formatClassName(className) {
  // Replace underscores with spaces and capitalize
  return className.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

// Reset detection
function resetDetection() {
  // Hide results
  document.getElementById("resultsSection").style.display = "none";

  // Remove grid layout class
  document.querySelector(".main-content").classList.remove("has-results");

  // Reset file input
  removeFile();

  // Scroll to top
  window.scrollTo({ top: 0, behavior: "smooth" });
}

// Show notification (simple implementation)
function showNotification(message, type = "info") {
  // Create notification element
  const notification = document.createElement("div");
  notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: ${type === "error" ? "#ef4444" : "#10b981"};
        color: white;
        padding: 1rem 1.5rem;
        border-radius: 8px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        z-index: 1000;
        animation: slideIn 0.3s ease-out;
    `;
  notification.textContent = message;

  document.body.appendChild(notification);

  // Remove after 5 seconds
  setTimeout(() => {
    notification.style.animation = "slideOut 0.3s ease-out";
    setTimeout(() => notification.remove(), 300);
  }, 5000);
}

// Add animations
const style = document.createElement("style");
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);
