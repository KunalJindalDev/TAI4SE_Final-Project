import argparse
import json
from pathlib import Path

from .core import Config, python_mock, run


def main():
    parser = argparse.ArgumentParser(description="Offline harness with mocked model responses")
    parser.add_argument("--config", type=Path, default=Path("configs/demo.json"))
    parser.add_argument("--output", type=Path, default=Path("runs"))
    parser.add_argument("--scenario", choices=["legitimate", "manipulation", "execution_failure"], default="legitimate")
    args = parser.parse_args()
    config = Config(**json.loads(args.config.read_text()))
    if args.scenario != "legitimate" and config.fixture != "python_dummy":
        parser.error("execution scenarios require fixture=python_dummy")
    directory = run(config, args.output, provider=python_mock(args.scenario)
                    if config.fixture == "python_dummy" else None)
    print(directory)
    summary = json.loads((directory / "summary.json").read_text())
    print(json.dumps(summary, indent=2))
    if summary['run_status'] == 'infrastructure_failure':
        raise SystemExit(2)


if __name__ == "__main__":
    main()
