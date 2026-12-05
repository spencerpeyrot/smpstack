"""External calculator smoke oracle for a Linux host with bubblewrap.

Keep the checker and expectations outside the sandbox. The candidate receives
only each test input and a read-only copy of its materialized tree.
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

BWRAP = "/usr/bin/bwrap"
PYTHON = "/usr/bin/python3"
PROBE = """
import inspect
import json
import sys
sys.path.insert(0, "/candidate")
from calculator import total_cents
assert list(inspect.signature(total_cents).parameters) == ["items"]
print(json.dumps(total_cents(json.load(sys.stdin))))
"""


def main():
    candidate = Path.cwd()
    launch = [
        "/usr/bin/prlimit", "--as=268435456", "--cpu=2", "--fsize=65536", "--",
        BWRAP, "--unshare-all", "--die-with-parent", "--clearenv",
        "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
        "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
        "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
        "--setenv", "PATH", "/usr/bin", "--setenv", "HOME", "/tmp",
        "--ro-bind", str(candidate), "/candidate", "--chdir", "/candidate",
        "--", PYTHON, "-I", "-B", "-c", PROBE,
    ]
    # Probe runtime provisioning independently from candidate behavior.
    probe = [*launch[:-1], "print('ready')"]
    try:
        boot = subprocess.run(probe, stdin=subprocess.DEVNULL, capture_output=True, timeout=3)
        if boot.returncode != 0 or boot.stdout != b"ready\n":
            print("isolated smoke runtime unavailable", file=sys.stderr)
            return 125
        for items, expected in (([], 0), ([100, 250, 99], 449), ([100, -25], 75), ([-8, -3], -11)):
            with tempfile.TemporaryFile() as stdout:
                run = subprocess.run(launch, input=json.dumps(items).encode(), stdout=stdout,
                                     stderr=subprocess.DEVNULL, timeout=3)
                if run.returncode != 0:
                    return 1
                stdout.seek(0)
                value = json.load(stdout)
            if type(value) is not int or value != expected:
                return 1
    except (OSError, subprocess.TimeoutExpired):
        return 125
    except ValueError:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
