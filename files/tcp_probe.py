#!/usr/bin/env python3
"""TCP probe of check.yml: connects, optionally sends a line and expects a regular expression in the answer.

Runs on the controller (the job container), so the device is not loaded by SSH sessions. Exit code 0 = condition
met, 1 = not met (the message names the reason).
usage: tcp_probe.py HOST PORT TIMEOUT_SECONDS [SEND [EXPECT_REGEX]]
"""
import re
import socket
import sys


def main():
    host, port, timeout = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
    send = sys.argv[4] if len(sys.argv) > 4 else ""
    expect = sys.argv[5] if len(sys.argv) > 5 else ""
    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            sock.settimeout(timeout)
            if send:
                sock.sendall((send + "\n").encode())
            if not expect:
                print("connected to %s:%d" % (host, port))
                return 0
            data = b""
            while True:
                try:
                    chunk = sock.recv(4096)
                except socket.timeout:
                    break
                if not chunk:
                    break
                data += chunk
                if re.search(expect, data.decode(errors="replace")):
                    print("answer matches %r: %r" % (expect, data.decode(errors="replace").strip()))
                    return 0
            print("answer %r does not match %r" % (data.decode(errors="replace").strip(), expect))
            return 1
    except OSError as e:
        print("cannot talk to %s:%d: %s" % (host, port, e))
        return 1


if __name__ == "__main__":
    sys.exit(main())
