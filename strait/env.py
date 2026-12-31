"""讀 .env 裡的金鑰。金鑰只放在記憶體，不寫進資料庫、網頁或匯出檔。"""


def load_env(path):
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return {}
    pairs = (line.split("=", 1) for line in lines if "=" in line and not line.lstrip().startswith("#"))
    return {key.strip(): value.strip() for key, value in pairs if value.strip()}
