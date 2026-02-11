import json
import sys


def main():
    payload = json.loads(sys.stdin.read() or "{}")
    code = payload.get("code", "")
    exec_globals = {}
    try:
        exec(code, exec_globals)
        result = {"success": True}
    except Exception as exc:
        result = {"success": False, "error": str(exc)}
    sys.stdout.write(json.dumps(result))


if __name__ == "__main__":
    main()
