"""TuGraph via Bolt. No graph mutation in the web API."""
from pathlib import Path
import logging, os, re
from urllib.parse import urlsplit
from dotenv import load_dotenv, dotenv_values
from neo4j import GraphDatabase
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT/'.env')
GRAPH = os.getenv('TUGRAPH_GRAPH','seekgraph_sz_2025')
if not re.fullmatch('seekgraph_[a-zA-Z0-9_]{1,40}',GRAPH):
    raise ValueError('请使用独立的 seekgraph_ 开头的图名')
logging.getLogger("neo4j").setLevel(logging.CRITICAL)

class Database:
    name="TuGraph"
    def __init__(self):
        ref = os.getenv("TUGRAPH_CONFIG")
        ext = dotenv_values(ROOT/ref, interpolate=False) if ref else {}
        def setting(k):
            return os.getenv('TUGRAPH_'+k) or ext.get('TUGRAPH_'+k)
        host = urlsplit(setting('URL') or '').hostname or '127.0.0.1'
        address = setting('BOLT_URL') or f'bolt://{host}:7687'
        if not setting('PASSWORD'):
            raise ConnectionError('未配置 TuGraph 密码')
        self.driver = GraphDatabase.driver(address,auth=(setting('USER') or 'admin',setting('PASSWORD')),
            connection_timeout=6,connection_acquisition_timeout=12, max_connection_pool_size=8)

    def run(self,query,params=None,graph=GRAPH):
        with self.driver.session(database=graph) as s:
            return [dict(x) for x in s.run(query,params or {})]

    def exists(self):
        return GRAPH in [next(iter(x.values())) for x in self.run('CALL dbms.graph.listGraphs()',graph='default')]

    def close(self):
        self.driver.close()

if __name__=='__main__':
    try:
        db=Database()
        print('连接成功，目标图',GRAPH, '已存在' if db.exists() else '可新建')
        db.close()
    except Exception as exc:
        print('连接未成功',type(exc).__name__)
        raise SystemExit(1)
