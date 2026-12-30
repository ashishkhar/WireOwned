"""Run the state scenarios against an SSH host.

    python scenarios/run.py PORT USER PASSWORD LABEL exec|shell

exec   one command per channel through the OpenSSH client (needs ssh and sshpass)
shell  all commands of a connection in one interactive shell (needs asyncssh)

The host listens on 127.0.0.1. Run it with an account called admin whose home folder is /home/admin, and
reset the host before each run, since the scenarios leave files behind.
"""
import asyncio
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from cases import C as CASES

OPTIONS = ["-F", "/dev/null", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR", "-o", "PubkeyAuthentication=no"]
port, user, password, label, mode = sys.argv[1:6]


def clean(text):
    return (text or "").replace("\r\n", "\n")


def ssh(*args):
    return subprocess.run(["sshpass", "-p", password, "ssh", *OPTIONS, "-p", port, *args], capture_output=True, text=True, errors="replace", timeout=15, stdin=subprocess.DEVNULL)


def over_exec(steps):
    folder, number, last = tempfile.mkdtemp(dir="/tmp"), 0, ("", "")

    def control(command):
        return subprocess.run(["ssh", "-S", f"{folder}/{number}", "-O", command, "x"], capture_output=True).returncode == 0

    def connect():
        for _ in range(8):  # sshpass can type before the prompt is ready
            ssh("-M", "-S", f"{folder}/{number}", "-fN", f"{user}@127.0.0.1")
            if control("check"):
                return
        raise SystemExit("no connection")

    connect()
    for step in steps:
        if step == "RECONNECT":
            control("exit")
            number += 1
            connect()
            continue
        try:
            r = ssh("-S", f"{folder}/{number}", f"{user}@127.0.0.1", step)
            last = (clean(r.stdout) + clean(r.stderr), clean(r.stderr) + clean(r.stdout))
        except subprocess.TimeoutExpired:
            last = ("<timeout>",) * 2
    control("exit")
    return last


async def over_shell(steps):
    import asyncssh

    parts = [[]]
    for step in steps:
        parts.append([]) if step == "RECONNECT" else parts[-1].append(step)
    for part in parts:
        conn = await asyncssh.connect("127.0.0.1", int(port), username=user, password=password, known_hosts=None, client_keys=None, config=None, agent_path=None)
        shell, got, end = await conn.create_process(term_type=None, stderr=asyncssh.STDOUT), "", len(part) - 1
        shell.stdin.write("echo @@go@@\n" + "".join(f"{s}\necho @@{i}@@\n" for i, s in enumerate(part)))
        try:
            async with asyncio.timeout(15):
                while f"@@{end}@@" not in got.replace(f"echo @@{end}@@", ""):
                    data = await shell.stdout.read(4096)
                    if not data:
                        break
                    got += data
        except TimeoutError:
            got += "<timeout>"
        conn.abort()
        body = clean(got).rsplit(f"@@{end}@@", 1)[0].rsplit("@@go@@" if end == 0 else f"@@{end - 1}@@", 1)[-1]
        if "$ " in body:  # the host echoes a prompt
            body = re.sub(r"(?m)^[^\n]*[$#] ?(?=(echo|$))", "", body)
    return (body.strip("\n"),) * 2


async def main():
    rows = []
    for group, name, steps, expected in CASES:
        if mode == "shell" and name == "new channel starts at home":
            continue  # an interactive shell keeps its folder
        outputs = over_exec(steps) if mode == "exec" else await over_shell(steps)
        rows.append(dict(group=group, name=name, ok=any(re.fullmatch(expected, o.strip("\n"), re.S) for o in outputs), want=expected, got=outputs[0][:300]))
    (Path(__file__).parent / "results" / f"{label}_{mode}.json").write_text(json.dumps(rows, indent=1))
    total, met = Counter(r["group"] for r in rows), Counter(r["group"] for r in rows if r["ok"])
    print(label, mode, sum(met.values()), "of", len(rows), {g: f"{met[g]}/{total[g]}" for g in total})
    for r in rows:
        if not r["ok"]:
            print("  not met:", r["group"], "|", r["name"], "|", repr(r["got"][:120]))


asyncio.run(main())
