#!/usr/bin/env python3
import jwt
import time
import requests
import json
import sys

# Ghost Admin API config
API_URL = "https://hashqy.com/ghost/api/v4/admin"
ADMIN_KEY = "69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31"

# Split key into id and secret
key_id, key_secret = ADMIN_KEY.split(':')

# Generate JWT
iat = int(time.time())
header = {'alg': 'HS256', 'typ': 'JWT', 'kid': key_id}
payload = {
    'iat': iat,
    'exp': iat + 300,  # 5 min expiry
    'aud': '/v4/admin/'
}

token = jwt.encode(payload, bytes.fromhex(key_secret), algorithm='HS256', headers=header)

headers = {
    'Authorization': f'Ghost {token}',
    'Content-Type': 'application/json',
    'Accept': 'application/json',
    'Accept-Version': 'v4.0'
}

def api_call(method, endpoint, data=None):
    url = f"{API_URL}{endpoint}"
    if method == 'GET':
        resp = requests.get(url, headers=headers)
    elif method == 'PUT':
        resp = requests.put(url, headers=headers, json=data)
    elif method == 'POST':
        resp = requests.post(url, headers=headers, json=data)
    print(f"Status: {resp.status_code}")
    print(f"Response: {resp.text[:500]}")
    try:
        return resp.json()
    except:
        return resp.text

if __name__ == '__main__':
    action = sys.argv[1] if len(sys.argv) > 1 else 'get_settings'
    
    if action == 'get_settings':
        result = api_call('GET', '/settings/')
        print(json.dumps(result, indent=2))
    
    elif action == 'update_settings':
        settings = json.loads(sys.argv[2])
        result = api_call('PUT', '/settings/', {'settings': settings})
        print(json.dumps(result, indent=2))
    
    elif action == 'create_post':
        post_data = json.loads(sys.argv[2])
        result = api_call('POST', '/posts/', {'posts': [post_data]})
        print(json.dumps(result, indent=2))
