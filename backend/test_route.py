from test_flow import c
import os,json,zipfile
from pathlib import Path
from app.db import Session
from app.models import Photo

def test_route(c):
    root=Path('../../../work/data')
    if not (root/'split.json').exists():
        import pytest
        pytest.skip("Public archives required")
    ex=next(x for x in json.loads((root/'split.json').read_text())['test'] if x[0]=='trashnet')
    raw=zipfile.ZipFile(root/'trashnet.zip').read(ex[3])
    with Session() as s:
        n=s.query(Photo).count()
        r=c.post('/api/check-item',files={'file':('item.jpg',raw)}).json()
        assert 0<=r['route']['risk']<=1
        assert r['route']['alternative']!=r['route']['target']
        assert s.query(Photo).count()==n
    key=c.post('/api/auth/login',json=dict(email='home@sortsmart.test',password=os.environ['DEMO_PASSWORD'])).json()['token']
    c.headers['Authorization']='Bearer '+key
    data=c.get('/api/education').json()['followup']
    assert data and all(len(x['checks'])==2 for x in data)
    assert all(a['kg']>0 for x in data for a in x['checks'])
