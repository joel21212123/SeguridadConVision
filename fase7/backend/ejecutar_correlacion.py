"""Read a JSONL stream of already-thresholded experimental signals, write review-only events."""
import argparse,json
from pathlib import Path
from correlacion_riesgos import Signal,Correlator
def run(infile,outfile):
 c=Correlator();in_count=out_count=0
 with infile.open(encoding='utf8') as src,outfile.open('x',encoding='utf8') as dest:
  for line in src:
   if not line.strip():continue
   s=Signal(**json.loads(line));in_count+=1
   for event in c.ingest(s):
    dest.write(json.dumps(event,ensure_ascii=False)+'\n');out_count+=1
 return dict(señales=in_count,eventos=out_count,estado='revision_humana')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(run(a.input,a.output),ensure_ascii=False))
