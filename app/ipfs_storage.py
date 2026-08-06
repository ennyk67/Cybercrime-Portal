import requests

IPFS_API_URL = 'http://127.0.0.1:5001/api/v0'
IPFS_GATEWAY_URL = 'http://127.0.0.1:8080/ipfs'


def is_ipfs_running():
    try:
        response = requests.post(f'{IPFS_API_URL}/version', timeout=3)
        return response.status_code == 200
    except Exception:
        return False


def upload_to_ipfs(file_bytes, filename):
    """Uploads file bytes to the local IPFS node and returns the CID, or None on failure."""
    try:
        files = {'file': (filename, file_bytes)}
        response = requests.post(f'{IPFS_API_URL}/add', files=files, timeout=15)
        if response.status_code == 200:
            return response.json().get('Hash')
        print(f"IPFS upload failed: {response.status_code} {response.text}")
        return None
    except Exception as e:
        print(f"IPFS upload error: {e}")
        return None


def get_ipfs_url(cid):
    return f'{IPFS_GATEWAY_URL}/{cid}'