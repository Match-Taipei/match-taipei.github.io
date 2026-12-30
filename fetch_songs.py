import json
import os
import time
import requests

API_URL = "https://song.corp.com.tw/api/song.aspx"
COMPANY = "瑞影"
OUTPUT_FILE = "songs.json"

CATEGORIES = [
    ("國語", "國"),
    ("台語", "台"),
    ("粵語", "粵"),
    ("英文", "英"),
    ("日文", "日"),
    ("客家", "客"),
    ("兒歌", "兒"),
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://song.corp.com.tw/songs.aspx",
}


def fetch_batch(lang_param: str, min_id: int = 0):
    params = {
        "company": COMPANY,
        "cusType": "new",
        "minId": str(min_id),
        "oid": "",
        "lang": lang_param,
        "board": "",
        "keyword": "",
        "singer": "",
        "sex": "",
        "Len": "",
        "songDate": "",  # 留空＝不限月份，抓全部曲庫
    }
    resp = requests.get(API_URL, params=params, headers=HEADERS, timeout=25)
    resp.raise_for_status()
    return resp.json()


def main():
    all_songs = []
    seen_codes = set()

    for label, param in CATEGORIES:
        print(f"\n正在抓取【{label}】...")
        min_id = 0
        batch_num = 0
        cat_added = 0

        while batch_num < 1000:  # 安全上限（每批 50 首，最多 50,000 首／語種）
            batch_num += 1
            try:
                data = fetch_batch(param, min_id)
            except Exception as e:
                print(f"  -> 第 {batch_num} 批請求失敗 (minId={min_id}): {e}")
                break

            if not isinstance(data, list) or len(data) == 0:
                print(f"  -> 【{label}】抓取完畢！本語種共新增 {cat_added} 首。")
                break

            seqs = []
            added = 0
            for item in data:
                if not isinstance(item, dict):
                    continue
                seq = item.get("seq")
                if isinstance(seq, int):
                    seqs.append(seq)
                elif isinstance(seq, str) and seq.isdigit():
                    seqs.append(int(seq))

                code = str(item.get("code") or "").strip()
                name = str(item.get("name") or "").strip()
                singer = str(item.get("singer") or "").strip()
                tag = str(item.get("songDate") or "").strip()

                if code and name and code not in seen_codes:
                    seen_codes.add(code)
                    all_songs.append({
                        "code": code,
                        "name": name,
                        "singer": singer,
                        "lang": label,
                        "tag": tag,
                    })
                    added += 1
                    cat_added += 1

            print(
                f"  -> 第 {batch_num} 批：取得 {len(data)} 首，新增 {added} 首（本語種累計 {cat_added} 首，總計 {len(all_songs)} 首）"
            )

            if not seqs:
                print(f"  -> 找不到 seq 欄位，停止抓取【{label}】。")
                break

            next_min_id = max(seqs)
            if next_min_id <= min_id:
                print(f"  -> seq 未再增加（{next_min_id} <= {min_id}），【{label}】已到底部。")
                break

            min_id = next_min_id
            time.sleep(0.25)

    print(f"\n全部完成！共抓到 {len(all_songs)} 首歌曲。")

    # 防呆：如果新抓到的數量比舊檔案少超過 10%，就不覆蓋
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                old_songs = json.load(f)
            if len(old_songs) > 0 and len(all_songs) < len(old_songs) * 0.9:
                print(
                    f"警告：新資料 ({len(all_songs)}) 比舊資料 ({len(old_songs)}) 少超過 10%，跳過覆蓋！"
                )
                return
        except Exception:
            pass

    if all_songs:
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(all_songs, f, ensure_ascii=False, indent=2)
        print(f"已成功儲存至 {OUTPUT_FILE}")
    else:
        print("未抓到任何歌曲。")


if __name__ == "__main__":
    main()
