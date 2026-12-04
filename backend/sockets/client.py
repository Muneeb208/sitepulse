"""Send a message to the SitePulse TCP listener and print its reply."""
import argparse
import socket
import time

PORT = 9000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('host')
    parser.add_argument('--port', type=int, default=PORT)
    parser.add_argument('--message', default='Hello, SitePulse')
    parser.add_argument('--hold', type=int, choices=range(0, 116), default=0,
                        metavar='SECONDS', help='keep the connection open for 0 to 115 seconds')
    args = parser.parse_args()
    message = args.message.encode('utf-8')
    if not message or b'\n' in message or len(message) > 1023:
        parser.error('message must be one line of 1 to 1023 UTF-8 bytes')
    try:
        with socket.create_connection((args.host, args.port), timeout=5) as connection:
            connection.sendall(message + b'\n')
            with connection.makefile('r', encoding='ascii') as stream:
                reply = stream.readline(1024)
            if not reply.endswith('\n'):
                parser.exit(1, 'The server closed without a complete reply.\n')
            print(reply.rstrip(), flush=True)
            time.sleep(args.hold)
    except (OSError, UnicodeError) as error:
        parser.exit(1, f'Connection to {args.host}:{args.port} failed: {error}\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
