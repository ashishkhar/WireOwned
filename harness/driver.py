"""Run one service in this process and compare its replies.

Usage: driver.py FOLDER PROTOCOL IDENTITY NAMES JOB

FOLDER holds run_service.py. NAMES and JOB are JSON objects written by
test_field_injection.py. The service needs a connection handler
handle_connection(reader, writer, ...) and a module-level function
chat(prompt, payload) that returns the answer object. SSH uses asyncssh classes
instead of the handler. The driver replaces chat, so no model is contacted.

Clock and randomness are fixed. Each run starts in a fresh fork, so two runs
with the same answer give the same bytes. The client messages are at the end.
"""

import asyncio, importlib.util, inspect, itertools, json, os, pickle, struct, sys, time, traceback
folder, proto, identity, names, job = sys.argv[1:6]
names, job = json.loads(names), json.loads(job)
sys.path[:0] = [folder, *names["python_path"]]
spec = importlib.util.spec_from_file_location("run_service", folder + "/run_service.py")
svc = importlib.util.module_from_spec(spec)
sys.modules["run_service"] = svc
spec.loader.exec_module(svc)

async def nodelay(*_, **__): return None
svc.async_response_delay = nodelay
if hasattr(svc, "LIBRARY"):  # response store
    svc.LIBRARY.lookup = lambda *_, **__: None
    svc.LIBRARY.record_observation = lambda *_, **__: None
for name in [n for n in dir(svc) if n.startswith(("_log_", "_write_log", "_schedule_capture"))]:
    setattr(svc, name, lambda *_, **__: None)
count = itertools.count(1)
os.urandom = lambda n: (next(count).to_bytes(4, "big") * (n // 4 + 1))[:n]
now = time.time()
time.time = lambda: now
import datetime as dt
class Fixed(dt.datetime):
    @classmethod
    def now(cls, tz=None): return cls.fromtimestamp(now, tz)
for module in list(sys.modules.values()):
    for name, value in list(vars(module).items()) if hasattr(module, "__dict__") else []:
        if value is dt.datetime and module is not dt: setattr(module, name, Fixed)
for name in ("_now", "_http_date"):
    if hasattr(svc, name):
        fixed = getattr(svc, name)()
        setattr(svc, name, lambda *_, _v=fixed, **__: _v)

class Transport:
    def pause_reading(self): pass
    def resume_reading(self): pass
    def is_closing(self): return False
    def get_extra_info(self, *_): return None

class Writer:
    def __init__(self): self.buf, self.transport = bytearray(), Transport()
    def write(self, data): self.buf += data
    def writelines(self, parts): self.buf += b"".join(parts)
    def get_extra_info(self, key, default=None):
        return {"peername": ("127.0.0.1", 40000), "sockname": ("127.0.0.1", 1)}.get(key, default)
    async def drain(self): pass
    def close(self): pass
    def is_closing(self): return False
    async def wait_closed(self): pass

async def drive(steps, answer, calls):
    def chat(_, payload, **__):
        calls.append(1)
        out = json.loads(json.dumps(answer))
        if (payload.get("packet") or {}).get("packet_type") == "CONNECT":
            out.update(packet_type="CONNACK", granted_qos=[], deliver_messages=[])
        return out
    svc.chat = chat
    if proto == "ssh":
        return await drive_ssh(steps)
    reader, writer = asyncio.StreamReader(), Writer()
    known = {"https": False, "tls": False, "port": 587, "server_port": 80, "ssl_ctx": None}
    wanted = inspect.signature(svc.handle_connection).parameters
    task = asyncio.create_task(svc.handle_connection(reader, writer, **{k: v for k, v in known.items() if k in wanted}))
    for step in steps:
        await settle(writer, task)
        start = len(writer.buf)
        reader.feed_data(step(bytes(writer.buf)) if callable(step) else step)
        for _ in range(400):
            if len(writer.buf) > start or task.done(): break
            await asyncio.sleep(0.005)
    await settle(writer, task)
    reader.feed_eof()
    await asyncio.wait_for(task, 10)
    return bytes(writer.buf)

async def settle(writer, task):
    size = -1
    while size != len(writer.buf) and not task.done():
        size = len(writer.buf)
        await asyncio.sleep(0.03)

async def drive_ssh(steps):
    import asyncssh
    key = asyncssh.generate_private_key("ssh-ed25519")
    server = await asyncssh.create_server(getattr(svc, names["ssh_server"]), "127.0.0.1", 0, server_host_keys=[key],
                                          process_factory=getattr(svc, names["ssh_process"]))
    port = server.sockets[0].getsockname()[1]
    async with asyncssh.connect("127.0.0.1", port, username="admin", password="x", known_hosts=None,
                                client_keys=None, config=None, agent_path=None) as conn:
        done = await asyncio.wait_for(conn.run(steps[0]), 10)
    server.close()
    return repr((done.stdout, done.stderr, done.exit_status, done.exit_signal)).encode()

def reply(steps, answer):
    # A fork per run gives every run the same counters, tables and file tree.
    r, w = os.pipe()
    pid = os.fork()
    if not pid:
        try:
            calls = []
            out = (asyncio.run(drive(steps, answer, calls)), len(calls))
        except BaseException:
            out = (traceback.format_exc(), -1)
        with os.fdopen(w, "wb") as fh: pickle.dump(out, fh)
        os._exit(0)
    os.close(w)
    with os.fdopen(r, "rb") as fh: out = pickle.load(fh)
    os.waitpid(pid, 0)
    assert out[1] > 0, f"the model was not called: {out}"
    return out[0]

# Client side of each protocol.
def lv(data): return bytes([len(data)]) + data
def smb(command, body, mid, tree=0, credits=1):
    def build(seen):
        sid = 0
        for part in seen.split(b"\xfeSMB")[1:]:
            sid = struct.unpack_from("<Q", b"\xfeSMB" + part, 40)[0] or sid
        msg = struct.pack("<4sHHIHHIIQIIQ16s", b"\xfeSMB", 64, 1, 0, command, credits, 0, 0, mid, 0, tree, sid, b"") + (body(seen) if callable(body) else body)
        return struct.pack(">I", len(msg)) + msg
    return build
def blob(token): return struct.pack("<HBBIIHHQ", 25, 0, 1, 0, 0, 88, len(token), 0) + token
def last_tree(seen): return struct.unpack_from("<I", b"\xfeSMB" + seen.split(b"\xfeSMB")[-1], 36)[0]
def create(seen):
    name = "reports\\q3.txt".encode("utf-16-le")
    return struct.pack("<HBBIQQIIIIIHHII", 57, 0, 0, 2, 0, 0, 0x1, 0, 7, 1, 0, 120, len(name), 0, 0) + name
def read(seen):
    body = seen.split(b"\xfeSMB")[-1]
    return struct.pack("<HBBIQ16sIIIIHH", 49, 0x50, 0, 4096, 0, b"\xff" * 16, 0, 0, 0, 0, 0, 0) + b"\0"
def ntlm(kind):
    if kind == 1: return b"NTLMSSP\0" + struct.pack("<II", 1, 0x00088207) + b"\0" * 16
    return b"NTLMSSP\0" + struct.pack("<I", 3) + struct.pack("<HHI", 0, 0, 72) * 6 + struct.pack("<I", 0x00088205) + b"\0" * 8
UNC = "\\\\h\\C$".encode("utf-16-le")
LOGIN = struct.pack("<IIB23x", 0x0001 | 0x0200 | 0x8000 | 0x80000, 1 << 24, 33) + b"root\0" + b"\0" + b"mysql_native_password\0"
def packet(seq, data): return len(data).to_bytes(3, "little") + bytes([seq]) + data
TPKT = lambda body: struct.pack(">BBH", 3, 0, len(body) + 4) + body
CORE = struct.pack("<IHHHHII", 0x80004, 1024, 768, 0xCA01, 0xAA03, 1033, 2600) + "ZED-PC".encode("utf-16-le").ljust(32, b"\0")
GCC = b"Duca" + bytes([len(CORE) + 4]) + struct.pack("<HH", 0xC001, len(CORE) + 4) + CORE
CONNECT = b"\x7f\x65" + bytes([len(GCC)]) + GCC
COOKIE = b"Cookie: mstshash=zed\r\n"
STEPS = {
    "http": [b"GET /zz/q HTTP/1.1\r\nHost: a\r\n\r\n"],
    "ssh": ["frobnicate --all"],
    "smtp": [b"EHLO a.example\r\n", b"FROB zed\r\n" if identity == "windows" else b"VRFY zed.quux\r\n"],
    "pop3": [b"USER zed.quux\r\n", b"PASS x\r\n", b"STAT\r\n", b"LIST\r\n"],
    "mysql": [packet(1, LOGIN), packet(0, b"\x03" + f"SELECT zed FROM {names['schema']}.{names['table']}".encode())],
    "mqtt": [b"\x10\x0f\x00\x04MQTT\x04\x02\x00\x3c\x00\x03zed", b"\x82\x0a\x00\x07\x00\x05zed/q\x01"],
    "smb": [smb(0, struct.pack("<HHHHI16sQ", 36, 1, 1, 0, 0, b"g" * 16, 0) + struct.pack("<H", 0x0302), 0),
            smb(1, blob(ntlm(1)), 1), smb(1, blob(ntlm(3)), 2),
            smb(3, struct.pack("<HHHH", 9, 0, 72, len(UNC)) + UNC, 3),
            lambda seen: smb(5, create, 4, last_tree(seen))(seen),
            lambda seen: smb(8, read, 5, last_tree(seen))(seen)],
    "rdp": [TPKT(bytes([6 + len(COOKIE)]) + b"\xe0\0\0\0\0\0" + COOKIE),
            TPKT(b"\x02\xf0\x80" + CONNECT), TPKT(b"\x02\xf0\x80\x28"), TPKT(b"\x02\xf0\x80\x38\0\x07\x03\xeb")],
}[proto]

# Messages for values.json: later commands on the same connection follow the varied answer.
if job.get("messages"):
    STEPS = {
        "smtp": [b"EHLO a.example\r\n", b"FROB zed\r\n", b"EHLO a.example\r\n", b"MAIL FROM:<a@a.example>\r\n", b"RSET\r\n"],
        "pop3": [b"USER zed.quux\r\n", b"PASS x\r\n", b"FROB\r\n", b"STAT\r\n", b"LIST\r\n"],
        "mqtt": [*STEPS, b"\x82\x0a\x00\x08\x00\x05zed/q\x01", b"\xc0\x00"],
        "mysql": [*STEPS, packet(0, b"\x0e"), packet(0, b"\x03SELECT 1")],
    }.get(proto, STEPS)
    if job["messages"] == "before login":  # POP3 status: no login, since a rejected login takes the text of the service
        STEPS = [b"FROB\r\n", b"CAPA\r\n", b"NOOP\r\n"]

base, control, fields = job["base"], job["control"], job["fields"]
plain = reply(STEPS, base)
print(json.dumps({
    "bytes": len(plain),
    "deterministic": bool(plain) and plain == reply(STEPS, base),
    "control_changed": None if control is None else reply(STEPS, {**base, **control}) != plain,
    "equal": [reply(STEPS, {**base, **field}) == plain for field in fields],
}))
