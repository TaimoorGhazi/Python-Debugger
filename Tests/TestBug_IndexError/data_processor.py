"""
Data Processing Pipeline

Reads sensor data, computes statistics, and flags anomalies.
Used by the IoT monitoring dashboard.
"""

import statistics


def load_sensor_data(raw_readings):
    """Parse raw sensor readings into structured data."""
    parsed = []
    for reading in raw_readings:
        parts = reading.split(",")
        parsed.append({
            "sensor_id": parts[0],
            "timestamp": parts[1],
            "value": float(parts[2]),
        })
    return parsed


def find_anomalies(data, window_size=5):
    """
    Detect anomalies using a sliding window approach.
    An anomaly is any reading > 2 std deviations from the window mean.
    """
    anomalies = []
    for i in range(len(data)):
        # BUG: window reaches past the end of the list when i + window_size > len(data)
        window = [data[j]["value"] for j in range(i, i + window_size)]
        mean = statistics.mean(window)
        stdev = statistics.stdev(window) if len(window) > 1 else 0
        if abs(data[i]["value"] - mean) > 2 * stdev:
            anomalies.append(data[i])
    return anomalies


def compute_stats(data):
    """Compute basic statistics over the dataset."""
    values = [d["value"] for d in data]
    return {
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "stdev": statistics.stdev(values),
        "min": min(values),
        "max": max(values),
    }


def generate_report(data):
    """Generate a full report: stats + anomalies."""
    stats = compute_stats(data)
    anomalies = find_anomalies(data)
    return {
        "record_count": len(data),
        "statistics": stats,
        "anomalies": anomalies,
        "anomaly_rate": len(anomalies) / len(data) * 100,
    }


def main():
    print("Loading sensor data...")
    raw = [
        "sensor_01,2026-01-01T00:00:00,23.5",
        "sensor_01,2026-01-01T01:00:00,24.1",
        "sensor_01,2026-01-01T02:00:00,22.8",
        "sensor_01,2026-01-01T03:00:00,99.9",
        "sensor_01,2026-01-01T04:00:00,23.2",
        "sensor_01,2026-01-01T05:00:00,24.0",
        "sensor_01,2026-01-01T06:00:00,23.7",
    ]
    data = load_sensor_data(raw)
    print(f"Loaded {len(data)} readings")

    report = generate_report(data)
    print(f"Stats: {report['statistics']}")
    print(f"Anomalies found: {len(report['anomalies'])} ({report['anomaly_rate']:.1f}%)")


if __name__ == "__main__":
    main()
