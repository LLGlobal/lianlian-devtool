# EW DevTool

Wallet test environment dev tool for account registration and developer setup.

## 1. Installation

**Python version:** 3.7 or above

**Install dependencies:**

```bash
pip install requests cryptography
```

## 2. Usage

**Step 1** - Register account and submit KYC:

```bash
python main.py register
```

**Step 2** - Wait for KYC approval (contact LianLian dev team)

**Step 3** - Activate developer account and get API credentials:

```bash
python main.py developer
```

## 3. Configuration

Edit `config/config.json` before running. Set field value to `"auto"` for auto-generation, or specify your own value.

```json
{
  "email": "auto",
  "password": "auto",
  "country": "auto",
  "kyc_name": "auto",
  "cert_no": "auto"
}
```

| Field | Description | Default (when "auto") |
|-------|-------------|-----------------------|
| email | Registration email | {country}{timestamp}@chacuo.net |
| password | Login password | test12345678 |
| country | Country code (HK/CN) | HK |
| kyc_name | Company name | {country} AUTO XXX INC |
| cert_no | Business certificate number | Random 5-digit number |

### config/accounts/

Auto-generated after successful registration. The `developer` scenario reads from this directory automatically (uses the latest file, or specify email: `python main.py developer your@email.com`).
