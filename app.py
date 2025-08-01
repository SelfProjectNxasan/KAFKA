from flask import Flask, render_template, jsonify, request
import json
from datetime import datetime, timedelta
import os

app = Flask(__name__)

DATA_FILE = os.path.join(os.path.dirname(__file__), 'data', 'log_data.json')

def load_and_process_data(time_range):
    """
    Load log data from file and aggregate for charts based on time_range.
    """


    if time_range.endswith('min'):
        minutes = int(time_range.replace('min', ''))
    elif time_range.endswith('hour') or time_range.endswith('hours'):
        hours = int(time_range.replace('hour', '').replace('hours', ''))
        minutes = hours * 60
    else:
        minutes = 5 

    now = datetime.utcnow()
    cutoff = now - timedelta(minutes=minutes)

    try:
        with open(DATA_FILE, 'r') as f:
            logs = json.load(f)  
    except Exception as e:

        return {
            "chart1": [],
            "chart2": [],
            "chart3": [],
            "chart4": [],
            "chart5": [],
            "chart6": []
        }


    filtered_logs = []
    for log in logs:

        try:
            ts = datetime.fromisoformat(log['timestamp'].replace('Z', '+00:00'))
        except Exception:
            continue
        if ts >= cutoff:
            filtered_logs.append(log)

    severity_counts = [0]*6
    for log in filtered_logs:
        sev = log.get('error_severity', 1)
        if 1 <= sev <= 6:
            severity_counts[sev-1] += 1


    counts_per_minute = {}
    for log in filtered_logs:
        ts = datetime.fromisoformat(log['timestamp'].replace('Z', '+00:00'))
        minute_key = ts.replace(second=0, microsecond=0)
        counts_per_minute[minute_key] = counts_per_minute.get(minute_key, 0) + 1

    sorted_minutes = sorted(counts_per_minute.items())
    minutes_labels = [m[0].strftime("%H:%M") for m in sorted_minutes]
    minutes_counts = [m[1] for m in sorted_minutes]


    severity_weighted_per_minute = {}
    for log in filtered_logs:
        ts = datetime.fromisoformat(log['timestamp'].replace('Z', '+00:00'))
        minute_key = ts.replace(second=0, microsecond=0)
        severity_weighted_per_minute[minute_key] = severity_weighted_per_minute.get(minute_key, 0) + log.get('error_severity', 1)
    sorted_weighted = sorted(severity_weighted_per_minute.items())
    weighted_labels = [w[0].strftime("%H:%M") for w in sorted_weighted]
    weighted_values = [w[1] for w in sorted_weighted]

    high_severity = sum(1 for log in filtered_logs if log.get('error_severity',1) >= 4)
    low_severity = len(filtered_logs) - high_severity

    total_logs_count = len(filtered_logs)

    return {
        "chart1": severity_counts,
        "chart2": minutes_counts,
        "chart2_labels": minutes_labels, 
        "chart3": severity_counts,
        "chart4": weighted_values,
        "chart4_labels": weighted_labels,
        "chart5": [high_severity, low_severity],
        "chart6": [total_logs_count]*4
    }

@app.route('/')
def dashboard():
    return render_template('dashboard.html')

@app.route('/get_data')
def get_data():
    time_range = request.args.get('range', '5min')
    data = load_and_process_data(time_range)
    return jsonify(data)

if __name__ == '__main__':
    app.run(debug=True)
