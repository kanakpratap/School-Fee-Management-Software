import hashlib

def make_admin_key(hwid, expiry_date):
    salt = "CYBER_PRATAP_SECURE_786" # Code wala salt hi rahega
    raw = f"{hwid}|{expiry_date}|{salt}"
    key = hashlib.sha256(raw.encode()).hexdigest()[:10].upper()
    print(f"--- KEY GENERATED ---")
    print(f"Hardware ID: {hwid}")
    print(f"Expiry Date: {expiry_date}")
    print(f"Activation Key: {key}")

# Example: School ne ID bheja 'B73D12', aapko 1 saal ka dena hai
make_admin_key("53ACB7EE6F8A", "2027-03-23")