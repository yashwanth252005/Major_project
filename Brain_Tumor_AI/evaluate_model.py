import os
import json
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
# 1. Project configuration
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
MODEL_PATH = os.path.join(
    BASE_DIR, "models", "best_densenet121.pth"
)

TEST_DIR = BASE_DIR

with open(CONFIG_PATH, "r") as file:
    config = json.load(file)

class_names = config["class_names"]

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("Device:", device)
print("Project directory:", BASE_DIR)


# --------------------------------------------------
# 2. Load trained DenseNet121 model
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
# 3. Evaluate testing images
# --------------------------------------------------

extensions = (".jpg", ".jpeg", ".png", ".bmp")

y_true = []
y_pred = []

print("\nEvaluating test images...")

for label in class_names:

    folder = os.path.join(TEST_DIR, label)

    if not os.path.isdir(folder):
        raise FileNotFoundError(
            f"Missing class folder: {folder}"
        )

    image_files = [
        file for file in os.listdir(folder)
        if file.lower().endswith(extensions)
    ]

    print(f"{label}: {len(image_files)} images")

    for filename in image_files:

        image_path = os.path.join(folder, filename)

        image_tensor = preprocess_image(
            image_path,
            config["mean"],
            config["std"]
        ).to(device)

        with torch.no_grad():
            output = model(image_tensor)
            prediction = output.argmax(dim=1).item()

        actual_label = class_names.index(label)

        y_true.append(actual_label)
        y_pred.append(prediction)


# --------------------------------------------------
# 4. Validate evaluation data
# --------------------------------------------------

if len(y_true) == 0:
    raise ValueError("No test images found.")

print("\nTotal test images:", len(y_true))


# --------------------------------------------------
# 5. Calculate evaluation metrics
# --------------------------------------------------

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
# 6. Display evaluation results
# --------------------------------------------------

print("\n======================================")
print("       MODEL EVALUATION RESULTS")
print("======================================")

print(f"Classification Accuracy : {accuracy * 100:.2f}%")
print(f"Macro-Averaged Precision : {macro_precision * 100:.2f}%")
print(f"Macro-Averaged Recall    : {macro_recall * 100:.2f}%")
print(f"Macro-Averaged F1-Score  : {macro_f1 * 100:.2f}%")
print(f"Weighted-Averaged F1     : {weighted_f1 * 100:.2f}%")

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

print("\n======================================")