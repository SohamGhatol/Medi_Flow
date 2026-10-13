import requests
import json

def test_replenishment():
    # Attempt to login as staff to get token
    login_data = {
        'username': 'admin',
        'password': 'password123'
    }
    
    print("Logging in...")
    try:
        response = requests.post('http://localhost:5000/api/auth/login', json=login_data)
        if response.status_code != 200:
            print("Login failed! Please check credentials.")
            print(response.text)
            return
            
        token = response.json().get('token')
        
        print("\nFetching predictions...")
        headers = {'Authorization': f'Bearer {token}'}
        resp = requests.get('http://localhost:5000/api/inventory/replenishment', headers=headers)
        
        if resp.status_code == 200:
            data = resp.json()
            print(f"Success! Got {len(data)} predictions.")
            if len(data) > 0:
                print(json.dumps(data[0], indent=2))
        else:
            print(f"Failed to fetch: {resp.status_code}")
            print(resp.text)
            
    except Exception as e:
        print("Error:", e)

if __name__ == '__main__':
    test_replenishment()
