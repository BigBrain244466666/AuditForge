"""Configure the public synthetic demo on Vercel, before app initialization."""
import hashlib
import hmac
import os
import re
import tempfile
from pathlib import Path


def is_vercel(entrypoint=None):
    """Fail closed on the Vercel runtime even without system environment flags."""
    return (os.getenv('AUDITFORGE_VERCEL_MODE') == '1'
            or os.getenv('VERCEL') == '1'
            or bool(os.getenv('VERCEL_ENV') or os.getenv('VERCEL_URL') or os.getenv('VERCEL_PROJECT_PRODUCTION_URL'))
            or (entrypoint is not None and Path(entrypoint).resolve().is_relative_to('/var/task')))


def configure():
    host = (os.getenv('VERCEL_PROJECT_PRODUCTION_URL') or os.getenv('VERCEL_URL') or '').strip()
    origin = (os.getenv('AUDITFORGE_PUBLIC_URL') or ('https://' + host if host else '')).rstrip('/')
    if not re.fullmatch(r'https://[A-Za-z0-9.-]+(?::[0-9]+)?', origin):
        raise RuntimeError('Configure AUDITFORGE_PUBLIC_URL as the exact public HTTPS URL.')
    seed = os.getenv('AUDITFORGE_VERCEL_SECRET', '')
    if len(seed) < 32:
        raise RuntimeError('Set AUDITFORGE_VERCEL_SECRET to a strong random value of at least 32 characters.')
    def derive(label):
        return hmac.new(seed.encode(), (origin + ':' + label).encode(), hashlib.sha256).hexdigest()
    # Stable path and signing key across cold starts. No persistent company state.
    state = Path('/tmp') / ('auditforge-vercel-' + derive('state')[:24])
    os.environ.update(AUDITFORGE_JUDGE_MODE='1', AUDITFORGE_JUDGE_WRITE='0',
        AUDITFORGE_STATE=str(state), AUDITFORGE_DATA=str(state/'unused.zip'),
        AUDITFORGE_COMPANY='Synthetic Works (judge demo)', AUDITFORGE_ALLOW_AI='0',
        AUDITFORGE_PRODUCTION='1', AUDITFORGE_PUBLIC_URL=origin,
        AUDITFORGE_ADMIN_PASSWORD=derive('admin'), AUDITFORGE_CLIENT_PASSWORD=derive('client'),
        AUDITFORGE_SECRET=derive('session'), SPUR_API_KEY='', SPUR_VISION_API_KEY='',
        SPUR_FALLBACK_API_KEY='')
    return origin
