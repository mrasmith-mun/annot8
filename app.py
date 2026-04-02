from flask import Flask, request, jsonify
import json
import os

app = Flask(__name__)

DATA_FILE = "annotations.json"
TEXTS_FILE = "texts.json"

# ---------------------------
# UTILITIES
# ---------------------------

def load_json(file):
    if not os.path.exists(file):
        return []
    with open(file, "r") as f:
        return json.load(f)


def save_json(file, data):
    with open(file, "w") as f:
        json.dump(data, f, indent=2)


# ---------------------------
# TEXT LIBRARY
# ---------------------------

def load_texts():
    texts = load_json(TEXTS_FILE)

    # fallback default text (ensures app always works)
    if not texts:
        texts = [
            {
                "id": "NF_001",
                "title": "Climate Change and You",
                "type": "nonfiction",
                "grade": 8,
                "length": 620,
                "content": "Climate change is one of the most pressing issues of our time. Scientists warn that global temperatures are rising..."
            }
        ]
    return texts


@app.route("/texts")
def get_texts():
    return jsonify(load_texts())


@app.route("/text/<text_id>")
def get_text(text_id):
    texts = load_texts()
    for t in texts:
        if t["id"] == text_id:
            return jsonify(t)
    return jsonify({"error": "Text not found"}), 404


# ---------------------------
# LEARNING OBJECTIVES (ABCD FORMAT)
# ---------------------------

OBJECTIVES = [
    {
        "id": "obj1",
        "description": "Given a grade-level text, students will identify the main idea by highlighting a relevant sentence with 80% accuracy."
    },
    {
        "id": "obj2",
        "description": "Given a passage, students will provide at least two pieces of textual evidence using direct quotations."
    },
    {
        "id": "obj3",
        "description": "Students will identify one literary device (metaphor, simile, imagery, tone)."
    },
    {
        "id": "obj4",
        "description": "Students will explain their thinking using complete sentences and reasoning (e.g., 'because')."
    }
]


@app.route("/objectives")
def get_objectives():
    return jsonify(OBJECTIVES)


# ---------------------------
# DRILL MODES
# ---------------------------

DRILL_MODES = ["guided", "semi", "independent"]


@app.route("/modes")
def get_modes():
    return jsonify(DRILL_MODES)


# ---------------------------
# EVALUATION ENGINE (RUBRIC)
# ---------------------------

def evaluate(annotations, text_length):

    score = {
        "main_idea": 0,
        "evidence": 0,
        "literary": 0,
        "depth": 0,
        "coverage": 0,
        "total": 0
    }

    total_chars = 0

    for ann in annotations:
        tag = ann.get("type", "")
        comment = ann.get("comment", "").lower()

        # MAIN IDEA
        if tag == "main_idea":
            score["main_idea"] += 1

        # EVIDENCE
        if '"' in comment or "according to" in comment:
            score["evidence"] += 1

        # LITERARY
        if tag in ["metaphor", "simile", "imagery", "tone"]:
            score["literary"] += 1

        # DEPTH
        if "because" in comment or len(comment.split()) > 10:
            score["depth"] += 1

        # COVERAGE
        start = ann.get("start_index", 0)
        end = ann.get("end_index", 0)
        total_chars += max(0, end - start)

    if text_length > 0:
        score["coverage"] = round((total_chars / text_length) * 100, 1)

    # TOTAL SCORE (simple weighted prototype)
    score["total"] = (
        score["main_idea"] * 2 +
        score["evidence"] * 2 +
        score["literary"] * 2 +
        score["depth"] * 2 +
        (1 if score["coverage"] > 20 else 0)
    )

    return score


# ---------------------------
# FEEDBACK ENGINE
# ---------------------------

def generate_feedback(score, mode):

    feedback = []

    # Instructional feedback (aligned with objectives)
    if score["main_idea"] == 0:
        feedback.append("Try identifying the main idea by highlighting the most important sentence.")

    if score["evidence"] < 2:
        feedback.append("Use direct quotes to support your thinking.")

    if score["literary"] == 0:
        feedback.append("Look for literary devices like imagery or metaphor.")

    if score["depth"] < 2:
        feedback.append("Explain your thinking more clearly using 'because'.")

    if score["coverage"] < 20:
        feedback.append("You should annotate more of the text to show understanding.")

    # Mode-specific scaffolding
    if mode == "guided":
        feedback.append("Hint: The main idea is often found in the introduction.")

    elif mode == "semi":
        if score["main_idea"] == 0:
            feedback.append("Look again at the first paragraph for clues.")

    # Positive reinforcement
    if score["total"] > 6:
        feedback.append("Great job — your annotations show strong understanding!")

    return feedback


# ---------------------------
# LESSON FLOW (Instructional Events)
# ---------------------------

@app.route("/lesson")
def lesson_structure():
    return jsonify({
        "title": "Annot8: Unlocking Meaning Through Annotation",
        "setting": "Grade 8 Classroom / Home Access",
        "events": [
            "Orientation",
            "Instruction",
            "Practice",
            "Feedback",
            "Extension"
        ]
    })


@app.route("/orientation")
def orientation():
    return jsonify({
        "message": "Today you will learn how to annotate texts to better understand meaning.",
        "purpose": "Annotation helps you think deeply about what you read."
    })


@app.route("/instruction")
def instruction():
    return jsonify({
        "content": [
            "Highlight key ideas (yellow).",
            "Mark evidence (blue).",
            "Identify literary devices (pink).",
            "Write comments explaining your thinking."
        ]
    })


@app.route("/practice")
def practice():
    texts = load_texts()
    return jsonify({
        "instructions": "Annotate the text using the tools provided.",
        "text": texts[0]
    })


# ---------------------------
# SUBMIT + STORE ANNOTATIONS
# ---------------------------

@app.route("/submit", methods=["POST"])
def submit():

    data = request.json

    annotations = data.get("annotations", [])
    text_length = data.get("text_length", 500)
    mode = data.get("mode", "independent")
    student_id = data.get("student_id", "anonymous")

    score = evaluate(annotations, text_length)
    feedback = generate_feedback(score, mode)

    record = {
        "student_id": student_id,
        "annotations": annotations,
        "score": score,
        "mode": mode
    }

    existing = load_json(DATA_FILE)
    existing.append(record)
    save_json(DATA_FILE, existing)

    return jsonify({
        "score": score,
        "feedback": feedback,
        "next_step": "Review your feedback and try again to improve your annotations."
    })


# ---------------------------
# BASIC ANALYTICS (TEACHER VIEW)
# ---------------------------

@app.route("/analytics")
def analytics():

    data = load_json(DATA_FILE)

    total_submissions = len(data)

    if total_submissions == 0:
        return jsonify({"message": "No data yet"})

    avg_score = sum(d["score"]["total"] for d in data) / total_submissions

    return jsonify({
        "submissions": total_submissions,
        "average_score": round(avg_score, 2)
    })


# ---------------------------
# RUN APP
# ---------------------------

if __name__ == "__main__":
    app.run(debug=True)