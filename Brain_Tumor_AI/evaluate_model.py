import os
import json
import time
import torch

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

from utils.model import build_model
from utils.preprocessing import preprocess_image


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

MODEL_PATH = os.path.join(
    BASE_DIR, "models", "best_densenet121.pth"
)

TEST_DIR = BASE_DIR

EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp")

with open(CONFIG_PATH, "r") as file:
    config = json.load(file)

class_names = config["class_names"]

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("Device:", device)
print("Project directory:", BASE_DIR)


# --------------------------------------------------
# 2. LOAD TRAINED MODEL
# --------------------------------------------------

model = build_model(
    num_classes=config["num_classes"]
)

checkpoint = torch.load(
    MODEL_PATH,
    map_location=device
)

model.load_state_dict(checkpoint)
model.to(device)
model.eval()

print("Model loaded successfully.")


# --------------------------------------------------
# 3. INITIALIZE EVALUATION
# --------------------------------------------------

y_true = []
y_pred = []

total_inference_time = 0.0
total_evaluation_time = 0.0
total_images = 0

evaluation_start = time.perf_counter()

print("\nEvaluating test images...")


# --------------------------------------------------
# 4. PROCESS TEST IMAGES
# --------------------------------------------------

for label in class_names:

    folder = os.path.join(TEST_DIR, label)

    if not os.path.isdir(folder):
        raise FileNotFoundError(
            f"Missing class folder: {folder}"
        )

    image_files = sorted([
        filename
        for filename in os.listdir(folder)
        if filename.lower().endswith(EXTENSIONS)
    ])

    print(f"{label}: {len(image_files)} images")

    for filename in image_files:

        image_path = os.path.join(folder, filename)

        image_tensor = preprocess_image(
            image_path,
            config["mean"],
            config["std"]
        ).to(device)

        # Measure model inference time
        if device.type == "cuda":
            torch.cuda.synchronize()

        inference_start = time.perf_counter()

        with torch.no_grad():
            output = model(image_tensor)

        if device.type == "cuda":
            torch.cuda.synchronize()

        inference_time = (
            time.perf_counter() - inference_start
        )

        prediction = output.argmax(dim=1).item()

        total_inference_time += inference_time
        total_images += 1

        y_true.append(class_names.index(label))
        y_pred.append(prediction)


# --------------------------------------------------
# 5. CALCULATE CLASSIFICATION METRICS
# --------------------------------------------------

if total_images == 0:
    raise ValueError("No test images found.")

total_evaluation_time = (
    time.perf_counter() - evaluation_start
)

average_inference_time = (
    total_inference_time / total_images
)

accuracy = accuracy_score(y_true, y_pred)

macro_precision = precision_score(
    y_true,
    y_pred,
    average="macro",
    zero_division=0
)

macro_recall = recall_score(
    y_true,
    y_pred,
    average="macro",
    zero_division=0
)

macro_f1 = f1_score(
    y_true,
    y_pred,
    average="macro",
    zero_division=0
)

weighted_f1 = f1_score(
    y_true,
    y_pred,
    average="weighted",
    zero_division=0
)


# --------------------------------------------------
# 6. DISPLAY CLASSIFICATION RESULTS
# --------------------------------------------------

print("\n======================================")
print("       CLASSIFICATION RESULTS")
print("======================================")

print("Total Test Images:", total_images)

print(f"Accuracy             : {accuracy * 100:.2f}%")
print(f"Macro Precision      : {macro_precision * 100:.2f}%")
print(f"Macro Recall         : {macro_recall * 100:.2f}%")
print(f"Macro F1-Score       : {macro_f1 * 100:.2f}%")
print(f"Weighted F1-Score    : {weighted_f1 * 100:.2f}%")


# --------------------------------------------------
# 7. DISPLAY TIME PERFORMANCE
# --------------------------------------------------

print("\n======================================")
print("         TIME PERFORMANCE")
print("======================================")

print(
    f"Total Inference Time   : "
    f"{total_inference_time:.4f} seconds"
)

print(
    f"Average Inference Time : "
    f"{average_inference_time:.4f} seconds/image"
)

print(
    f"Total Evaluation Time  : "
    f"{total_evaluation_time:.4f} seconds"
)


# --------------------------------------------------
# 8. CONFUSION MATRIX
# --------------------------------------------------

print("\n======================================")
print("             CONFUSION MATRIX")
print("======================================")

print(
    confusion_matrix(
        y_true,
        y_pred,
        labels=range(len(class_names))
    )
)


# --------------------------------------------------
# 9. CLASSIFICATION REPORT
# --------------------------------------------------

print("\n======================================")
print("          CLASSIFICATION REPORT")
print("======================================")

print(
    classification_report(
        y_true,
        y_pred,
        labels=range(len(class_names)),
        target_names=class_names,
        zero_division=0
    )
)

print("\nEvaluation completed successfully.")