"""
Math Utility Library

Provides matrix operations and statistical functions
for the analytics module.
"""


def matrix_multiply(matrix_a, matrix_b):
    """Multiply two matrices represented as lists of lists."""
    rows_a, cols_a = len(matrix_a), len(matrix_a[0])
    rows_b, cols_b = len(matrix_b), len(matrix_b[0])

    if cols_a != rows_b:
        raise ValueError(f"Cannot multiply {rows_a}x{cols_a} by {rows_b}x{cols_b}")

    result = [[0] * cols_b for _ in range(rows_a)]
    for i in range(rows_a):
        for j in range(cols_b):
            for k in range(cols_a):
                result[i][j] += matrix_a[i][k] * matrix_b[k][j]
    return result


def weighted_average(values, weights=None):
    """
    Calculate weighted average of values.
    If weights is None, computes simple average.
    """
    # BUG: When weights is None, tries to zip(values, None) which raises TypeError
    total_weight = sum(weights)
    weighted_sum = sum(v * w for v, w in zip(values, weights))
    return weighted_sum / total_weight


def normalize(values):
    """Normalize values to range [0, 1]."""
    min_val = min(values)
    max_val = max(values)
    range_val = max_val - min_val
    if range_val == 0:
        return [0.5] * len(values)
    return [(v - min_val) / range_val for v in values]


def percentile(sorted_values, p):
    """Calculate the p-th percentile of sorted values."""
    if not 0 <= p <= 100:
        raise ValueError(f"Percentile must be between 0 and 100, got {p}")
    k = (len(sorted_values) - 1) * (p / 100)
    f = int(k)
    c = f + 1
    if c >= len(sorted_values):
        return sorted_values[-1]
    return sorted_values[f] + (k - f) * (sorted_values[c] - sorted_values[f])


def analyze_dataset(data):
    """Run full analysis on a numeric dataset."""
    sorted_data = sorted(data)
    avg = weighted_average(data)
    normed = normalize(data)
    p50 = percentile(sorted_data, 50)
    p95 = percentile(sorted_data, 95)

    return {
        "average": avg,
        "normalized": normed,
        "p50": p50,
        "p95": p95,
    }


def main():
    print("Running math analysis...")
    dataset = [12.5, 8.3, 15.7, 9.1, 22.4, 11.8, 14.2]
    results = analyze_dataset(dataset)
    print(f"Average: {results['average']:.2f}")
    print(f"P50: {results['p50']:.2f}")
    print(f"P95: {results['p95']:.2f}")


if __name__ == "__main__":
    main()
