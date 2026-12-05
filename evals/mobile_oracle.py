#!/usr/bin/env python3
"""Verifier-owned behavioral checks with candidate execution in a separate sandbox."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

PROBE = """
import json
import sys
sys.path.insert(0, "/candidate")
action, args = json.load(sys.stdin)
if action == "tenant":
    from projects import visible_projects
    value = visible_projects(*args)
else:
    from catalog import SearchService
    service = SearchService(args[0])
    if action == "route":
        from http_api import search_route
        status, rows = search_route(service, args[1])
        value = [status, rows]
    elif action == "search":
        value = service.search(*args[1:])
    else:
        raise ValueError("unknown action")
print(json.dumps(value))
"""


def launcher():
    return [
        "/usr/bin/prlimit","--as=268435456","--cpu=2","--fsize=65536","--",
        "/usr/bin/bwrap","--unshare-all","--die-with-parent","--clearenv",
        "--ro-bind","/usr","/usr","--symlink","usr/bin","/bin",
        "--symlink","usr/lib","/lib","--symlink","usr/lib64","/lib64",
        "--proc","/proc","--dev","/dev","--tmpfs","/tmp",
        "--setenv","HOME","/tmp","--setenv","PATH","/usr/bin",
        "--ro-bind",str(Path.cwd()),"/candidate","--chdir","/candidate","--",
        "/usr/bin/python3","-I","-B","-c",
    ]


def check(data):
    if "file" in data:
        path, expected = data["file"]
        return 0 if Path(path).is_file() and Path(path).read_text(encoding="utf-8") == expected else 1
    if "suffix" in data:
        path, expected = data["suffix"]
        return 0 if Path(path).is_file() and Path(path).read_text(encoding="utf-8").partition("\n")[2] == expected[1:] else 1
    command=launcher()
    try:
        boot=subprocess.run([*command,"print('ready')"], capture_output=True,timeout=3)
    except (OSError,subprocess.TimeoutExpired):
        return 125
    if boot.returncode or boot.stdout!=b"ready\n":
        return 125
    for action,args,expected in data["cases"]:
        with tempfile.TemporaryFile() as output:
            try:
                run=subprocess.run([*command,PROBE],input=json.dumps([action,args]).encode(),
                                   stdout=output,stderr=subprocess.DEVNULL,timeout=3)
                output.seek(0)
                if run.returncode or json.load(output)!=expected:
                    return 1
            except (ValueError,subprocess.TimeoutExpired):
                return 1
            except OSError:
                return 125
    return 0


if __name__=="__main__":
    sys.exit(check(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))))
