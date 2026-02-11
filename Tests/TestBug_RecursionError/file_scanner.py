"""
File System Scanner

Recursively scans directories, collects file metadata,
and builds a tree structure for display.
"""

import os


def build_tree(path, depth=0, max_depth=10):
    """Build a tree representation of a directory structure."""
    if depth > max_depth:
        return {"name": os.path.basename(path), "type": "truncated"}

    node = {
        "name": os.path.basename(path) or path,
        "type": "directory",
        "children": [],
    }

    try:
        entries = sorted(os.listdir(path))
    except PermissionError:
        node["type"] = "permission_denied"
        return node

    for entry in entries:
        full_path = os.path.join(path, entry)
        if os.path.isdir(full_path):
            child = build_tree(full_path, depth + 1, max_depth)
            node["children"].append(child)
        else:
            node["children"].append({
                "name": entry,
                "type": "file",
                "size": os.path.getsize(full_path),
            })
    return node


def flatten_tree(node, prefix=""):
    """Flatten a tree structure into a list of paths."""
    results = []
    current = os.path.join(prefix, node["name"])
    results.append(current)

    if "children" in node:
        for child in node["children"]:
            # BUG: calls flatten_tree recursively but passes the same node
            # if child has no 'name' key, it reuses the parent - infinite recursion
            results.extend(flatten_tree(child if "name" in child else node, current))
    return results


def count_by_extension(tree):
    """Count files grouped by extension."""
    counts = {}

    def _walk(node):
        if node["type"] == "file":
            _, ext = os.path.splitext(node["name"])
            ext = ext.lower() or "(no extension)"
            counts[ext] = counts.get(ext, 0) + 1
        for child in node.get("children", []):
            _walk(child)

    _walk(tree)
    return counts


def find_large_files(tree, threshold_bytes=1_000_000):
    """Find files larger than threshold."""
    large = []

    def _walk(node, path=""):
        current = os.path.join(path, node["name"])
        if node["type"] == "file" and node.get("size", 0) > threshold_bytes:
            large.append({"path": current, "size": node["size"]})
        for child in node.get("children", []):
            _walk(child, current)

    _walk(tree)
    return large


def scan_and_report(path):
    """Full scan: build tree, flatten paths, count extensions."""
    print(f"Scanning: {path}")
    tree = build_tree(path, max_depth=3)
    paths = flatten_tree(tree)
    ext_counts = count_by_extension(tree)
    large_files = find_large_files(tree)

    return {
        "root": path,
        "total_paths": len(paths),
        "extension_counts": ext_counts,
        "large_files": large_files,
    }


def main():
    # Create a tree with a corrupted entry (missing "name" key)
    # This simulates data from an external source that doesn't follow the schema
    tree = {
        "name": "project",
        "type": "directory",
        "children": [
            {"name": "readme.md", "type": "file", "size": 1024},
            {"name": "src", "type": "directory", "children": [
                {"name": "main.py", "type": "file", "size": 2048},
                {"type": "file", "size": 512},  # Corrupted: missing "name" key
            ]},
        ],
    }
    paths = flatten_tree(tree)
    ext_counts = count_by_extension(tree)
    print(f"Total items: {len(paths)}")
    print(f"Extensions: {ext_counts}")


if __name__ == "__main__":
    main()
