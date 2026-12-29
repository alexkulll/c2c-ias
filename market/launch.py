from pathlib import Path
import os,subprocess,sys,secrets,socket,runpy
root=Path(__file__).resolve().parents[1]
bin=root/'runtime/pg/bin'
state=Path(os.environ['LOCALAPPDATA'])/'C2C-Kvartal-v1'
state.mkdir(exist_ok=True)
db=state/'data'
pw=state/'access.txt'
if not pw.is_file():pw.write_text(secrets.token_hex(24),encoding='ascii')
os.environ['PGPASSWORD']=pw.read_text('ascii').strip()
def pg(tool,*args):
    subprocess.run([str(bin/(tool+'.exe')),'-D',str(db),*args],check=True)
if not (db/'PG_VERSION').exists():
    pg('initdb','-U','market','-E','UTF8','--locale=C','-A','scram-sha-256','--pwfile='+str(pw))
def port(start):
    for number in range(start,start+50):
        with socket.socket() as sock:
            try:sock.bind(('127.0.0.1',number))
            except OSError:continue
            return number
    raise RuntimeError('No free ports')
p=port(55438)
os.environ.update(DATABASE_URL='postgresql://market@127.0.0.1:%s/postgres'%p,PORT_WEB=str(port(8765)),HOST_WEB='127.0.0.1')
pg('pg_ctl','-l',str(state/'postgres.log'),'-o','-h 127.0.0.1 -p %s'%p,'-w','start')
try:
    print('PostgreSQL: 127.0.0.1',p,'Database: postgres   User: market   Schema: c2c_show',flush=True)
    print('Stop: Ctrl+C',flush=True)
    runpy.run_path(str(root/'market/server.py'),run_name='__main__')
finally:pg('pg_ctl','-w','stop')

