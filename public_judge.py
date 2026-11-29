"""Public cloud launcher: read-only, generated synthetic records only."""
import os
import re
import secrets
import tempfile
from pathlib import Path
BASE = Path(__file__).resolve().parent

def configure():
    origin = (os.getenv('AUDITFORGE_PUBLIC_URL') or os.getenv('RENDER_EXTERNAL_URL') or '').rstrip('/')
    if not re.fullmatch(r'https://[A-Za-z0-9.-]+(?::[0-9]+)?', origin):
        raise RuntimeError('Set AUDITFORGE_PUBLIC_URL to the exact HTTPS origin, or deploy on Render.')
    state = Path(tempfile.mkdtemp(prefix='auditforge-public-judge-'))
    os.environ.update(AUDITFORGE_JUDGE_MODE='1', AUDITFORGE_JUDGE_WRITE='0',
        AUDITFORGE_STATE=str(state), AUDITFORGE_DATA=str(state/'unused.zip'),
        AUDITFORGE_COMPANY='Synthetic Works (judge demo)', AUDITFORGE_ALLOW_AI='0',
        AUDITFORGE_PRODUCTION='1', AUDITFORGE_PUBLIC_URL=origin,
        AUDITFORGE_ADMIN_PASSWORD=secrets.token_urlsafe(32),
        AUDITFORGE_CLIENT_PASSWORD=secrets.token_urlsafe(32),
        AUDITFORGE_SECRET=secrets.token_hex(32), SPUR_API_KEY='',
        SPUR_VISION_API_KEY='', SPUR_FALLBACK_API_KEY='')
    return origin

def main():
    origin=configure(); port=int(os.getenv('PORT','10000'))
    if not 1<=port<=65535: raise ValueError('Invalid PORT')
    os.chdir(BASE)
    print(f'AuditForge public read-only synthetic judge demo: {origin}',flush=True)
    import uvicorn
    uvicorn.run('app:app',host='0.0.0.0',port=port,workers=1,proxy_headers=False)

if __name__=='__main__':main()
