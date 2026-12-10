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


def test_dec8_swarm_evidence_bundles_verify_hashes_signatures_and_rekor_receipts():
    from datetime import datetime
    from pathlib import Path
    from cascade.proof import verify
    from cascade.resolution import validate
    root = Path(__file__).resolve().parents[1]
    batch_dir = root / 'evidence/dec8-swarm-batch'
    record = json.loads((root / 'docs/live-batch-validation.json').read_text(encoding='utf-8'))
    proto = verify(batch_dir / 'protocol')
    assert proto['valid'] and proto['sha256'] == record['protocol_sha256']
    rekor_count = 0
    outcome_count = 0
    readme = (batch_dir / 'README.md').read_text(encoding='utf-8')
    for item in record['markets']:
        slug = item['slug']
        folder = batch_dir / slug
        res = verify(folder)
        assert res['valid'] and res['hash_valid'] and res['signature_valid']
        assert res['sha256'] == item['forecast_sha256']
        assert verify(folder / 'forecast')['valid']
        if res['public_timestamp_verified']:
            assert res['timestamp']['inclusion_hashes_valid'] is True
            assert res['timestamp']['before_scheduled_end'] is True
            rekor_count += 1
        if (folder / 'outcome.json').exists():
            captured = json.loads((folder / 'outcome.json').read_text(encoding='utf-8'))
            assert validate(captured, slug)['resolved'] is True
            market = captured['raw_market']
            closed = datetime.fromisoformat(market['closedTime'][:19] + '+00:00')
            if res['public_timestamp_verified']:
                assert res['timestamp']['integrated_time'] < closed.timestamp()
            row = next(line for line in readme.splitlines() if f"https://polymarket.com/event/{market['events'][0]['slug']})" in line)
            assert closed.strftime('**%d Dec %H:%M**') in row
            outcome_count += 1
    assert rekor_count == 13 and outcome_count == 20
