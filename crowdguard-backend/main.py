import os, json, base64
from flask import Flask, request, jsonify
from flask_cors import CORS
import vertexai
from vertexai.generative_models import GenerativeModel, Part
import psycopg2

app = Flask(__name__)
CORS(app)

PROJECT_ID = os.environ.get("PROJECT_ID", "crowd-guard-ai")
REGION = os.environ.get("REGION", "asia-south1")
DB_HOST = os.environ.get("DB_HOST")
DB_PASS = os.environ.get("DB_PASS")

vertexai.init(project=PROJECT_ID, location=REGION)
model = GenerativeModel("gemini-2.5-flash")

PROMPT = """
Analyze this crowd image. Respond ONLY in valid JSON, no markdown fences, no extra text before or after.
Keep "reasoning" and "recommended_action" each under 25 words.
{"person_count": <int>, "density_score": <float 0-1>,
 "risk_level": "low|medium|high", "reasoning": "<max 25 words>",
 "recommended_action": "<max 25 words>"}
"""

def get_image_part(data):
    if "image_base64" in data:
        img_bytes = base64.b64decode(data["image_base64"])
        return Part.from_data(data=img_bytes, mime_type="image/jpeg")
    elif "image_uri" in data:
        return Part.from_uri(data["image_uri"], mime_type="image/jpeg")
    else:
        raise ValueError("Provide image_base64 or image_uri")

def save_event(result):
    if not DB_HOST:
        return
    conn = psycopg2.connect(host=DB_HOST, dbname="postgres", user="postgres", password=DB_PASS, connect_timeout=10, sslmode="require")
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO events (zone_id, person_count, density_score, risk_level, gemini_summary, recommended_action)
           VALUES (%s,%s,%s,%s,%s,%s)""",
        ("zone_1", result.get("person_count"), result.get("density_score"),
         result.get("risk_level"), result.get("reasoning"), result.get("recommended_action"))
    )
    conn.commit()
    cur.close(); conn.close()

@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json()
    image_part = get_image_part(data)
    last_error = None
    response = None
    for attempt in range(2):
        try:
            response = model.generate_content(
                [image_part, PROMPT],
                generation_config={"max_output_tokens": 2048}
            )
            break
        except Exception as e:
            last_error = e
            continue
    if response is None:
        raise last_error
    text = response.text.strip()
    text = text.replace("```json", "").replace("```", "").strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1:
        text = text[start:end+1]
    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        print(f"JSON PARSE FAILED, attempting repair. Raw text was: {repr(text)}", flush=True)
        # Attempt to salvage a truncated response by closing it off
        repaired = text
        if repaired.count('"') % 2 == 1:
            repaired += '"'
        repaired = repaired.rstrip(", \n")
        repaired += "}"
        try:
            result = json.loads(repaired)
        except json.JSONDecodeError:
            # Fallback: return a safe default rather than crashing
            result = {
                "person_count": None,
                "density_score": None,
                "risk_level": "unknown",
                "reasoning": "Analysis response was incomplete; retry recommended.",
                "recommended_action": "Retry analysis."
            }
    save_event(result)
    return jsonify(result)

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
