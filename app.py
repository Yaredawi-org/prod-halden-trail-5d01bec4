import sys, json
from engine import Engine

def main():
    engine = Engine()
    while True:
        line = sys.stdin.readline()
        if not line:
            break
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            continue
        engine.handle(request)

if __name__ == "__main__":
    main()
