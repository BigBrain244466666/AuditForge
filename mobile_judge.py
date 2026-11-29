"""Start an isolated, read-only synthetic judge preview on a specified LAN IPv4 address.
Run from the v4.2 backend. Never port-forward this plain HTTP service.
"""
import argparse
import ipaddress
import os
import secrets
from pathlib import Path

BASE = Path(__file__).resolve().parent


def permitted_host(value):
    try:
        host = ipaddress.IPv4Address(value)
    except ipaddress.AddressValueError as exc:
        raise argparse.ArgumentTypeError('Provide the computer\'s Wi-Fi IPv4 address, e.g. 192.168.1.20.') from exc
    allowed = ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '127.0.0.0/8')
    if not any(host in ipaddress.IPv4Network(net) for net in allowed):
        raise argparse.ArgumentTypeError('Use a private IPv4 or loopback address. Wildcard and public IPs are not allowed.')
    return str(host)


def configuration(host, port):
    # Override even a previous shell's company path, passwords and training flags.
    os.environ.update(
        AUDITFORGE_JUDGE_MODE='1', AUDITFORGE_JUDGE_WRITE='0',
        AUDITFORGE_STATE=str(BASE / 'private-mobile-judge'),
        AUDITFORGE_DATA=str(BASE / 'private-mobile-judge' / 'unused.zip'),
        AUDITFORGE_ALLOW_AI='0', AUDITFORGE_PRODUCTION='0',
        AUDITFORGE_PUBLIC_URL=f'http://{host}:{port}',
        AUDITFORGE_SECRET=secrets.token_hex(32),
        SPUR_API_KEY='', SPUR_VISION_API_KEY='', SPUR_FALLBACK_API_KEY='',
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', type=permitted_host, default='127.0.0.1', help='Your computer\'s actual private IPv4 address (not 0.0.0.0).')
    parser.add_argument('--port', type=int, default=8002)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error('Port must be between 1024 and 65535.')
    if not (BASE / 'app.py').exists():
        parser.error('Copy this script into the existing AuditForge v4.2 backend folder first.')
    configuration(args.host, args.port)
    os.chdir(BASE)
    print(f'Read-only SYNTHETIC judge preview: http://{args.host}:{args.port}/', flush=True)
    print('Use on a trusted LAN only. No company data or external AI is used. Do not expose this raw HTTP port publicly.', flush=True)
    import uvicorn
    uvicorn.run('app:app', host=args.host, port=args.port, workers=1, proxy_headers=False)


if __name__ == '__main__':
    main()
