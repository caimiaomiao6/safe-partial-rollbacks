"""Optional online provenance check against the pinned WfInstances sources.

  python check_workflow_sources.py
Downloads six public JSON files; writes no data. Ordinary result checks are offline.
"""
from pathlib import Path
import hashlib
import json
from urllib.request import urlopen

for file in sorted((Path(__file__).parent/'workflow-graphs').glob('*.json')):
    derived=json.loads(file.read_text(encoding='utf-8'))
    url=derived['source_url'].replace('https://github.com/','https://raw.githubusercontent.com/').replace('/blob/','/')
    with urlopen(url,timeout=60) as response:
        data=response.read()
    blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
    assert blob==derived['source_blob_sha'],file.name
    tasks=json.loads(data)['workflow']['specification']['tasks']
    ids=[t['id'] for t in tasks]
    assert ids==derived['task_ids'],file.name
    index={name:i for i,name in enumerate(ids)}
    edges=sorted({(index[parent],index[t['id']]) for t in tasks for parent in t.get('parents',[])})
    assert edges==sorted(map(tuple,derived['edges'])),file.name
    print('Verified pinned source and complete graph extraction:',file.name)
