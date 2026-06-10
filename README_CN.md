# EW DevTool

钱包测试环境开发调试工具，用于账号注册和开发者信息获取。

## 1. 安装依赖

**Python 版本:** 3.7 及以上

**安装依赖库:**

```bash
pip install requests cryptography
```

## 2. 使用方法

**Step 1** - 注册账号并提交KYC:

```bash
python main.py register
```

**Step 2** - 等待KYC审核通过（需联系连连开发团队）

**Step 3** - 获取开发者信息:

```bash
python main.py developer
```

## 3. 配置说明

运行前编辑 `config/config.json`。字段值设为 `"auto"` 表示自动随机生成，填写其他值则使用指定值。

```json
{
  "email": "auto",
  "password": "auto",
  "country": "auto",
  "kyc_name": "auto",
  "cert_no": "auto"
}
```

| 字段 | 说明 | 默认值 (auto时) |
|------|------|-----------------|
| email | 注册邮箱 | {国家}{时间戳}@chacuo.net |
| password | 登录密码 | test12345678 |
| country | 国家代码 (HK/CN) | HK |
| kyc_name | 企业名称 | {国家} AUTO XXX INC |
| cert_no | 企业证件号 | 随机5位数字 |

### config/accounts/

注册成功后自动生成账号文件。`developer` 场景会自动读取该目录（默认使用最新文件，也可指定邮箱: `python main.py developer your@email.com`）。
