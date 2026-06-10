"""Register/Login/Submit KYC scenario"""

import hashlib
import json
import os
import random
import string
import time
from datetime import datetime, timedelta

SSO_URL = "https://test-global-api.lianlianpay-inc.com"
BASE_URL = "https://business-test.lianlianpay.com"
BP_UNI_ENTITY_ID = "202305201000001"
CAPTCHA = "000000"
HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/plain, */*",
    "LLPAY-Signature": "${ll_signature}",
    "Authorization": "${Authorization}",
}
REGION_PHONE_DISTRICT = {
    "US": "US", "EU": "DE", "GB": "GB", "SG": "SG",
    "HK": "US", "VN": "VN", "TH": "TH", "BR": "BR", "CN": "CN",
}


def md5(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def double_md5(text):
    return md5(md5(text))


def rand_email(country):
    return f"{country}{time.strftime('%Y%m%d%H%M%S')}@chacuo.net"


def rand_phone():
    return "332" + "".join(random.choices("0123456789", k=6))


def rand_name(country):
    return f"{country} AUTO " + "".join(random.choices(string.ascii_uppercase, k=3)) + " INC"


def rand_name_en():
    return "AUTO " + "".join(random.choices(string.ascii_uppercase, k=3)) + " INC"


def rand_cert_no():
    return str(random.randint(10000, 99999))


def cert_exp():
    return (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d 00:00:00")


def resolve(value, generator):
    if value == "auto":
        return generator() if callable(generator) else generator
    return value


def _staff(staff_type):
    exp = cert_exp()
    return {
        "staffType": staff_type, "extendOne": "upload", "extendTwo": '{"staffVerifyType":"4"}',
        "name": "周绿薇", "nameEn": "ZHOU LV WEI", "nationality": "CN", "phone": "", "birthday": 852048000000,
        "contactAddress": {"addrCountry": "CN", "addressLineOne": "长河街道", "addressLineTwo": "", "city": "杭州", "postalCode": "030000", "province": "浙江"},
        "individualCerts": [{"attachment": [
            {"attachmentType": "0", "fileFlag": "0", "fileName": "id_front.jpg", "filePath": "/customerCenter/LLINTL20210916101/22b874f9-0e9e-4b8b-9b5a-e77ab3acff64.jpg", "fileType": "0"},
            {"attachmentType": "0", "fileFlag": "1", "fileName": "id_back.jpg", "filePath": "/customerCenter/LLINTL20210916101/a0848acb-a698-4709-872e-1db87db3d845.jpg", "fileType": "0"},
        ], "certNo": "621535197608185775", "certType": "0", "certIssueDate": 1656950400000, "certExpirationDate": exp, "isCertPermanent": False, "idCountry": "CN"}],
        "attachments": [{"attachmentType": "0", "fileFlag": "2", "fileType": "0", "fileName": "id_hold.jpg", "filePath": "/customerCenter/LLINTL20210916101/85a1393f-a9b4-49ba-adc2-343cf5e96db6.jpg"}],
    }


def build_kyc_hk(kyc_name, cert_no, country):
    return {
        "corporateBase": {
            "name": kyc_name, "nameEn": rand_name_en(),
            "enterpriseProperty": "5", "businessNatureOne": "实物电商", "businessNatureTwo": "服饰箱包",
            "monthlyIncome": "$100,000-$500,000", "registerDate": "2023-06-01", "website": "", "memo": "",
            "registerAddress": {"addrCountry": country, "province": "浙江", "city": "杭州", "postalCode": "030000", "addressLineOne": "xx街道", "addressLineTwo": ""},
            "businessAddress": {"addrCountry": country, "province": "浙江", "city": "杭州", "postalCode": "030000", "addressLineOne": "xx街道", "addressLineTwo": ""},
            "corporateCerts": [
                {"certType": "19", "certNo": cert_no, "idCountry": country, "certIssueDate": 1685548800000, "certExpirationDate": cert_exp(), "isCertPermanent": False,
                 "attachment": [{"attachmentType": "19", "fileType": "0", "fileName": "cert1.jpg", "filePath": "/customerCenter/LLINTL20210916101/79ad9511-d1d6-4e52-9fd8-974bf371ab9c.jpg"}]},
                {"certType": "18", "certNo": rand_cert_no(), "idCountry": country,
                 "attachment": [{"attachmentType": "18", "fileType": "0", "fileName": "cert2.jpg", "filePath": "/customerCenter/LLINTL20210916101/84ea9069-90e9-46c6-bd6f-f06cf4e18b7a.jpg"}]},
            ],
            "attachments": [],
        },
        "staffList": [_staff("5"), _staff("4"), _staff("7")],
    }


def build_kyc_cn(kyc_name, cert_no, country):
    return {
        "corporateBase": {
            "name": kyc_name, "nameEn": rand_name_en(),
            "enterpriseProperty": "5", "businessNatureOne": "实物电商", "businessNatureTwo": "服饰箱包",
            "monthlyIncome": "$100,000-$500,000", "registerDate": "2019-07-06", "website": "", "memo": "",
            "registerAddress": {"addrCountry": "CN", "province": "浙江", "city": "杭州", "postalCode": "310000", "addressLineOne": "xx街道", "addressLineTwo": ""},
            "businessAddress": {"addrCountry": "CN", "province": "浙江", "city": "杭州", "postalCode": "310000", "addressLineOne": "xx街道", "addressLineTwo": ""},
            "corporateCerts": [
                {"certType": "11", "certNo": cert_no, "idCountry": "CN", "certIssueDate": 1562342400000, "certExpirationDate": cert_exp(), "isCertPermanent": False,
                 "attachment": [{"attachmentType": "11", "fileType": "0", "fileName": "license.jpg", "filePath": "/customerCenter/LLINTL20210916101/5618abeb-bcea-4ac2-9aa1-ec624183de77.jpg"}]},
            ],
            "attachments": [],
        },
        "staffList": [_staff("2"), _staff("4"), _staff("7")],
    }


def _validate(country, email, password, kyc_name, cert_no):
    """Validate config values, return error message or None"""
    import re

    # country: only HK/CN supported
    if country not in ("HK", "CN"):
        return f"country must be HK or CN, got: {country}"

    # email: valid format, max 100 chars
    if len(email) > 100:
        return f"email too long (max 100), got {len(email)} chars"
    if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
        return f"invalid email format: {email}"

    # password: 12-32 chars, at least 2 of: numbers, letters, symbols
    if len(password) < 12 or len(password) > 32:
        return f"password must be 12-32 characters, got {len(password)}"
    types = 0
    if re.search(r'[0-9]', password):
        types += 1
    if re.search(r'[a-zA-Z]', password):
        types += 1
    if re.search(r'[^a-zA-Z0-9]', password):
        types += 1
    if types < 2:
        return "password must include at least 2 of: numbers, letters, symbols"

    # kyc_name: max 30 chars
    if len(kyc_name) > 30:
        return f"kyc_name too long (max 30), got {len(kyc_name)} chars"

    # cert_no: alphanumeric only, 3-64 chars, no spaces
    if not re.match(r'^[a-zA-Z0-9]{3,64}$', cert_no):
        return f"cert_no must be 3-64 alphanumeric characters (no spaces), got: {cert_no}"

    return None


def run(session, cfg):
    """Execute register/login/submit KYC flow"""
    country = resolve(cfg.get("country", "auto"), lambda: "HK")
    email = resolve(cfg.get("email", "auto"), lambda: rand_email(country))
    password = resolve(cfg.get("password", "auto"), lambda: "test12345678")
    phone = rand_phone()
    phone_district = REGION_PHONE_DISTRICT.get(country, "US")
    kyc_name = resolve(cfg.get("kyc_name", "auto"), lambda: rand_name(country))
    cert_no = resolve(cfg.get("cert_no", "auto"), rand_cert_no)

    # Validate config
    err = _validate(country, email, password, kyc_name, cert_no)
    if err:
        print(f"[FAIL] Config validation error: {err}")
        return False

    # Step 1: Create account
    resp = session.post(f"{SSO_URL}/cb-ew-biz-gateway/create/sso/accountqa", json={
        "identifier": str(int(time.time() * 1000)),
        "email": email, "password": password, "countryCode": country,
        "entityType": "CORPORATE", "phoneDistrict": phone_district, "phone": phone,
        "ssoRegion": country, "bizSource": "BUSINESS_WALLET", "ewBpUniEntityId": BP_UNI_ENTITY_ID,
    }, timeout=30)
    r1 = resp.json()
    if not r1.get("success"):
        print(f"[FAIL] Account creation failed: {r1.get('message') or r1.get('msg')}")
        return False

    # Step 2: Login
    resp = session.post(f"{BASE_URL}/cb-va-sso-api/login", json={
        "password": double_md5(password), "loginName": email.lower(),
        "captchaType": "MOBILE", "captcha": CAPTCHA,
    }, timeout=30)
    r2 = resp.json()
    if not r2.get("success"):
        print(f"[FAIL] Login failed: {r2.get('msg')}")
        return False
    token = r2["data"]["token"]

    # Step 3: Gateway login
    resp = session.post(f"{BASE_URL}/cb-ew-biz-gateway/manager/login",
                        json={"token": token},
                        headers={"bpentityid": BP_UNI_ENTITY_ID}, timeout=30)
    r3 = resp.json()
    if not r3.get("success"):
        print(f"[FAIL] Gateway login failed: {r3.get('msg')}")
        return False
    user_id = r3.get("model", {}).get("selectedUserId")

    # Step 4: Select user
    if user_id:
        resp = session.post(f"{BASE_URL}/cb-ew-biz-gateway/manager/select/user",
                            json={"userId": user_id},
                            headers={"bpentityid": BP_UNI_ENTITY_ID}, timeout=30)
        r4 = resp.json()
        if not r4.get("success"):
            print(f"[FAIL] User selection failed: {r4.get('msg')}")
            return False

    # Step 5: Submit KYC
    kyc_data = build_kyc_cn(kyc_name, cert_no, country) if country == "CN" else build_kyc_hk(kyc_name, cert_no, country)
    resp = session.post(f"{BASE_URL}/cb-ew-biz-gateway/kyc/v2/enterprise/submit", json=kyc_data, timeout=30)
    r5 = resp.json()
    if not r5.get("success"):
        print(f"[FAIL] KYC submission failed: {r5.get('msg')}")
        return False

    print("[OK] Registration and KYC submission successful")
    print(f"  Email:       {email}")
    print(f"  Password:    {password}")
    print(f"  KYC Name:    {kyc_name}")
    print(f"  KYC Status:  Submitted (pending review)")

    # Save account info to config/accounts/
    _save_account(email, password, country, kyc_name)
    return True


def _save_account(email, password, country, kyc_name):
    """Save account info after successful registration"""
    import os
    from datetime import datetime
    accounts_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "accounts")
    os.makedirs(accounts_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    filename = f"{email.replace('@','_at_')}_{ts}.json"
    data = {
        "email": email,
        "password": password,
        "country": country,
        "kyc_name": kyc_name,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    path = os.path.join(accounts_dir, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"  Account file: config/accounts/{filename}")
