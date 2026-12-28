# -*- coding: utf-8 -*-
"""jobs.jsonl + gpt_images.py + 쓰인 참고 그림 + README를 zip 하나로 묶는다.
python3 pack_jobs.py <jobs.jsonl> <참고그림_폴더> <출력.zip> [--title 제목]
jobs.jsonl의 refs 가운데 "refs/파일"은 <참고그림_폴더>/파일 에서 가져온다."""
import argparse, json, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("jobs"); ap.add_argument("refdir"); ap.add_argument("zip"); ap.add_argument("--title", default="GPT 이미지 API 작업 꾸러미")
a = ap.parse_args()
jobs = [json.loads(l) for l in open(a.jobs, encoding="utf-8") if l.strip()]
keys = {j["key"] for j in jobs}
bad = []
for j in jobs:
    for k in ("key", "prompt", "size"):
        if k not in j: bad.append(f"{j.get('key','?')}: {k} 없음")
    if j.get("size") not in ("1536x1024", "1024x1536", "1024x1024"): bad.append(f"{j['key']}: size {j.get('size')}")
    for r in j.get("refs", []):
        if r.startswith("out:") and r[4:] not in keys: bad.append(f"{j['key']}: {r} 없음")
        if r.startswith("refs/") and not os.path.exists(os.path.join(a.refdir, r[5:])): bad.append(f"{j['key']}: 참고 그림 파일 {r} 없음")
if bad: sys.exit("\n".join(bad))
readme = f"""{a.title} ({len(jobs)}장)

1) 이 폴더에서:  pip install openai pillow
2) API 키는 환경 변수로만:  export OPENAI_API_KEY=...   (PowerShell: $env:OPENAI_API_KEY="...")
3) 목록 확인(비용 0):        python gpt_images.py --dry-run
4) 2장만 시험:               python gpt_images.py --limit 2
5) 전체:                     python gpt_images.py
   - out:키 로 이어진 그림(설정 시트 → A → B)은 앞 그림이 먼저 만들어집니다.
   - 중간에 멈춰도 다시 실행하면 이미 만든 그림은 건너뜁니다.
   - 화질 --quality low/medium/high, 모델 --model (없는 모델이면 자동으로 다음 모델)
6) 끝나면 out 폴더(와 log.csv)를 zip으로 묶어 보내 주세요.
"""
with zipfile.ZipFile(a.zip, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(a.jobs, "gpt_jobs/jobs.jsonl")
    z.writestr("gpt_jobs/README.txt", readme)
    z.write(os.path.join(HERE, "gpt_images.py"), "gpt_jobs/gpt_images.py")
    for r in sorted({r[5:] for j in jobs for r in j.get("refs", []) if r.startswith("refs/")}):
        z.write(os.path.join(a.refdir, r), "gpt_jobs/refs/" + r)
print("packed", len(jobs), "→", a.zip)
