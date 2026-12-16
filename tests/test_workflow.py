import pytest
from fastapi.testclient import TestClient
from app import database as db
from app.main import app


def test_end_to_end_opt_out_blocks_followup(tmp_path, monkeypatch):
    monkeypatch.setattr(db, 'DB_PATH', str(tmp_path / 'test.db'))
    with TestClient(app) as client:
        created = client.post('/api/leads', json={
            'name':'Taylor Test','email':'taylor@example.test','need':'pipeline reporting','consent':True
        })
        assert created.status_code == 200
        lead_id = created.json()['id']
        chat = client.post(f'/api/leads/{lead_id}/messages', json={'message':'Please stop messaging me.'})
        assert chat.status_code == 200
        assert chat.json()['intent'] == 'opt_out'
        blocked = client.post(f'/api/leads/{lead_id}/followups', json={'note':'Follow up next week'})
        assert blocked.status_code == 409
        assert client.get(f'/api/leads/{lead_id}').json()['lead']['consent'] == 0


def test_product_catalog_has_explicit_prices():
    from app.catalog import PRODUCTS
    assert all(isinstance(p['price'], int) and p['price'] > 0 for p in PRODUCTS)
