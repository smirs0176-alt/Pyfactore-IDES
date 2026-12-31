from urllib.parse import parse_qs, urlparse

from pyfactor.pairing import build_google_auth_url, create_app, exchange_google_code


def test_pairing_flow():
    app = create_app()
    app.config['TESTING'] = True

    with app.test_client() as client:
        r1 = client.post('/api/pair/create', json={'user': 'alice@example.com'})
        assert r1.status_code == 201, r1.get_data(as_text=True)
        payload = r1.get_json()
        code = payload['code']
        assert code
        assert payload['ttl'] > 0

        r2 = client.post('/api/pair/check', json={'code': code})
        assert r2.status_code == 200, r2.get_data(as_text=True)
        pair = r2.get_json()
        assert pair['user'] == 'alice@example.com'
        assert pair['token']

        r3 = client.post('/api/pair/check', json={'code': code})
        assert r3.status_code == 400, r3.get_data(as_text=True)
        assert r3.get_json()['error'] == 'already_used'


def test_google_auth_url_and_exchange(monkeypatch):
    auth_url = build_google_auth_url('CLIENT_ID', 'http://127.0.0.1:5000/callback', state='abc')
    parsed = urlparse(auth_url)
    qs = parse_qs(parsed.query)
    assert parsed.netloc == 'accounts.google.com'
    assert qs['client_id'] == ['CLIENT_ID']
    assert qs['state'] == ['abc']
    assert qs['response_type'] == ['code']

    def fake_http_json(url, *, method='GET', data=None, headers=None):
        if url.endswith('/token'):
            return {'access_token': 'tok', 'refresh_token': 'ref'}
        if url.endswith('/userinfo'):
            return {'email': 'user@example.com', 'name': 'User', 'picture': 'http://example.com/avatar.png'}
        raise AssertionError(f'unexpected url: {url}')

    monkeypatch.setattr('pyfactor.pairing._http_json', fake_http_json)
    payload = exchange_google_code('CLIENT_ID', 'SECRET', 'code-123', 'http://127.0.0.1:5000/callback')
    assert payload['email'] == 'user@example.com'
    assert payload['token'] == 'tok'
    assert payload['refresh_token'] == 'ref'
