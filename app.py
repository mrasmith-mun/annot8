from flask import Flask, render_template, request, jsonify
import json
import os

# -----------------------------
# BASIC SETUP (RENDER SAFE)
# -----------------------------
app = Flask(__name__, template_folder="templates")

DATA_DIR = "data"
TEXTS_FILE = os.path.join(DATA_DIR, "texts.json")
ANNOTATIONS_FILE = os.path.join(DATA_DIR, "annotations.json")

# -----------------------------
# LOAD TEXTS (SAFE)
# -----------------------------
def load_texts():
    try:
        with open(TEXTS_FILE, "r") as f:
            return json.load(f)
    except:
        return []

# -----------------------------
# SAVE ANNOTATIONS (SAFE)
# -----------------------------
def save_annotation(data):
    os.makedirs(DATA_DIR, exist_ok=True)

    try:
        with open(ANNOTATIONS_FILE, "r") as f:
            annotations = json.load(f)
    except:
        annotations = []

    annotations.append(data)

    with open(ANNOTATIONS_FILE, "w") as f:
        json.dump(annotations, f, indent=2)

# -----------------------------
# VERY SIMPLE SCORING
# -----------------------------
def evaluate(annotations):

    score = {
        "main_idea": 0,
        "evidence": 0,
        "depth": 0
    }

    for ann in annotations:
        comment = ann.get("comment", "").lower()
        tag = ann.get("type", "")

        if tag == "main_idea":
            score["main_idea"] += 1

        if '"' in comment or "shows" in comment:
            score["evidence"] += 1

        if len(comment.split()) > 8 or "because" in comment:
            score["depth"] += 1

    return score

# -----------------------------
# FEEDBACK (SIMPLE)
# -----------------------------
def generate_feedback(score):

    feedback = []

    if score["main_idea"] == 0:
        feedback.append("Try identifying the main idea.")

    if score["evidence"] == 0:
        feedback.append("Use evidence from the text.")

    if score["depth"] == 0:
        feedback.append("Explain your thinking using 'because'.")

    if not feedback:
        feedback.append("Good work.")

    return feedback

# -----------------------------
# ROUTES
# -----------------------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/submit", methods=["POST"])
def submit():
    data = request.json

    annotations = data.get("annotations", [])

    score = evaluate(annotations)

    record = {
        "annotations": annotations,
        "score": score
    }

    save_annotation(record)

    return jsonify({
        "score": score,
        "feedback": generate_feedback(score)
    })

# -----------------------------
# HEALTH CHECK
# -----------------------------
@app.route("/health")
def health():
    return {"status": "ok"}

# -----------------------------
# RUN
# -----------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)