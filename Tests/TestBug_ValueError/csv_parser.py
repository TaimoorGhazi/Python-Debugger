"""
CSV Data Parser

Reads CSV files, validates data types, and converts
columns to appropriate Python types for analysis.
"""


def parse_csv_line(line, delimiter=","):
    """Parse a single CSV line into fields."""
    fields = []
    current = ""
    in_quotes = False

    for char in line:
        if char == '"':
            in_quotes = not in_quotes
        elif char == delimiter and not in_quotes:
            fields.append(current.strip())
            current = ""
        else:
            current += char

    fields.append(current.strip())
    return fields


def detect_column_types(rows):
    """Auto-detect column types from data samples."""
    if not rows:
        return []

    num_cols = len(rows[0])
    types = []

    for col_idx in range(num_cols):
        sample = [row[col_idx] for row in rows if col_idx < len(row)]
        col_type = "string"

        # Try int
        try:
            [int(s) for s in sample if s]
            col_type = "int"
        except ValueError:
            pass

        # Try float
        if col_type == "string":
            try:
                [float(s) for s in sample if s]
                col_type = "float"
            except ValueError:
                pass

        types.append(col_type)
    return types


def convert_row(row, types):
    """Convert a row's values according to detected types."""
    converted = []
    for i, (value, col_type) in enumerate(zip(row, types)):
        if col_type == "int":
            # BUG: doesn't handle empty strings or malformed data
            converted.append(int(value))
        elif col_type == "float":
            converted.append(float(value))
        else:
            converted.append(value)
    return converted


def parse_csv(text):
    """Parse full CSV text into typed rows with headers."""
    lines = text.strip().split("\n")
    if not lines:
        return {"headers": [], "rows": [], "types": []}

    headers = parse_csv_line(lines[0])
    raw_rows = [parse_csv_line(line) for line in lines[1:]]

    # Detect types from first few data rows
    sample = raw_rows[:5]
    types = detect_column_types(sample)

    # Convert all rows
    typed_rows = [convert_row(row, types) for row in raw_rows]

    return {
        "headers": headers,
        "rows": typed_rows,
        "types": types,
    }


def compute_column_stats(parsed_data, column_name):
    """Compute statistics for a numeric column."""
    headers = parsed_data["headers"]
    col_idx = headers.index(column_name)
    values = [row[col_idx] for row in parsed_data["rows"] if isinstance(row[col_idx], (int, float))]

    if not values:
        return {"count": 0}

    return {
        "count": len(values),
        "sum": sum(values),
        "mean": sum(values) / len(values),
        "min": min(values),
        "max": max(values),
    }


def main():
    print("Parsing CSV data...")
    csv_text = """name,age,score,city
Alice,30,95.5,New York
Bob,25,87.3,Boston
Charlie,,92.1,Chicago
Diana,28,88.7,Seattle
Eve,33,,Austin"""

    result = parse_csv(csv_text)
    print(f"Headers: {result['headers']}")
    print(f"Types: {result['types']}")
    print(f"Rows: {len(result['rows'])}")

    stats = compute_column_stats(result, "age")
    print(f"Age stats: {stats}")


if __name__ == "__main__":
    main()
