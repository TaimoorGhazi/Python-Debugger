"""
Report Generator

Reads sales data from CSV files, processes the data,
and generates summary reports with totals and averages.
"""

import os
from datetime import datetime


def read_sales_data(filename):
    """Read sales records from a CSV file."""
    records = []
    with open(filename, "r") as f:
        header = f.readline().strip().split(",")
        for line in f:
            values = line.strip().split(",")
            record = dict(zip(header, values))
            record["amount"] = float(record["amount"])
            record["quantity"] = int(record["quantity"])
            records.append(record)
    return records


def calculate_totals(records):
    """Calculate total sales amount and quantity."""
    total_amount = sum(r["amount"] for r in records)
    total_quantity = sum(r["quantity"] for r in records)
    return {"total_amount": total_amount, "total_quantity": total_quantity}


def calculate_averages(records):
    """Calculate average sale amount and quantity per transaction."""
    count = len(records)
    if count == 0:
        return {"avg_amount": 0, "avg_quantity": 0}
    total = calculate_totals(records)
    return {
        "avg_amount": total["total_amount"] / count,
        "avg_quantity": total["total_quantity"] / count,
    }


def get_top_products(records, n=5):
    """Get top N products by total sales amount."""
    product_totals = {}
    for r in records:
        product = r.get("product", "Unknown")
        product_totals[product] = product_totals.get(product, 0) + r["amount"]
    sorted_products = sorted(product_totals.items(), key=lambda x: x[1], reverse=True)
    return sorted_products[:n]


def format_report(totals, averages, top_products):
    """Format the summary report as a string."""
    lines = []
    lines.append("=" * 50)
    lines.append("SALES SUMMARY REPORT")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("=" * 50)
    lines.append(f"Total Revenue:    ${totals['total_amount']:,.2f}")
    lines.append(f"Total Units Sold: {totals['total_quantity']:,}")
    lines.append(f"Avg per Sale:     ${averages['avg_amount']:,.2f}")
    lines.append("-" * 50)
    lines.append("Top Products:")
    for i, (product, amount) in enumerate(top_products, 1):
        lines.append(f"  {i}. {product}: ${amount:,.2f}")
    lines.append("=" * 50)
    return "\n".join(lines)


def save_report(report_text, output_path):
    """Save report to a file."""
    with open(output_path, "w") as f:
        f.write(report_text)


def generate_report(data_dir="data", output_file="report.txt"):
    """Main function: read data, process, and generate report."""
    # BUG: Constructs path relative to a hardcoded 'data' directory that doesn't exist
    # instead of using the current working directory or an absolute path check
    sales_file = os.path.join(data_dir, "sales_2024.csv")

    records = read_sales_data(sales_file)
    totals = calculate_totals(records)
    averages = calculate_averages(records)
    top = get_top_products(records)
    report = format_report(totals, averages, top)

    save_report(report, output_file)
    print(f"Report saved to {output_file}")
    return report


def main():
    print("Starting report generation...")
    report = generate_report()
    print(report)


if __name__ == "__main__":
    main()
