import sys
import traceback

sys.path.append(r'c:\Users\moksh\Desktop\moksha_fullstack')
try:
    from app import app
    import os
    with app.test_client() as client:
        res = client.get('/')
        print('STATUS', res.status_code)
        print('LENGTH', len(res.data))
        print('BODY_PREVIEW')
        print(res.data.decode('utf-8')[:400])
    # Report presence of CAT_API_KEY without revealing it
    has_key = bool(os.environ.get('CAT_API_KEY'))
    print('CAT_API_KEY_PRESENT', has_key)
except Exception:
    traceback.print_exc()
