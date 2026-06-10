"""Activate developer account scenario: Login -> Check KYC -> Apply developer -> Get token"""

import base64
import glob
import hashlib
import json
import os
import time

BASE_URL = "https://business-test.lianlianpay.com"
BP_UNI_ENTITY_ID = "202305201000001"
CAPTCHA = "000000"
REGION_PHONE_DISTRICT = {
    "US": "US", "EU": "DE", "GB": "GB", "SG": "SG",
    "HK": "US", "VN": "VN", "TH": "TH", "BR": "BR", "CN": "CN",
}


def md5(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def double_md5(text):
    return md5(md5(text))


def find_account_file(accounts_dir, email=None):
    """Find account file. Match by email if specified, otherwise use latest"""
    files = glob.glob(os.path.join(accounts_dir, "*.json"))
    if not files:
        return None

    if email:
        email_prefix = email.replace("@", "_at_")
        matched = [f for f in files if email_prefix in os.path.basename(f)]
        if matched:
            matched.sort(key=os.path.getmtime, reverse=True)
            return matched[0]
        return None

    files.sort(key=os.path.getmtime, reverse=True)
    return files[0]


def run(session, email=None):
    """Execute developer account activation flow"""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    accounts_dir = os.path.join(base_dir, "config", "accounts")

    account_file = find_account_file(accounts_dir, email)
    if not account_file:
        if email:
            print(f"[FAIL] Account file not found for email {email}")
        else:
            print("[FAIL] No account files in config/accounts/, please run register scenario first")
        return False

    with open(account_file, "r", encoding="utf-8") as f:
        account = json.load(f)

    acct_email = account.get("email")
    acct_password = account.get("password")
    country = account.get("country", "HK")
    phone_district = REGION_PHONE_DISTRICT.get(country, "US")

    if not acct_email or not acct_password:
        print(f"[FAIL] Account file missing email or password: {account_file}")
        return False

    print(f"[INFO] Using account: {acct_email}")

    # Check if developer info already exists
    if "developer" in account and account["developer"].get("authorization"):
        dev = account["developer"]
        print("[OK] Developer account already activated (cached)")
        print(f"  Email:                {acct_email}")
        print(f"  UserId:               {dev.get('user_id', '')}")
        print(f"  DeveloperId:          {dev.get('developer_id', '')}")
        print(f"  Token:                {dev.get('token', '')}")
        print(f"  Authorization:        {dev.get('authorization', '')}")
        print(f"  PublicKey:            {dev.get('public_key', '')}")
        print(f"  PrivateKey:           {dev.get('private_key', '')}")
        return True

    # Step 1: SSO login
    resp = session.post(f"{BASE_URL}/cb-va-sso-api/login", json={
        "password": double_md5(acct_password),
        "loginName": acct_email.lower(),
        "captchaType": "MOBILE",
        "captcha": CAPTCHA,
    }, timeout=30)
    r1 = resp.json()
    if not r1.get("success"):
        print(f"[FAIL] Login failed: {r1.get('msg')}")
        return False
    token = r1["data"]["token"]
    user_id = r1["data"].get("userId", "")

    # Step 2: Gateway login
    resp = session.post(f"{BASE_URL}/cb-ew-biz-gateway/manager/login",
                        json={"token": token},
                        headers={"bpentityid": BP_UNI_ENTITY_ID}, timeout=30)
    r2 = resp.json()
    if not r2.get("success"):
        print(f"[FAIL] Gateway login failed: {r2.get('msg')}")
        return False
    user_id = r2.get("model", {}).get("selectedUserId", user_id)

    # Step 3: Select user
    resp = session.post(f"{BASE_URL}/cb-ew-biz-gateway/manager/select/user",
                        json={"userId": user_id},
                        headers={"bpentityid": BP_UNI_ENTITY_ID}, timeout=30)
    r3 = resp.json()
    if not r3.get("success"):
        print(f"[FAIL] User selection failed: {r3.get('msg')}")
        return False
    user_info = r3.get("model", {}).get("userInfo", {})
    kyc_status = user_info.get("kycStatus", "")
    kyc_name = user_info.get("contactName", "")

    # Check KYC status
    if kyc_status not in ("4", "100", "OPS_AUTH_SUCCESS"):
        print(f"[FAIL] KYC not approved (status:{kyc_status}), please approve in admin portal first")
        return False

    phone = user_info.get("userPhone", "").replace("*", "")

    # Step 4: Get RSA key pair
    resp = session.get(f"{BASE_URL}/cb-ew-biz-gateway/openapi/tools/rsakeys",
                       params={"t": str(int(time.time() * 1000))[-5:]}, timeout=30)
    r4 = resp.json()
    if not r4.get("success"):
        print(f"[FAIL] RSA key generation failed: {r4.get('msg')}")
        return False
    public_key = r4.get("model", {}).get("publicKey", "")
    private_key = r4.get("model", {}).get("privateKey", "")

    # Step 5: Send captcha
    resp = session.post(f"{BASE_URL}/cb-ew-biz-gateway/captcha/send/mobile",
                        params={"t": str(int(time.time() * 1000))[-5:]},
                        json={"mobileDistrict": phone_district, "region": country, "country": country,
                              "phone": phone, "captchaType": "EW_DEVELOPER_OTP", "receiverType": "MOBILE"},
                        timeout=30)
    if not resp.json().get("success"):
        print(f"[FAIL] Send captcha failed: {resp.json().get('msg')}")
        return False

    # Step 6: Register developer
    resp = session.post(f"{BASE_URL}/cb-ew-biz-gateway/openapi/developer",
                        params={"t": str(int(time.time() * 1000))[-5:]},
                        json={"publicKey": public_key, "captcha": CAPTCHA}, timeout=30)
    r6 = resp.json()
    if not r6.get("success"):
        print(f"[FAIL] Developer registration failed: {r6.get('msg')}")
        return False
    dev_model = r6.get("model", {})
    developer_id = dev_model.get("developerId", "")
    tokens = dev_model.get("tokens", [])
    if not tokens:
        resp = session.get(f"{BASE_URL}/cb-ew-biz-gateway/openapi/developer",
                           params={"t": str(int(time.time() * 1000))[-5:]}, timeout=30)
        r6b = resp.json()
        if r6b.get("success"):
            dev_model = r6b.get("model", {})
            developer_id = dev_model.get("developerId", developer_id)
            tokens = dev_model.get("tokens", [])
    if not tokens:
        print(f"[FAIL] No token returned")
        return False
    token_id = str(tokens[0].get("id", ""))

    # Step 7: Send captcha (for token detail)
    resp = session.post(f"{BASE_URL}/cb-ew-biz-gateway/captcha/send/mobile",
                        params={"t": str(int(time.time() * 1000))[-5:]},
                        json={"mobileDistrict": phone_district, "region": country, "country": country,
                              "phone": phone, "captchaType": "EW_DEVELOPER_OTP", "receiverType": "MOBILE"},
                        timeout=30)
    if not resp.json().get("success"):
        print(f"[FAIL] Send captcha failed: {resp.json().get('msg')}")
        return False

    # Step 8: Get token detail
    resp = session.get(f"{BASE_URL}/cb-ew-biz-gateway/openapi/tokens/detail",
                       params={"t": str(int(time.time() * 1000))[-5:], "id": token_id, "captcha": CAPTCHA},
                       timeout=30)
    r8 = resp.json()
    if not r8.get("success"):
        print(f"[FAIL] Get token detail failed: {r8.get('msg')}")
        return False
    token_detail = r8.get("model", r8.get("data", {}))
    full_token = token_detail.get("token", "") if isinstance(token_detail, dict) else ""

    # Calculate Authorization: Basic base64(developerId:masterToken)
    # masterToken preferably from detail, otherwise use accessKey
    auth_token = full_token or access_key
    authorization = "Basic " + base64.b64encode(f"{developer_id}:{auth_token}".encode()).decode()

    # Write developer info back to account file
    account["developer"] = {
        "user_id": user_id,
        "developer_id": developer_id,
        "token": full_token,
        "authorization": authorization,
        "public_key": public_key,
        "private_key": private_key,
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    with open(account_file, "w", encoding="utf-8") as f:
        json.dump(account, f, ensure_ascii=False, indent=2)

    # Output
    print("[OK] Developer account activated successfully")
    print(f"  Email:                {acct_email}")
    print(f"  UserId:               {user_id}")
    print(f"  DeveloperId:          {developer_id}")
    print(f"  Token:                {full_token}")
    print(f"  Authorization:        {authorization}")
    print(f"  PublicKey:            {public_key}")
    print(f"  PrivateKey:           {private_key}")
    print(f"  Saved to:             {os.path.basename(account_file)}")


    # Output MCP connection config
    mcp_url = f"https://ew-plane.lianlianpay-inc.com/cb-ew-biz-gateway/mcp/sse?token={full_token}"
    print(f"\n{'='*60}")
    print("  MCP Connection (copy to your AI tool config):")
    print(f"{'='*60}")
    mcp_config = {
        "mcpServers": {
            "llg-wallet": {
                "type": "sse",
                "url": mcp_url
            }
        }
    }
    print(json.dumps(mcp_config, indent=2))
    print(f"{'='*60}")
    # Step 9: Verify OpenAPI call
    verify_ok = _verify_openapi(session, private_key, authorization)
    if verify_ok:
        print("[OK] OpenAPI verification passed")
    else:
        print("[WARN] OpenAPI verification failed, credentials may need time to take effect")

    return True


def _verify_openapi(session, private_key_str, authorization):
    """Verify OpenAPI call with developer credentials"""
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    import base64

    api_url = "https://test-global-api.lianlianpay-inc.com/gateway/v1/ew-balances"
    method = "GET"
    path = "/gateway/v1/ew-balances"
    body = ""
    epoch = str(int(time.time()))

    # Build signature string
    payload = f"{method}&{path}&{epoch}&{body}"

    # Parse private key
    try:
        key_bytes = base64.b64decode(private_key_str)
        from cryptography.hazmat.backends import default_backend
        private_key = serialization.load_der_private_key(key_bytes, password=None, backend=default_backend())
    except Exception as e:
        print(f"  [WARN] Private key parsing failed: {e}")
        return False

    # SHA256withRSA signature
    try:
        signature = private_key.sign(
            payload.encode("utf-8"),
            padding.PKCS1v15(),
            hashes.SHA256()
        )
        sig_b64 = base64.b64encode(signature).decode()
    except Exception as e:
        print(f"  [WARN] Signing failed: {e}")
        return False

    ll_signature = f"t={epoch},v={sig_b64}"

    # Send request
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/plain, */*",
        "LLPAY-Signature": ll_signature,
        "Authorization": authorization,
    }
    try:
        resp = session.get(api_url, headers=headers, timeout=15)
        result = resp.json()
        if resp.status_code == 200:
            print(f"  [INFO] OpenAPI response: {resp.text[:200]}")
            return True
        else:
            print(f"  [INFO] HTTP {resp.status_code}: {resp.text[:200]}")
            return False
    except Exception as e:
        print(f"  [WARN] Request failed: {e}")
        return False
