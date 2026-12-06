"""IPv4 TCP listener for the SitePulse Phase 1 bind demonstration."""
import argparse
import json
import socket

from backend.network import classify_peer

PORT = 9000
MAX_HOLD_SECONDS = 120
MAX_MESSAGE_BYTES = 1024


def open_listener(bind: str, port: int) -> socket.socket:
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        listener.bind((bind, port))
        listener.listen()
    except OSError:
        listener.close()
        raise
    return listener


def handle_connection(connection: socket.socket):
    client_ip, client_port = connection.getpeername()
    server_ip, server_port = connection.getsockname()
    result = {
        'client_ip': client_ip, 'client_port': client_port,
        'server_ip': server_ip, 'server_port': server_port,
        'classification': classify_peer(client_ip, server_ip).upper(),
    }
    connection.settimeout(5)
    try:
        with connection.makefile('rb') as stream:
            message = stream.readline(MAX_MESSAGE_BYTES + 1)
            if len(message) > MAX_MESSAGE_BYTES or not message.endswith(b'\n'):
                return
        reply = json.dumps(result)
        connection.sendall((reply + '\n').encode('ascii'))
        print(reply, flush=True)
        # Keep the four-tuple ESTABLISHED until the client closes or the hold expires.
        connection.settimeout(MAX_HOLD_SECONDS)
        connection.recv(1)
    except OSError:
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bind', choices=('127.0.0.1', '0.0.0.0'), default='127.0.0.1')
    parser.add_argument('--port', type=int, default=PORT)
    args = parser.parse_args()
    try:
        with open_listener(args.bind, args.port) as listener:
            host, port = listener.getsockname()
            print(f'Listening on {host}:{port}', flush=True)
            while True:
                connection, _ = listener.accept()
                with connection:
                    handle_connection(connection)
    except KeyboardInterrupt:
        return 0
    except OSError as error:
        parser.exit(1, f'Listener {args.bind}:{args.port} failed: {error}\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
