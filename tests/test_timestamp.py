import base64
import copy
import hashlib
import json

from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec

from cascade.models import canonical
from cascade.timestamp import request_for_digest,verify_receipt


def receipt():
    digest=hashlib.sha256(b'private prediction content').hexdigest()
    request=request_for_digest(digest)
    body=base64.b64encode(canonical(request)).decode()
    log_key=ec.generate_private_key(ec.SECP256R1())
    public=log_key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
    key_id=hashlib.sha256(log_key.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)).hexdigest()
    entry={'body':body,'integratedTime':1_800_000_000,'logID':key_id,'logIndex':0}
    signature=log_key.sign(canonical(entry),ec.ECDSA(hashes.SHA256()))
    entry['verification']={'signedEntryTimestamp':base64.b64encode(signature).decode(),'inclusionProof':{'logIndex':0,'treeSize':1,'hashes':[],'rootHash':hashlib.sha256(b'\x00'+base64.b64decode(body)).hexdigest()}}
    return {'entries':{'test-uuid':entry}},digest,public,request


def test_timestamp_verifies_log_signature_digest_and_inclusion():
    bundle,digest,key,request=receipt()
    result=verify_receipt(bundle,digest,key,expected_log_id=None)
    assert result['verified'] and result['inclusion_hashes_valid']
    assert not result['checkpoint_signature_verified']
    assert set(request['spec']['data'])=={'hash'}
    assert b'private prediction content' not in canonical(request)


def test_tampered_timestamp_and_wrong_prediction_fail():
    bundle,digest,key,_=receipt()
    assert not verify_receipt(bundle,'0'*64,key,expected_log_id=None)['verified']
    tampered=copy.deepcopy(bundle);tampered['entries']['test-uuid']['integratedTime']+=1
    assert not verify_receipt(tampered,digest,key,expected_log_id=None)['verified']
    assert not verify_receipt(bundle,digest,key)['verified']
