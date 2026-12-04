"""Hash-only Rekor proof. No market text, identity, or secret enters the request."""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request,urlopen

from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec,utils

from .models import canonical

REKOR='https://rekor.sigstore.dev'
TRUSTED_LOG_ID='c0d23d6ad406973f9559f3ba2d1ca01f84147d8ffc5b8445c224f98b9591801d'


def request_for_digest(digest):
    if len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):
        raise ValueError('Expected a SHA-256 hex digest')
    key=ec.generate_private_key(ec.SECP256R1())
    signature=key.sign(bytes.fromhex(digest),ec.ECDSA(utils.Prehashed(hashes.SHA256())))
    public=key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
    return {'apiVersion':'0.0.1','kind':'hashedrekord','spec':{
        'data':{'hash':{'algorithm':'sha256','value':digest}},
        'signature':{'content':base64.b64encode(signature).decode(),
                     'publicKey':{'content':base64.b64encode(public).decode()}}}}


def inclusion_valid(body,index,size,path,root):
    if index<0 or index>=size:return False
    value=hashlib.sha256(b'\x00'+body).digest()
    node,last=index,size-1
    for item in path:
        sibling=bytes.fromhex(item)
        if node&1 or node==last:
            value=hashlib.sha256(b'\x01'+sibling+value).digest()
            while node and not node&1:node>>=1;last>>=1
        else:value=hashlib.sha256(b'\x01'+value+sibling).digest()
        node>>=1;last>>=1
    return node==0 and last==0 and value.hex()==root


def verify_receipt(receipt,digest,trusted_key_pem,expected_log_id=TRUSTED_LOG_ID):
    try:
        entries=receipt['entries']
        if len(entries)!=1:raise ValueError('Expected one log entry')
        entry=next(iter(entries.values()))
        key=serialization.load_pem_public_key(trusted_key_pem)
        key_id=hashlib.sha256(key.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)).hexdigest()
        if expected_log_id is not None and key_id!=expected_log_id:raise ValueError('Rekor key differs from the application trust anchor')
        if entry['logID']!=key_id:raise ValueError('Log key does not match the pinned key')
        body=base64.b64decode(entry['body'],validate=True)
        record=json.loads(body)
        if record['kind']!='hashedrekord' or record['spec']['data']['hash']!={'algorithm':'sha256','value':digest}:
            raise ValueError('Timestamp digest does not match predictions')
        # Reject content-bearing records even when their digest agrees.
        if set(record['spec']['data'])!={'hash'}:raise ValueError('Expected a hash-only record')
        signature=record['spec']['signature']
        signer=serialization.load_pem_public_key(base64.b64decode(signature['publicKey']['content']))
        signer.verify(base64.b64decode(signature['content']),bytes.fromhex(digest),ec.ECDSA(utils.Prehashed(hashes.SHA256())))
        signed={k:entry[k] for k in ['body','integratedTime','logID','logIndex']}
        key.verify(base64.b64decode(entry['verification']['signedEntryTimestamp']),canonical(signed),ec.ECDSA(hashes.SHA256()))
        proof=entry['verification'].get('inclusionProof')
        included=bool(proof) and inclusion_valid(body,proof['logIndex'],proof['treeSize'],proof['hashes'],proof['rootHash'])
        return {'verified':True,'integrated_time':entry['integratedTime'],'log_index':entry['logIndex'],
                'uuid':next(iter(entries)),'inclusion_hashes_valid':included,
                'url':REKOR+'/api/v1/log/entries/'+__import__('urllib.parse',fromlist=['quote']).quote(next(iter(entries)),safe=''),
                'checkpoint_signature_verified':False,
                'verification_basis':'Pinned Rekor key verifies its signed entry timestamp; matching digest and artifact signature verified. Inclusion hashes checked separately; checkpoint signature is not claimed.'}
    except Exception as error:
        return {'verified':False,'reason':str(error)}


def publish(directory):
    directory=Path(directory)
    payload=(directory/'predictions.json').read_bytes()
    digest=hashlib.sha256(payload).hexdigest()
    pending=directory/'rekor-request.json'
    if pending.exists():
        request=json.loads(pending.read_text(encoding='utf-8'))
        if request['spec']['data']['hash']['value']!=digest:raise ValueError('Predictions changed since timestamp preparation')
    else:
        request=request_for_digest(digest)
        pending.write_text(json.dumps(request,indent=2),encoding='utf-8')
    # The request is exactly this bounded schema; the prediction blob is never sent.
    encoded=canonical(request)
    with urlopen(REKOR+'/api/v1/log/publicKey',timeout=20) as r:log_key=r.read()
    req=Request(REKOR+'/api/v1/log/entries',data=encoded,headers={'Content-Type':'application/json','Accept':'application/json'})
    try:
        with urlopen(req,timeout=30) as r:entries=json.load(r)
    except HTTPError as error:
        if error.code!=409:raise RuntimeError(f'Rekor submission failed with HTTP {error.code}: '+error.read(2000).decode(errors='replace')) from None
        location=error.headers.get('Location','')
        if location.startswith('/'):location=REKOR+location
        if not location.startswith(REKOR+'/api/v1/log/entries/'):raise ValueError('Unexpected duplicate-entry location')
        with urlopen(location,timeout=20) as r:entries=json.load(r)
    receipt={'entries':entries,'sha256':digest,'published_fields':['sha256','ECDSA verification signature','public key'],'log_key_source':REKOR+'/api/v1/log/publicKey'}
    result=verify_receipt(receipt,digest,log_key)
    if not result['verified']:raise ValueError('Returned timestamp failed verification: '+result.get('reason',''))
    identifier=result['uuid']
    # Read back the public record before claiming publication succeeded.
    with urlopen(REKOR+'/api/v1/log/entries/'+identifier,timeout=20) as r:readback=json.load(r)
    if readback[identifier]['body']!=entries[identifier]['body']:raise ValueError('Public readback differs')
    (directory/'rekor.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    (directory/'rekor-log-key.pem').write_bytes(log_key)
    result['url']=REKOR+'/api/v1/log/entries/'+identifier
    return result
