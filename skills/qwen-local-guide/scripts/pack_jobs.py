# -*- coding: utf-8 -*-
"""로컬(Qwen) 작업 꾸러미를 만든다: jobs.jsonl(로컬용으로 고친 프롬프트) + qwen_local.py + 참고 그림 + README.
python3 pack_jobs.py <jobs.jsonl> <참고그림_폴더> <출력.zip> [--title 제목]
GPT용으로 쓴 jobs.jsonl을 넣어도 된다 — 프롬프트에 로컬 규칙이 자동으로 붙는다."""
import argparse, json, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from qwen_local import localize, warnings_for  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("jobs"); ap.add_argument("refdir"); ap.add_argument("zip")
ap.add_argument("--title", default="로컬 Qwen 작업 꾸러미")
a = ap.parse_args()
jobs = [json.loads(l) for l in open(a.jobs, encoding="utf-8") if l.strip()]
keys = {j["key"] for j in jobs}
bad = []
for j in jobs:
    for k in ("key", "prompt", "size"):
        if k not in j:
            bad.append(f"{j.get('key', '?')}: {k} 없음")
    if j.get("size") not in ("1536x1024", "1024x1536", "1024x1024"):
        bad.append(f"{j['key']}: size {j.get('size')}")
    for r in j.get("refs", []):
        if r.startswith("out:") and r[4:] not in keys:
            bad.append(f"{j['key']}: {r} 없음")
        if r.startswith("refs/") and not os.path.exists(os.path.join(a.refdir, r[5:])):
            bad.append(f"{j['key']}: 참고 그림 파일 {r} 없음")
if bad:
    sys.exit("\n".join(bad))
for j in jobs:
    j["engine"] = "qwen-local"
    j["prompt"] = localize(j)
    for w in warnings_for(j):
        print(f"주의 {j['key']}: {w}")
readme = f"""{a.title} ({len(jobs)}장) — 로컬 Qwen(5060 Ti) 전용, API 키·비용 없음

준비: Anaconda Prompt 창 하나에서 ComfyUI를 켜 둔다 (닫지 않음)
    conda activate D:\\users\\mrobo\\comfyui
    cd /d I:\\AI\\ComfyUI
    python main.py --listen 127.0.0.1 --port 8188   (자동 실행을 등록했으면 이미 켜져 있음)

1) 이 zip을 I:\\AI\\qwen 에 푼다 → qwen_jobs 폴더
2) 다른 Anaconda Prompt 창에서:
    conda activate D:\\users\\mrobo\\comfyui
    cd /d I:\\AI\\qwen\\qwen_jobs
3) 목록 확인:      python qwen_local.py --dry-run   (화질 high = 8단계 + 2배 키우기, 장당 약 95초)
4) 첫 두 장 시험:  python qwen_local.py --limit 6 --variants 3   (--limit은 만든 파일 수)
5) 전체:           python qwen_local.py --variants 3
   - 여러 개 뽑아 고르기: python qwen_local.py --variants 3   (키, 키__v2, 키__v3)
   - 다시 뽑기: out 에서 그 파일만 지우고 다시 실행
6) 끝나면 out 폴더와 log.csv 를 zip으로 묶어 보내 주세요.
"""
with zipfile.ZipFile(a.zip, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("qwen_jobs/jobs.jsonl", "".join(json.dumps(j, ensure_ascii=False) + "\n" for j in jobs))
    z.writestr("qwen_jobs/README.txt", readme)
    z.write(os.path.join(HERE, "qwen_local.py"), "qwen_jobs/qwen_local.py")
    for r in sorted({r[5:] for j in jobs for r in j.get("refs", []) if r.startswith("refs/")}):
        z.write(os.path.join(a.refdir, r), "qwen_jobs/refs/" + r)
print("packed", len(jobs), "→", a.zip)
