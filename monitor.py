"""Optional local checkpoint worker. No external AI or website calls."""
import argparse,os,time
from datetime import date
from pathlib import Path
import httpx
from dotenv import load_dotenv
load_dotenv(Path(__file__).with_name('.env'))
p=argparse.ArgumentParser();p.add_argument('--as-of',type=date.fromisoformat);p.add_argument('--interval',type=int,default=0);p.add_argument('--port',type=int,default=8000);args=p.parse_args()
if args.interval and args.interval<60:p.error('Minimum interval: 60 seconds')
if not 1<=args.port<=65535:p.error('Invalid port')
with httpx.Client(base_url=f'http://127.0.0.1:{args.port}',timeout=90,trust_env=False) as c:
    def login():c.post('/api/login',json={'role':'admin','password':os.getenv('AUDITFORGE_ADMIN_PASSWORD','local-admin')}).raise_for_status()
    login()
    while True:
        try:
            r=c.post('/api/monitor',json={'as_of':str(args.as_of or date.today())})
            if r.status_code==401:login();r=c.post('/api/monitor',json={'as_of':str(args.as_of or date.today())})
            r.raise_for_status();data=r.json();print(data['at'],data['as_of'],len(data['changes']),'changes; checkpoint saved',flush=True)
        except httpx.HTTPError as e:
            print('Checkpoint failed:',type(e).__name__,flush=True)
            if not args.interval:raise SystemExit(1)
        if not args.interval:break
        time.sleep(args.interval)
