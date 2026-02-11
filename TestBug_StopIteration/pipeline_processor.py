"""
Data Pipeline Processor

Reads records from a data source, applies a chain of
transformation filters, and outputs the processed results.
"""


def parse_records(raw_lines):
    """Parse raw text lines into record dictionaries."""
    records = []
    for line in raw_lines:
        parts = line.strip().split("|")
        if len(parts) >= 3:
            records.append({
                "id": parts[0].strip(),
                "category": parts[1].strip(),
                "value": parts[2].strip(),
            })
    return records


def filter_by_category(records, category):
    """Return a generator that yields records matching the given category."""
    return (r for r in records if r["category"] == category)


def transform_value(record):
    """Transform the value field: convert to float and apply a scaling factor."""
    scaled = float(record["value"]) * 1.15
    return {**record, "value": round(scaled, 2)}


def get_first_match(records, category):
    """Get the first record matching a category.
    BUG: Uses next() without a default — raises StopIteration if no match found.
    """
    filtered = filter_by_category(records, category)
    # BUG: If no records match the category, this raises StopIteration
    # which propagates up as an unhandled exception
    first = next(filtered)
    return transform_value(first)


def get_category_summary(records):
    """Build a summary of all categories found in records."""
    categories = set(r["category"] for r in records)
    summary = {}
    for cat in categories:
        matching = [r for r in records if r["category"] == cat]
        values = [float(r["value"]) for r in matching]
        summary[cat] = {
            "count": len(matching),
            "total": round(sum(values), 2),
            "average": round(sum(values) / len(values), 2),
        }
    return summary


def process_pipeline(raw_data):
    """Main pipeline: parse, summarize, and get priority records."""
    records = parse_records(raw_data)

    if not records:
        return {"error": "No valid records found"}

    summary = get_category_summary(records)

    # Try to get the first "urgent" record for priority processing
    # BUG: If there are no "urgent" records, next() in get_first_match
    # raises StopIteration instead of returning None or a default
    priority_record = get_first_match(records, "urgent")

    return {
        "total_records": len(records),
        "summary": summary,
        "priority": priority_record,
    }


def main():
    raw_data = [
        "001 | sales    | 150.00",
        "002 | support  | 75.50",
        "003 | sales    | 220.00",
        "004 | support  | 60.00",
        "005 | sales    | 310.25",
        "006 | billing  | 95.00",
        "007 | support  | 180.75",
        "008 | billing  | 45.00",
    ]

    print("Running data pipeline...")
    result = process_pipeline(raw_data)
    print(f"Processed {result.get('total_records', 0)} records")
    print(f"Categories: {list(result.get('summary', {}).keys())}")
    if result.get("priority"):
        print(f"Priority item: {result['priority']}")
    print("Pipeline complete.")


if __name__ == "__main__":
    main()
