"""Compare each standalone checker's CLI output against the recorded cases."""

import argparse
import difflib
import json
from pathlib import Path
import subprocess
import sys

GOLDEN = Path(__file__).with_name("golden.json")
SCRIPTS = GOLDEN.resolve().parents[1] / "scripts"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update", action="store_true",
                        help="record current stdout and exit codes")
    args = parser.parse_args()
    cases = json.loads(GOLDEN.read_text(encoding="utf-8"))
    failed = False
    for case in cases:
        command = ["python3", str(SCRIPTS / case["script"]), *case["args"], "-"]
        run = subprocess.run(command, input=case["html"], capture_output=True,
                             encoding="utf-8")
        label = f'{case["name"]} ({case["script"]})'
        if run.stderr or run.returncode not in (0, 1):
            if case["exit"] != run.returncode:
                print(f"{label}: unexpected exit {run.returncode} or stderr: {run.stderr}")
            else:
                print(f"{label}: stdout differs")
            failed = True
        elif args.update:
            case.update(stdout=run.stdout, exit=run.returncode)
        elif (case["stdout"], case["exit"]) != (run.stdout, run.returncode):
            failed = True
            print(f'{label}: expected exit {case["exit"]}, got {run.returncode}')
            print("".join(difflib.unified_diff(
                case["stdout"].splitlines(True), run.stdout.splitlines(True),
                fromfile="expected", tofile="actual")), end="")

    if args.update and not failed:
        GOLDEN.write_text(json.dumps(cases, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")
    print(f"{len(cases)} cases")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
