# -*- coding: utf-8 -*-
"""GPT 이미지 API로 jobs.jsonl의 그림을 차례로 만든다.

회원님 컴퓨터에서 실행합니다. API 키는 대화창에 붙이지 말고 환경 변수로만 넣으세요.
    pip install openai pillow
    export OPENAI_API_KEY=...            (Windows PowerShell: $env:OPENAI_API_KEY="...")
    python gpt_images.py --dry-run         # 무엇을 만들지 목록만 보기 (비용 0)
    python gpt_images.py --limit 2         # 2장만 먼저 만들어 보기
    python gpt_images.py                   # 전체 (이미 만든 그림은 건너뜀 — 중간에 멈춰도 다시 실행하면 이어서)
    python gpt_images.py --only ref_       # 이름이 ref_로 시작하는 것만
    python gpt_images.py --quality high    # 화질 바꾸기 (low · medium · high)

jobs.jsonl 한 줄 = 그림 하나:
  key     파일 이름(out/<key>.png)
  prompt  요청 문장
  size    1536x1024(가로) 또는 1024x1536(세로)
  refs    참고 그림. "refs/파일" = 꾸러미에 든 그림, "out:키" = 앞에서 만든 그림(그 그림이 먼저 만들어진다)
결과: out/*.png 와 log.csv(시각, 키, 상태, 걸린 초, 시도 수, 메시지). out 폴더와 log.csv를 zip으로 보내 주세요.
"""
import argparse, base64, csv, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
FALLBACK = ["gpt-image-2.5-sunburst", "gpt-image-2.5-flare", "gpt-image-2"]

def load_jobs(path):
    jobs = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    keys = {j["key"] for j in jobs}
    for j in jobs:
        for r in j.get("refs", []):
            if r.startswith("out:") and r[4:] not in keys:
                sys.exit(f"{j['key']}: 참고 그림 {r} 이 jobs.jsonl에 없습니다")
    # out: 참고가 있는 그림은 그 그림 뒤로 (위상 정렬)
    order, seen = [], set()
    by = {j["key"]: j for j in jobs}
    def visit(k, stack=()):
        if k in seen:
            return
        if k in stack:
            sys.exit("참고 그림이 서로 물려 있습니다: " + " → ".join(stack + (k,)))
        for r in by[k].get("refs", []):
            if r.startswith("out:"):
                visit(r[4:], stack + (k,))
        seen.add(k); order.append(by[k])
    for j in jobs:
        visit(j["key"])
    return order

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", default=os.path.join(HERE, "jobs.jsonl"))
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--model", default="gpt-image-2.5-sunburst", help="없는 모델이면 FALLBACK 순서로 바꿔 시도")
    ap.add_argument("--quality", default="medium", choices=["low", "medium", "high"])
    ap.add_argument("--only", default="", help="키가 이 글자로 시작하는 그림만")
    ap.add_argument("--limit", type=int, default=0, help="이번 실행에서 새로 만들 최대 장수")
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    jobs = load_jobs(a.jobs)
    os.makedirs(a.out, exist_ok=True)
    todo = [j for j in jobs if j["key"].startswith(a.only) and not os.path.exists(os.path.join(a.out, j["key"] + ".png"))]
    print(f"전체 {len(jobs)}장 · 이미 있음 {len(jobs) - len([j for j in jobs if not os.path.exists(os.path.join(a.out, j['key'] + '.png'))])}장 · 이번 대상 {len(todo)}장")
    if a.dry_run:
        for j in todo:
            print(f"  {j['key']:<22} {j['size']:<10} 참고 {', '.join(j.get('refs', [])) or '없음'}")
        return
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("OPENAI_API_KEY 환경 변수가 없습니다.")
    from openai import OpenAI
    client = OpenAI()
    models = [a.model] + [m for m in FALLBACK if m != a.model]
    use_mod = True
    logp = os.path.join(HERE, "log.csv")
    new = not os.path.exists(logp)
    log = open(logp, "a", newline="", encoding="utf-8")
    w = csv.writer(log)
    if new:
        w.writerow(["time", "key", "status", "seconds", "tries", "model", "quality", "size", "refs", "message"])
    made = 0
    for j in todo:
        if a.limit and made >= a.limit:
            print(f"--limit {a.limit}장에 닿아 멈춥니다."); break
        refs = []
        missing = False
        for r in j.get("refs", []):
            p = os.path.join(a.out, r[4:] + ".png") if r.startswith("out:") else os.path.join(HERE, r)
            if not os.path.exists(p):
                print(f"  {j['key']}: 참고 그림 {r} 이 아직 없어 건너뜁니다"); missing = True; break
            refs.append(p)
        if missing:
            w.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), j["key"], "skipped", 0, 0, a.model, a.quality, j["size"], ";".join(j.get("refs", [])), "missing ref"]); log.flush(); continue
        t0, tries, msg, ok = time.time(), 0, "", False
        while tries <= a.retries and not ok:
            tries += 1
            try:
                if refs:
                    files = [open(p, "rb") for p in refs]
                    try:
                        res = client.images.edit(model=models[0], image=files, prompt=j["prompt"], size=j["size"], quality=a.quality)
                    finally:
                        for f in files: f.close()
                else:
                    kw = dict(moderation="low") if use_mod else {}
                    res = client.images.generate(model=models[0], prompt=j["prompt"], size=j["size"], quality=a.quality, **kw)
                open(os.path.join(a.out, j["key"] + ".png"), "wb").write(base64.b64decode(res.data[0].b64_json))
                ok, msg = True, "ok"
            except Exception as e:
                msg = str(e).replace("\n", " ")[:300]
                print(f"  {j['key']} 시도 {tries} 실패: {msg}")
                low = msg.lower()
                if "does not exist" in low or "model_not_found" in low or "invalid model" in low:
                    if len(models) > 1:
                        print(f"  → 모델 {models[0]} 을 쓸 수 없어 {models[1]} 로 바꿉니다"); models.pop(0); tries -= 1; continue
                    sys.exit("쓸 수 있는 모델이 없습니다. --model 로 계정에서 쓸 수 있는 이미지 모델 이름을 넣어 주세요.")
                if "moderation" in low and "unknown" in low or "unrecognized" in low and "moderation" in low:
                    use_mod = False; tries -= 1; continue
                if "safety" in low or "moderation_blocked" in low:
                    break
                time.sleep(5 * tries)
        sec = round(time.time() - t0, 1)
        w.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), j["key"], "ok" if ok else "failed", sec, tries, models[0], a.quality, j["size"], ";".join(j.get("refs", [])), msg]); log.flush()
        if ok:
            made += 1
            print(f"✔ {j['key']} ({sec}초, 시도 {tries})")
    log.close()
    print(f"새로 만든 그림 {made}장 → {a.out}")

if __name__ == "__main__":
    main()
