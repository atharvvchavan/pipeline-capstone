import json, sys

def main():
    if len(sys.argv) < 4:
        print("Usage: check_alert.py <log_file> <threshold 0-1> <window>")
        sys.exit(2)
    log_file, threshold, window = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
    requests = []
    try:
        with open(log_file) as f:
            for line in f:
                line = line.strip()
                if not line: continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if entry.get("message") == "request_handled":
                    requests.append(entry)
    except FileNotFoundError:
        print(f"[check_alert] no log file at {log_file} yet - nothing to check")
        sys.exit(0)
    recent = requests[-window:]
    if not recent:
        print("[check_alert] no requests logged yet - nothing to check")
        sys.exit(0)
    errors = [r for r in recent if r.get("status_code", 200) >= 500]
    error_rate = len(errors) / len(recent)
    print(f"[check_alert] checked last {len(recent)} requests")
    print(f"[check_alert] error_rate = {error_rate:.2%} (alert threshold = {threshold:.0%})")
    if error_rate > threshold:
        print("=" * 60)
        print("ALERT: error rate is above threshold!")
        print(f"ALERT: {len(errors)} of {len(recent)} recent requests failed.")
        print("ALERT: treat this release as unhealthy - consider rollback.")
        print("=" * 60)
        sys.exit(1)
    print("[check_alert] OK - error rate within acceptable range")
    sys.exit(0)

if __name__ == "__main__":
    main()