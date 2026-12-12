"""Execute actual installed-package parsing with spawn-safe process entry."""

import json

from docintel.demo import run_demo

if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
