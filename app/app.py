import json, logging, os, random, sys, time, uuid
from flask import Flask, request, jsonify

class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "message": record.getMessage(),
            "environment": os.environ.get("APP_ENV", "dev"),
        }
        if hasattr(record, "extra_fields"):
            payload.update(record.extra_fields)
        return json.dumps(payload)

logger = logging.getLogger("pipeline-capstone")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
logger.handlers = [handler]

LOG_FILE = os.environ.get("LOG_FILE", "logs/app.jsonl")
os.makedirs(os.path.dirname(LOG_FILE) or ".", exist_ok=True)
file_handler = logging.FileHandler(LOG_FILE)
file_handler.setFormatter(JsonFormatter())
logger.addHandler(file_handler)

app = Flask(__name__)
START_TIME = time.time()
REQUEST_COUNT = 0
ERROR_COUNT = 0
FAIL_RATE = float(os.environ.get("FAIL_RATE", "0"))

@app.before_request
def start_timer():
    request.start_time = time.time()
    request.request_id = str(uuid.uuid4())[:8]

@app.after_request
def log_request(response):
    global REQUEST_COUNT
    REQUEST_COUNT += 1
    duration_ms = round((time.time() - request.start_time) * 1000, 2)
    logger.info("request_handled", extra={"extra_fields": {
        "request_id": request.request_id, "path": request.path,
        "method": request.method, "status_code": response.status_code,
        "duration_ms": duration_ms}})
    return response

@app.route("/")
def home():
    global ERROR_COUNT
    if random.random() < FAIL_RATE:
        ERROR_COUNT += 1
        logger.error("simulated_failure", extra={"extra_fields": {"request_id": request.request_id}})
        return jsonify(error="simulated failure"), 500
    return jsonify(message="hello from pipeline-capstone", environment=os.environ.get("APP_ENV", "dev"))

@app.route("/health")
def health():
    uptime = round(time.time() - START_TIME, 2)
    return jsonify(status="ok", uptime_seconds=uptime), 200

@app.route("/metrics")
def metrics():
    error_rate = (ERROR_COUNT / REQUEST_COUNT) if REQUEST_COUNT else 0
    return jsonify(requests_total=REQUEST_COUNT, errors_total=ERROR_COUNT,
                   error_rate=round(error_rate, 4),
                   uptime_seconds=round(time.time() - START_TIME, 2),
                   environment=os.environ.get("APP_ENV", "dev"))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)