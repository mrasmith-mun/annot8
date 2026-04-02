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
        feedback.append("Try identifying the main idea (yellow highlight).")

    if score["evidence"] < 2:
        feedback.append("Use at least one direct quote as evidence.")

    if score["literary"] == 0:
        feedback.append("Look for imagery or figurative language.")

    if score["depth"] < 2:
        feedback.append("Explain your thinking using 'because'.")

    if score["coverage"] < 20:
        feedback.append("Try annotating more of the text.")

    if score["total"] > 6:
        feedback.append("Great job — strong thinking!")

    return feedback


# ---------------------------
# FRONTEND
# ---------------------------

def page_template(title, content):
    return Response(f"""
    <html>
    <head>
        <title>{title}</title>
    </head>
    <body style="font-family: Arial; max-width: 900px; margin: auto; line-height: 1.6;">

        <div style="background:#4CAF50;color:white;padding:15px;border-radius:8px;">
            <h1>📘 Annot8</h1>
            <p>Grade 8 Annotation Practice</p>
        </div>

        <div style="margin-top:20px;">
            {content}
        </div>

    </body>
    </html>
    """, mimetype="text/html")


@app.route("/")
def home():
    return page_template("Home", """
    <h2>Welcome!</h2>
    <p>This lesson will teach you how to annotate texts to understand them better.</p>

    <h3>Lesson Steps</h3>
    <ol>
        <li><a href="/orientation">Orientation</a></li>
        <li><a href="/instruction">Instruction</a></li>
        <li><a href="/practice">Practice</a></li>
    </ol>
    """)


@app.route("/orientation")
def orientation():
    return page_template("Orientation", """
    <h2>Orientation</h2>
    <p>Today you will learn how to analyze a text using annotation.</p>
    <p>Good readers think while they read — annotation helps you do that!</p>

    <a href="/instruction">Next → Instruction</a>
    """)


@app.route("/instruction")
def instruction():
    return page_template("Instruction", """
    <h2>How to Annotate</h2>

    <ul>
        <li><b style="color:gold;">Yellow</b> = Main Idea</li>
        <li><b style="color:blue;">Blue</b> = Evidence</li>
        <li><b style="color:pink;">Pink</b> = Literary Device</li>
        <li><b style="color:green;">Green</b> = Vocabulary</li>
    </ul>

    <p>Always explain your thinking clearly!</p>

    <a href="/practice">Next → Practice</a>
    """)


@app.route("/practice")
def practice():
    return page_template("Practice", """
    <h2>Practice Activity</h2>

    <p><b>Read this text:</b></p>
    <p style="background:#f4f4f4;padding:10px;border-radius:5px;">
    Climate change is one of the most important issues today. Scientists say that temperatures are rising because of human activity. This affects animals, weather, and ecosystems.
    </p>

    <h3>Step 1: Choose Annotation Type</h3>
    <select id="type">
        <option value="main_idea">Main Idea (Yellow)</option>
        <option value="evidence">Evidence (Blue)</option>
        <option value="imagery">Literary Device (Pink)</option>
    </select>

    <h3>Step 2: Explain Your Thinking</h3>
    <textarea id="comment" rows="4" style="width:100%;" placeholder="Explain why you chose this..."></textarea>

    <h3>Step 3: Why does this matter?</h3>
    <textarea id="why" rows="3" style="width:100%;" placeholder="This matters because..."></textarea>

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
                    comment: document.getElementById("comment").value + " " + document.getElementById("why").value,
                    start_index: 0,
                    end_index: 120
                }],
                text_length: 200
            })
        })
        .then(res => res.json())
        .then(data => {
            localStorage.setItem("feedback", JSON.stringify(data));
            window.location.href = "/feedback";
        });
    }
    </script>
    """)


@app.route("/feedback")
def feedback_page():
    return page_template("Feedback", """
    <h2>Feedback</h2>

    <div id="output"></div>

    <a href="/practice">Try Again</a>

    <script>
    const data = JSON.parse(localStorage.getItem("feedback"));

    if (data) {
        let html = "<p><b>Score:</b> " + data.score.total + "</p>";

        html += "<h3>Feedback:</h3><ul>";
        data.feedback.forEach(f => {
            html += "<li>" + f + "</li>";
        });
        html += "</ul>";

        document.getElementById("output").innerHTML = html;
    }
    </script>
    """)


# ---------------------------
# API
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