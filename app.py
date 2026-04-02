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
# EVALUATION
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
        feedback.append("Try highlighting the main idea (yellow).")

    if score["evidence"] < 1:
        feedback.append("Include at least one quote as evidence.")

    if score["literary"] == 0:
        feedback.append("Try identifying imagery or figurative language.")

    if score["depth"] < 1:
        feedback.append("Explain your thinking using 'because'.")

    if score["coverage"] < 20:
        feedback.append("Highlight more of the text.")

    if score["total"] > 6:
        feedback.append("Excellent work!")

    return feedback


# ---------------------------
# PAGE TEMPLATE
# ---------------------------

def page(title, content):
    return Response(f"""
    <html>
    <head>
        <title>{title}</title>
    </head>
    <body style="font-family: Arial; max-width: 900px; margin:auto; line-height:1.6;">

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


# ---------------------------
# PAGES
# ---------------------------

@app.route("/")
def home():
    return page("Home", """
    <h2>Welcome</h2>
    <p>Learn how to annotate texts like a pro!</p>

    <ol>
        <li><a href="/orientation">Orientation</a></li>
        <li><a href="/instruction">Instruction</a></li>
        <li><a href="/practice">Practice</a></li>
    </ol>
    """)


@app.route("/orientation")
def orientation():
    return page("Orientation", """
    <h2>Orientation</h2>
    <p>Annotation helps you understand texts deeply.</p>
    <a href="/instruction">Next →</a>
    """)


@app.route("/instruction")
def instruction():
    return page("Instruction", """
    <h2>How to Annotate</h2>
    <ul>
        <li><span style="background:yellow;">Yellow</span> = Main Idea</li>
        <li><span style="background:lightblue;">Blue</span> = Evidence</li>
        <li><span style="background:pink;">Pink</span> = Literary Device</li>
    </ul>
    <a href="/practice">Next → Practice</a>
    """)


@app.route("/practice")
def practice():
    return page("Practice", """
    <h2>Practice</h2>

    <p><b>Select text with your mouse, then click a highlight button.</b></p>

    <p id="text" style="background:#f4f4f4;padding:10px;border-radius:5px;">
    Climate change is one of the most important issues today. Scientists say that temperatures are rising because of human activity. This affects animals, weather, and ecosystems.
    </p>

    <h3>Highlight</h3>
    <button onclick="highlightText('yellow')">Main Idea</button>
    <button onclick="highlightText('lightblue')">Evidence</button>
    <button onclick="highlightText('pink')">Literary Device</button>

    <h3>Explain</h3>
    <textarea id="comment" style="width:100%;" rows="4" placeholder="Explain your thinking..."></textarea>

    <h3>Why does this matter?</h3>
    <textarea id="why" style="width:100%;" rows="3" placeholder="This matters because..."></textarea>

    <br><br>
    <button onclick="submitData()">Submit</button>

    <script>
    function highlightText(color) {
        let selection = window.getSelection();
        if (!selection.rangeCount) return;

        let range = selection.getRangeAt(0);
        let span = document.createElement("span");
        span.style.backgroundColor = color;

        try {
            range.surroundContents(span);
        } catch (e) {
            alert("Please select a smaller section of text.");
        }

        selection.removeAllRanges();
    }

    function submitData() {
        fetch("/submit", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                annotations: [{
                    type: "student",
                    comment: document.getElementById("comment").value + " " +
                             document.getElementById("why").value,
                    start_index: 0,
                    end_index: 100
                }],
                text_length: 200
            })
        })
        .then(res => res.json())
        .then(data => {
            localStorage.setItem("result", JSON.stringify(data));
            window.location.href = "/feedback";
        });
    }
    </script>
    """)


@app.route("/feedback")
def feedback():
    return page("Feedback", """
    <h2>Your Feedback</h2>

    <div id="results"></div>

    <a href="/practice">Try Again</a>

    <script>
    let data = JSON.parse(localStorage.getItem("result"));

    if (data) {
        let html = "<p><b>Score:</b> " + data.score.total + "</p>";

        html += "<h3>Feedback:</h3><ul>";
        data.feedback.forEach(f => {
            html += "<li>" + f + "</li>";
        });
        html += "</ul>";

        document.getElementById("results").innerHTML = html;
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
    records.append({"annotations": annotations, "score": score})
    save_data(records)

    return jsonify({"score": score, "feedback": feedback})


# ---------------------------
# RUN
# ---------------------------

if __name__ == "__main__":
    app.run(debug=True)