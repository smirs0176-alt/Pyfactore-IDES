import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from http import HTTPStatus

from flask import Blueprint, Flask, current_app, jsonify, request

bp = Blueprint('pairing', __name__)

# --- real Google OAuth helpers -------------------------------------------------

GOOGLE_AUTH_URL = 'https://accounts.google.com/o/oauth2/v2/auth'
GOOGLE_TOKEN_URL = 'https://oauth2.googleapis.com/token'
GOOGLE_USERINFO_URL = 'https://openidconnect.googleapis.com/v1/userinfo'


def _http_json(url, *, method='GET', data=None, headers=None):
    payload = None
    if data is not None:
        payload = urllib.parse.urlencode(data).encode('utf-8')
    req = urllib.request.Request(url, data=payload, method=method)
    if headers:
        for key, value in headers.items():
            req.add_header(key, value)
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            body = response.read().decode('utf-8') or '{}'
            return json.loads(body)
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode('utf-8') or '{}'
            return json.loads(body)
        except Exception:
            return {'error': f'http_{exc.code}'}
    except urllib.error.URLError as exc:
        raise RuntimeError(f'Нет связи с сервером Google: {exc.reason}') from exc


def build_google_auth_url(client_id: str, redirect_uri: str, state: str | None = None) -> str:
    if not client_id:
        raise ValueError('client_id is required')
    params = {
        'client_id': client_id,
        'redirect_uri': redirect_uri,
        'response_type': 'code',
        'scope': 'openid email profile',
        'prompt': 'select_account',
        'access_type': 'offline',
    }
    if state:
        params['state'] = state
    return GOOGLE_AUTH_URL + '?' + urllib.parse.urlencode(params)


def exchange_google_code(client_id: str, client_secret: str, code: str, redirect_uri: str) -> dict:
    if not client_id or not client_secret or not code or not redirect_uri:
        raise ValueError('client_id, client_secret, code and redirect_uri are required')
    token_data = _http_json(
        GOOGLE_TOKEN_URL,
        method='POST',
        data={
            'code': code,
            'client_id': client_id,
            'client_secret': client_secret,
            'redirect_uri': redirect_uri,
            'grant_type': 'authorization_code',
        },
        headers={'Content-Type': 'application/x-www-form-urlencoded', 'Accept': 'application/json'},
    )
    if 'access_token' not in token_data:
        raise RuntimeError(token_data.get('error_description') or token_data.get('error') or 'Google не выдал токен')
    userinfo = _http_json(
        GOOGLE_USERINFO_URL,
        headers={'Authorization': 'Bearer ' + token_data['access_token'], 'Accept': 'application/json'},
    )
    if 'email' not in userinfo:
        raise RuntimeError('Google userinfo не вернул email')
    return {
        'provider': 'Google',
        'email': userinfo.get('email', ''),
        'name': userinfo.get('name') or userinfo.get('email', ''),
        'picture': userinfo.get('picture', ''),
        'token': token_data['access_token'],
        'refresh_token': token_data.get('refresh_token', ''),
    }


# --- pairing prototype -----------------------------------------------------------

PAIR_STORE = {}
PAIR_TTL = int(os.getenv('PAIR_TTL', '300'))


def create_app() -> Flask:
    app = Flask(__name__)
    app.register_blueprint(bp)
    return app


def _cleanup():
    now = time.time()
    for key, value in list(PAIR_STORE.items()):
        if value['expires'] < now:
            PAIR_STORE.pop(key, None)


@bp.route('/api/oauth/google/start', methods=['POST'])
def google_start():
    data = request.get_json(force=True) or {}
    client_id = data.get('client_id') or os.getenv('GOOGLE_CLIENT_ID')
    redirect_uri = data.get('redirect_uri') or os.getenv('GOOGLE_REDIRECT_URI', 'http://127.0.0.1:5000/api/oauth/google/callback')
    state = data.get('state') or secrets.token_urlsafe(16)
    if not client_id:
        return jsonify({'error': 'client_id_missing'}), HTTPStatus.BAD_REQUEST
    return jsonify({'auth_url': build_google_auth_url(client_id, redirect_uri, state), 'state': state}), HTTPStatus.OK


@bp.route('/api/oauth/google/callback', methods=['POST'])
def google_callback():
    data = request.get_json(force=True) or {}
    code = data.get('code')
    client_id = data.get('client_id') or os.getenv('GOOGLE_CLIENT_ID')
    client_secret = data.get('client_secret') or os.getenv('GOOGLE_CLIENT_SECRET')
    redirect_uri = data.get('redirect_uri') or os.getenv('GOOGLE_REDIRECT_URI', 'http://127.0.0.1:5000/api/oauth/google/callback')
    if not code:
        return jsonify({'error': 'code_missing'}), HTTPStatus.BAD_REQUEST
    if not client_id or not client_secret:
        return jsonify({'error': 'google_credentials_missing'}), HTTPStatus.BAD_REQUEST
    try:
        user = exchange_google_code(client_id, client_secret, code, redirect_uri)
    except RuntimeError as exc:
        return jsonify({'error': str(exc)}), HTTPStatus.BAD_REQUEST
    except ValueError as exc:
        return jsonify({'error': str(exc)}), HTTPStatus.BAD_REQUEST
    return jsonify({'user': user}), HTTPStatus.OK


@bp.route('/api/pair/create', methods=['POST'])
def create_pair():
    data = request.get_json(force=True) or {}
    owner = data.get('user') or 'anonymous'
    code = secrets.token_urlsafe(8)
    PAIR_STORE[code] = {'owner': owner, 'expires': time.time() + PAIR_TTL, 'used': False}
    current_app.logger.info('pair create owner=%s code=%s', owner, code)
    return jsonify({'code': code, 'ttl': PAIR_TTL}), HTTPStatus.CREATED


@bp.route('/api/pair/check', methods=['POST'])
def check_pair():
    data = request.get_json(force=True) or {}
    code = data.get('code')
    _cleanup()
    if not code or code not in PAIR_STORE:
        return jsonify({'error': 'invalid_or_expired'}), HTTPStatus.BAD_REQUEST
    entry = PAIR_STORE[code]
    if entry.get('used'):
        return jsonify({'error': 'already_used'}), HTTPStatus.BAD_REQUEST
    entry['used'] = True
    token = secrets.token_urlsafe(24)
    current_app.logger.info('pair used code=%s owner=%s token=%s', code, entry['owner'], token)
    return jsonify({'token': token, 'user': entry['owner']}), HTTPStatus.OK
