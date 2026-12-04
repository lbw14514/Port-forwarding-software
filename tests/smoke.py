import socket, subprocess, sys, threading

def echo_server(port):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", port)); s.listen(1)
    c, _ = s.accept()
    c.sendall(c.recv(1024)); c.close(); s.close()

def main(kernel):
    base = 39000
    threading.Thread(target=echo_server, args=(base + 1,), daemon=True).start()
    p = subprocess.Popen([kernel, "127.0.0.1", str(base), "127.0.0.1", str(base + 1)])
    c = socket.create_connection(("127.0.0.1", base), timeout=5)
    c.sendall(b"ping"); assert c.recv(4) == b"ping"
    c.close(); p.terminate()

if __name__ == "__main__":
    main(sys.argv[1])
