"""
Example buggy code for testing the autonomous debugging agent
"""

def calculate_average(numbers):
    """Calculate the average of a list of numbers"""
    total = sum(numbers)
    count = len(numbers)
    return total / count


def process_data(data):
    """Process a list of data items"""
    results = []
    for item in data:
        # Bug: not handling empty lists!
        avg = calculate_average(item)
        results.append(avg)
    return results


if __name__ == "__main__":
    # This will cause a ZeroDivisionError
    test_data = [[1, 2, 3], [4, 5, 6], [], [7, 8, 9]]
    print("Processing data...")
    output = process_data(test_data)
    print(f"Results: {output}")
