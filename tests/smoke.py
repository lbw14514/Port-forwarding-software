"""内核冒烟测试 起一个回显目标 用给定内核转发 断言双向字节一致

用法
  python tests/smoke.py <内核可执行文件>            # 旧写法 与 C++ 用法兼容
  python tests/smoke.py -- <任意启动命令>           # 通用写法 监听四元组追加在命令后面
  命令里出现 {listen_host} {listen_port} {target_host} {target_port} 时按占位替换
  不再追加四元组 给用 --flag 传参的内核用
  例 python tests/smoke.py -- python src/forward.py
     python tests/smoke.py -- java -cp build/java Forward
     python tests/smoke.py -- node kernel/middle.js --kernel node
     python tests/smoke.py -- node kernel/middle.js --kernel node --listen-port {listen_port} \
         --target-port {target_port} --listen-host {listen_host} --target-host {target_host}
"""
import argparse
import os
import socket
import subprocess
import sys

# Windows 控制台默认 cp1252 直接打印中文会抛 UnicodeEncodeError
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
import threading
import time

BANNER = b"target-ready\n"
PING = b"ping"
BODY_BYTES = 256 * 1024
CONNECTIONS = 2


def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]
    finally:
        s.close()


def echo_server(port, ready, stop):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(8)
    srv.settimeout(0.2)
    ready.set()
    try:
        while not stop.is_set():
            try:
                conn, _ = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=echo_conn, args=(conn,), daemon=True).start()
    finally:
        srv.close()


def echo_conn(conn):
    try:
        conn.settimeout(10)
        # 先主动发一行 证明目标到客户端方向也是通的
        conn.sendall(BANNER)
        while True:
            data = conn.recv(4096)
            if not data:
                break
            conn.sendall(data)
    except OSError:
        pass
    finally:
        try:
            conn.close()
        except OSError:
            pass


def recv_exact(conn, size):
    buf = bytearray()
    while len(buf) < size:
        chunk = conn.recv(size - len(buf))
        if not chunk:
            raise AssertionError(f"连接提前关闭 期望 {size} 字节 实际 {len(buf)} 字节")
        buf.extend(chunk)
    return bytes(buf)


def wait_listening(host, port, deadline, process):
    last = None
    while time.time() < deadline:
        if process.poll() is not None:
            out, err = process.communicate()
            raise AssertionError(
                f"内核提前退出 返回码 {process.returncode}\nstdout: {out.strip()}\nstderr: {err.strip()}"
            )
        try:
            probe = socket.create_connection((host, port), timeout=0.5)
            probe.close()
            return
        except OSError as error:
            last = error
            time.sleep(0.1)
    raise AssertionError(f"内核未在超时前监听 {host}:{port} 最后一次错误 {last}")


def round_trip(host, port, payload):
    conn = socket.create_connection((host, port), timeout=10)
    try:
        conn.settimeout(10)
        banner = recv_exact(conn, len(BANNER))
        assert banner == BANNER, f"目标到客户端方向异常 收到 {banner!r}"
        conn.sendall(payload)
        echoed = recv_exact(conn, len(payload))
        assert echoed == payload, "客户端到目标方向字节被改写"
    finally:
        conn.close()


def parse(argv):
    if "--" in argv:
        cut = argv.index("--")
        head, tail = argv[:cut], argv[cut + 1:]
    else:
        head, tail = argv, []
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--port-base", type=int, default=0,
                        help="监听端口基址 0 表示自动挑空闲端口")
    parser.add_argument("--timeout", type=float, default=30.0, help="等待内核监听的超时秒数")
    known, rest = parser.parse_known_args(head)
    command = tail if tail else rest
    if not command:
        parser.error("缺少内核启动命令 用 -- 分隔 例如 smoke.py -- python src/forward.py")
    return known, command


def build_argv(command, listen_port, target_port):
    values = {
        "{listen_host}": "127.0.0.1",
        "{listen_port}": str(listen_port),
        "{target_host}": "127.0.0.1",
        "{target_port}": str(target_port),
    }
    if any(field in token for token in command for field in values):
        argv = []
        for token in command:
            for field, value in values.items():
                token = token.replace(field, value)
            argv.append(token)
        return argv
    return command + [values["{listen_host}"], values["{listen_port}"],
                      values["{target_host}"], values["{target_port}"]]


def main():
    options, command = parse(sys.argv[1:])
    listen_port = options.port_base or free_port()
    target_port = free_port() if not options.port_base else options.port_base + 1
    if target_port == listen_port:
        target_port = free_port()

    stop = threading.Event()
    ready = threading.Event()
    threading.Thread(target=echo_server, args=(target_port, ready, stop), daemon=True).start()
    if not ready.wait(5):
        raise SystemExit("回显目标没有起来")

    argv = build_argv(command, listen_port, target_port)
    print("运行 " + " ".join(argv), flush=True)
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    try:
        wait_listening("127.0.0.1", listen_port, time.time() + options.timeout, process)
        payload = PING + os.urandom(BODY_BYTES)
        for index in range(CONNECTIONS):
            round_trip("127.0.0.1", listen_port, payload)
            print(f"第 {index + 1} 条连接双向 {len(payload)} 字节一致", flush=True)
    finally:
        stop.set()
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(5)
        out, err = process.communicate()
        if out.strip():
            print(out.strip(), flush=True)
        if err.strip():
            print(err.strip(), file=sys.stderr, flush=True)
    print("冒烟通过", flush=True)


if __name__ == "__main__":
    main()
