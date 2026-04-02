from flask import Flask, request, jsonify, Response
import json
import os

app = Flask(__name__)

DATA_FILE = "annotations.json"

# ---------------------------
# UTILITIES
# ---------------------------

def load_data():
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


# ---------------------------
# EVALUATION ENGINE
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

        if tag == "main_idea":
            score["main_idea"] += 1

        if '"' in comment or "according to" in comment:
            score["evidence"] += 1

        if tag in ["metaphor", "simile", "imagery", "tone"]:
            score["literary"] += 1

        if "because" in comment or len(comment.split()) > 10:
            score["depth"] += 1

        start = ann.get("start_index", 0)
        end = ann.get("end_index", 0)
        total_chars += max(0, end - start)

    if text_length > 0:
        score["coverage"] = round((total_chars / text_length) * 100, 1)

    score["total"] = (
        score["main_idea"] * 2 +
        score["evidence"] * 2 +
        score["literary"] * 2 +
        score["depth"] * 2 +
        (1 if score["coverage"] > 20 else 0)
    )

    return score


def generate_feedback(score):
    feedback = []

    if score["main_idea"] == 0:
        feedback.append("Try identifying the main idea.")

    if score["evidence"] < 2:
        feedback.append("Use more direct quotes as evidence.")

    if score["literary"] == 0:
        feedback.append("Look for literary devices.")

    if score["depth"] < 2:
        feedback.append("Explain your thinking using 'because'.")

    if score["coverage"] < 20:
        feedback.append("Annotate more of the text.")

    if score["total"] > 6:
        feedback.append("Great work!")

    return feedback


# ---------------------------
# FRONTEND PAGES
# ---------------------------

@app.route("/")
def home():
    return Response("""
    <html>
    <head>
        <title>Annot8</title>
    </head>
    <body style="font-family: Arial; max-width: 800px; margin: auto;">

        <h1>📘 Annot8: Grade 8 Annotation Drill</h1>

        <p>Welcome! This tool helps you learn how to annotate texts.</p>

        <h2>Start Lesson</h2>
        <ol>
            <li><a href="/orientation">Orientation</a></li>
            <li><a href="/instruction">Instruction</a></li>
            <li><a href="/practice">Practice</a></li>
        </ol>

    </body>
    </html>
    """, mimetype="text/html")


@app.route("/orientation")
def orientation():
    return Response("""
    <html><body style="font-family: Arial; max-width: 800px; margin:auto;">
    <h1>Orientation</h1>
    <p>Today you will learn how to annotate a text to understand it better.</p>
    <a href="/instruction">Next → Instruction</a>
    </body></html>
    """, mimetype="text/html")


@app.route("/instruction")
def instruction():
    return Response("""
    <html><body style="font-family: Arial; max-width: 800px; margin:auto;">
    <h1>Instruction</h1>
    <ul>
        <li>Highlight main ideas</li>
        <li>Use quotes as evidence</li>
        <li>Identify literary devices</li>
        <li>Explain your thinking</li>
    </ul>
    <a href="/practice">Next → Practice</a>
    </body></html>
    """, mimetype="text/html")


@app.route("/practice")
def practice():
    return Response("""
    <html>
    <body style="font-family: Arial; max-width: 800px; margin:auto;">

    <h1>Practice</h1>

    <p><b>Text:</b></p>
    <p id="text">
    Climate change is one of the most important issues today. Scientists say that temperatures are rising because of human activity.
    </p>

    <h3>Your Annotation</h3>

    <label>Type:</label>
    <select id="type">
        <option value="main_idea">Main Idea</option>
        <option value="evidence">Evidence</option>
        <option value="imagery">Imagery</option>
    </select>

    <br><br>

    <textarea id="comment" rows="4" cols="50" placeholder="Write your comment here..."></textarea>

    <br><br>

    <button onclick="submitAnnotation()">Submit</button>

    <script>
    function submitAnnotation() {
        fetch("/submit", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                annotations: [{
                    type: document.getElementById("type").value,
                    comment: document.getElementById("comment").value,
                    start_index: 0,
                    end_index: 50
                }],
                text_length: 200
            })
        })
        .then(res => res.json())
        .then(data => {
            window.location.href = "/feedback?score=" + data.score.total;
        });
    }
    </script>

    </body>
    </html>
    """, mimetype="text/html")


@app.route("/feedback")
def feedback_page():
    score = request.args.get("score", "0")

    return Response(f"""
    <html><body style="font-family: Arial; max-width: 800px; margin:auto;">
    <h1>Feedback</h1>
    <p>Your score: {score}</p>

    <p>Try again to improve your annotations!</p>

    <a href="/practice">Retry</a>
    </body></html>
    """, mimetype="text/html")


# ---------------------------
# API (used by frontend)
# ---------------------------

@app.route("/submit", methods=["POST"])
def submit():
    data = request.json

    annotations = data.get("annotations", [])
    text_length = data.get("text_length", 200)

    score = evaluate(annotations, text_length)
    feedback = generate_feedback(score)

    records = load_data()
    records.append({
        "annotations": annotations,
        "score": score
    })
    save_data(records)

    return jsonify({
        "score": score,
        "feedback": feedback
    })


# ---------------------------
# RUN
# ---------------------------

if __name__ == "__main__":
    app.run(debug=True)