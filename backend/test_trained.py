from test_flow import c
import os,json,zipfile
from pathlib import Path
import pytest
from app.local_guide import embed
from app.ml.model_loader import load

def test_model_and_report(c):
    if not Path('waste.pt').exists():pytest.skip('Missing local checkpoint')
    model,classes=load()
    doc=c.get('/api/model-report').json()
    assert classes==doc['classes'] and len(classes)==10
    assert doc['partitions']['test']==sum(sum(r) for r in doc['confusion'])
    assert doc['triage']['raw_errors']==doc['triage']['flagged_errors']+doc['triage']['unflagged_errors']
    assert embed(['What is the collection day?']).shape==(1,384)

def test_photo(c):
    root=Path('../../../work/data')
    if not (root/'split.json').exists():pytest.skip('Download the test data to replay')
    ex=next(x for x in json.loads((root/'split.json').read_text())['test'] if x[0]=='trashnet')
    raw=zipfile.ZipFile(root/'trashnet.zip').read(ex[3])
    key=c.post('/api/auth/login',json=dict(email='home@sortsmart.test',password=os.environ['DEMO_PASSWORD'])).json()['token']
    c.headers['Authorization']='Bearer '+key
    r=c.post('/api/scanner/predict',files={'file':('item.jpg',raw)}).json()
    assert r['mode']=='Local MobileNetV3' and 0<float(r['confidence'])<=1 and len(r['alternatives'])==2
    target=next(x for x in c.get('/api/config').json()['categories'] if x['name']==ex[1])
    assert c.post('/api/scanner/feedback',json={'prediction':r['id'],'category':target['id']}).status_code==200
    print('Scanner expected',ex[1],'suggested',r['predicted_class'],r['confidence'])
