import requests

BASE_URL = "http://127.0.0.1:38475"

def test_print_label():
    url = f"{BASE_URL}/print_label"
    payload = {
        "id_jour": "12345",
        "nom": "Ali",
        "prenom": "Ahmed",
        "age": "30",
        "printer_name": "XP-80C (copy 1)", #printer
        "copies": 1
    }
    response = requests.post(url, json=payload)
    print("Status:", response.status_code)
    print("Response:", response.text)

if __name__ == "__main__":
    test_print_label()
