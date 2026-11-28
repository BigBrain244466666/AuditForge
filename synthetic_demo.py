"""Create an independent synthetic manufacturer fixture. Use a DIFFERENT state directory."""
import argparse,csv,io,zipfile
from pathlib import Path

def create(path):
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED) as z:
        def table(name,rows):
            buf=io.StringIO();csv.writer(buf).writerows(rows);z.writestr('SyntheticWorks/'+name,buf.getvalue())
        h=['Entity ID','Field','Value','Scope','Effective from','Effective to']
        table('record-set-A.csv',[h,['METER-Z9','calibrationdue','2026-12-01','plant-east','2026-01-01',''],['ASSEMBLY-X7','approvedrevision','C','release','2026-01-01',''],['PRESS-X2','maintenancedue','2026-10-01','plant-east','2026-01-01',''],['SUPPLIER-X5','certificateexpiry','2026-12-10','CERT-XYZ','2026-01-01','']])
        table('record-set-B.csv',[h,['ASSEMBLY-X7','approvedrevision','B','release','2026-06-01',''],['METER-Z9','calibrationdue','2025-01-01','plant-west','2024-01-01','2025-12-31']])
        table('events.csv',[['Case ID','Event type','Event date','Entity ID','Scope','Note'],['INCIDENT-NEW','production','2026-10-10','LOT-X','coating','Recorded operation'],['INCIDENT-NEW','logstart','2026-10-12','LOT-X','coating','Available window'],['INCIDENT-NEW','logend','2026-10-20','LOT-X','coating','Available window'],['INCIDENT-NEW','shipment','2026-10-21','LOT-X','dispatch','Record A'],['INCIDENT-NEW','shipment','2026-10-22','LOT-X','dispatch','Record B']])
        z.writestr('SyntheticWorks/README.txt','Synthetic training fixture only. Not Avonbrook or evidence of any real manufacturing activity.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('path',type=Path);args=p.parse_args();create(args.path);print('Synthetic fixture written:',args.path)
