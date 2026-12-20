# -*- coding: utf-8 -*-
"""로컬 ComfyUI로 그림을 만든다. 엔진 두 가지: Qwen-Image-2.1(기본, 포트 8189) · Qwen-Image-Edit-2511(--engine 2511, 상업용일 때만).

엔진 (--engine)
  2511 : 기존 환경 (ComfyUI I:\\AI\\ComfyUI, 포트 8188). 아래 화질 단계·키우기 설명은 2511 기준.
  2.1  : 새 환경 (ComfyUI I:\\AI\\ComfyUI_21, 포트 8189 자동). 결과는 out_21 폴더(2511 결과와 섞이지 않음).
         화질 fast 12단계 · high 25단계(기본, 공식 템플릿) · max 40단계, cfg 1, euler/simple.
         키우기 기본 끔(2.1은 2K까지 바로 그림). 참고 그림 최대 10장(첫 장이 바탕).
         --keep-ref-size : 출력 크기를 첫 참고 그림에 맞춤(표정만 바꾸기 같은 편집). 없으면 --size·jobs의 size.
         jobs 줄의 "seed" 값이 있으면 그 시드를 쓴다(--seed가 우선).
         꾸러미에서는 "keep_ref_size": true 줄, 또는 첫 참고가 out:이고 "Same image"로 시작하는 편집 줄(구도 바꾸기 framing 줄은 제외)에 자동 적용.
                           jobs 줄마다 "keep_ref_size": true 로도 켤 수 있다 (편집 줄에 권장: 잡티 방지).
         라이선스: Qwen Research License(연구·평가 목적에 한함). 비교 시험용.
  예) python qwen_local.py --engine 2.1 --text "A cat reading a book" --size 1024x1024 --name t21
      python qwen_local.py 꾸러미.zip --engine 2.1 --limit 2

화질 단계 (--quality)
  fast : Lightning 4steps LoRA, 4단계 (장당 30~50초) — 이전 qwen_local.py와 같음
  high : Lightning 8steps LoRA, 8단계 (장당 1~1.5분) — 기본값
  max  : LoRA 없이 30단계, cfg 2.5, 네거티브 프롬프트 (장당 5분 이상)
키우기 (--upscale 2 기본, 0이면 끔): 4x-AnimeSharp로 키운 뒤 2배 크기로 맞춘다.
추가로 받을 파일
  ComfyUI\\models\\loras\\Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors
    https://huggingface.co/lightx2v/Qwen-Image-Edit-2511-Lightning
  ComfyUI\\models\\upscale_models\\4x-AnimeSharp.safetensors
    https://huggingface.co/Kim2091/AnimeSharp


준비: ComfyUI를 켜 둔다 (Anaconda Prompt 창 하나를 열어 두기)
    conda activate D:\\users\\mrobo\\comfyui
    cd /d I:\\AI\\ComfyUI
    python main.py

사용: 다른 Anaconda Prompt 창에서 (추가 설치 없음, 파이썬만 있으면 됨)
  [GPT 작업 꾸러미 zip을 그대로 — 가장 쉬운 방법]
    python qwen_local.py ulsan_lab_gpt_redo_5.zip --dry-run
    python qwen_local.py ulsan_lab_gpt_redo_5.zip --limit 2
    python qwen_local.py ulsan_lab_gpt_redo_5.zip
    → zip 옆에 "<이름>_local" 폴더가 생기고, 그 안의 out 폴더와 log.csv에 결과가 쌓인다.
      프롬프트는 자동으로 로컬용으로 바뀐다 (jobs_local.jsonl에 바뀐 내용이 남음).
  [한 장 바로 만들기 — 글만 넣기]
    python qwen_local.py --text "A pixel-art cat reading a book" --name test1
  [참고 그림을 붙여 한 장]
    python qwen_local.py --text "Same character, waving hand" --ref haru.png --name test2
  [jobs.jsonl 묶음 — gpt_images.py와 같은 형식]
    python qwen_local.py --dry-run          # 목록만 보기
    python qwen_local.py --limit 2          # 2장만 먼저
    python qwen_local.py                    # 전체 (이미 만든 그림은 건너뜀)
    python qwen_local.py --only ref_        # 키가 ref_로 시작하는 것만
    python qwen_local.py --variants 3       # 그림마다 3개씩 (키, 키__v2, 키__v3) 뽑아 고르기

jobs.jsonl 한 줄 = 그림 하나: key, prompt, size, refs ("refs/파일" 또는 "out:키").
  "engine" 필드가 있는 줄은 "qwen-local"인 줄만 만든다 (--all 이면 전부).
  참고 그림은 앞에서부터 3장까지만 쓴다 (이 모델의 한계).
결과: out/<key>.png 와 log.csv
"""
import argparse, csv, json, mimetypes, os, random, sys, time, uuid
import urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))

UNET = "qwen-image-edit-2511-Q4_K_M.gguf"
CLIP = "qwen_2.5_vl_7b_fp8_scaled.safetensors"
VAE = "qwen_image_vae.safetensors"
LORA = "Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors"
QUALITY = {"fast": ("Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors", 4, 1.0),
           "high": ("Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors", 8, 1.0),
           "max": (None, 30, 2.5)}
NEG_MAX = "blurry, low quality, low resolution, pixelated, jagged edges, pixel art, text, letters, watermark, logo, extra fingers, deformed hands, character sheet, multiple views"
UPSCALE_MODEL = "4x-AnimeSharp.safetensors"
UPSCALE = 2.0

# Qwen-Image-2.1 (공식 Comfy-Org 파일 이름)
ENGINE = "2511"
UNET21 = "qwen_image_2.1_int8_convrot.safetensors"
CLIP21 = ("qwen3vl_8b_int8_convrot.safetensors", "qwen3vl_8b_w4a8.safetensors", "qwen3vl_8b_bf16.safetensors")
VAE21 = "qwen_image_2.1_vae_bf16.safetensors"
QUALITY21 = {"fast": 12, "high": 25, "max": 40}
MAXREF = 3
KEEP_REF_SIZE = False
USE_CACHE21 = False

SIZE_MAP = {"1536x1024": (1344, 768), "1024x1536": (832, 1216), "1024x1024": (1024, 1024)}


# ---------------------------------------------------------------- 서버와 주고받기
class Comfy:
    def __init__(self, base):
        self.base = base.rstrip("/")
        self.client_id = uuid.uuid4().hex
        # 내 컴퓨터 안의 서버이므로 프록시 설정을 거치지 않는다
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def _req(self, path, data=None, headers=None, timeout=60):
        req = urllib.request.Request(self.base + path, data=data, headers=headers or {})
        try:
            with self.opener.open(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            raise RuntimeError(f"HTTP {e.code} {path}: {body[:2000]}")
        except urllib.error.URLError as e:
            raise ConnectionError(str(e.reason))

    def get_json(self, path, timeout=60):
        return json.loads(self._req(path, timeout=timeout))

    def post_json(self, path, obj):
        return json.loads(self._req(path, json.dumps(obj).encode("utf-8"), {"Content-Type": "application/json"}))

    def upload(self, filepath, name):
        boundary = "----qwenlocal" + uuid.uuid4().hex
        ctype = mimetypes.guess_type(filepath)[0] or "application/octet-stream"
        with open(filepath, "rb") as f:
            content = f.read()
        parts = []
        for k, v in (("overwrite", "true"), ("type", "input")):
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\n'
                     f"Content-Type: {ctype}\r\n\r\n".encode() + content + b"\r\n")
        parts.append(f"--{boundary}--\r\n".encode())
        res = json.loads(self._req("/upload/image", b"".join(parts),
                                   {"Content-Type": f"multipart/form-data; boundary={boundary}"}))
        return f"{res['subfolder']}/{res['name']}" if res.get("subfolder") else res["name"]

    def options(self, node, field):
        info = self.get_json("/object_info/" + node)
        if node not in info:
            return None
        spec = info[node]["input"].get("required", {}).get(field) or info[node]["input"].get("optional", {}).get(field)
        if not spec:
            return []
        first = spec[0]
        if isinstance(first, list):
            return first
        if isinstance(spec, list) and len(spec) > 1 and isinstance(spec[1], dict):
            return spec[1].get("options", [])
        return []


def check_server(c):
    if ENGINE == "2.1":
        return check_server21(c)
    try:
        c.get_json("/system_stats", timeout=5)
    except ConnectionError:
        sys.exit("ComfyUI에 연결할 수 없습니다. 다른 Anaconda Prompt 창에서 ComfyUI(python main.py)를 먼저 켜 주세요.\n"
                 f"(주소: {c.base})")
    need = [("UnetLoaderGGUF", "unet_name", UNET, "ComfyUI-GGUF 노드가 없습니다. 매뉴얼 2단계를 하고 ComfyUI를 다시 켜 주세요.",
             "models\\unet"),
            ("CLIPLoader", "clip_name", CLIP, None, "models\\text_encoders"),
            ("VAELoader", "vae_name", VAE, None, "models\\vae"),
            ("LoraLoaderModelOnly", "lora_name", LORA, None, "models\\loras"),
            ("UpscaleModelLoader", "model_name", UPSCALE_MODEL, None, "models\\upscale_models")]
    need = [n for n in need if n[2]]
    problems = []
    for node, field, fname, missing_node_msg, folder in need:
        opts = c.options(node, field)
        if opts is None:
            problems.append(missing_node_msg or f"{node} 노드가 없습니다. ComfyUI를 최신으로 갱신해 주세요.")
        elif fname not in opts:
            problems.append(f"{fname} 파일이 ComfyUI\\{folder} 에 없습니다 (매뉴얼 3단계). ComfyUI를 켠 뒤 넣었다면 ComfyUI를 다시 켜 주세요.")
    if c.options("TextEncodeQwenImageEditPlus", "prompt") is None:
        problems.append("TextEncodeQwenImageEditPlus 노드가 없습니다. ComfyUI를 최신으로 갱신해 주세요 (git pull).")
    if problems:
        sys.exit("준비가 덜 됐습니다:\n  - " + "\n  - ".join(problems))


def check_server21(c):
    global CLIP, USE_CACHE21
    try:
        c.get_json("/system_stats", timeout=5)
    except ConnectionError:
        sys.exit("2.1용 ComfyUI에 연결할 수 없습니다. 다른 Anaconda Prompt 창에서 먼저 켜 주세요.\n"
                 "    conda activate D:\\users\\mrobo\\comfyui21\n    cd /d I:\\AI\\ComfyUI_21\n"
                 f"    python main.py --listen 127.0.0.1 --port 8189\n(주소: {c.base})")
    problems = []
    if c.options("TextEncodeQwenImage21", "prompt") is None:
        problems.append("TextEncodeQwenImage21 노드가 없습니다. ComfyUI_21을 0.37.0 이상으로 갱신해 주세요 (git pull → pip install -r requirements.txt).")
    opts = c.options("UNETLoader", "unet_name") or []
    if UNET21 not in opts:
        problems.append(f"{UNET21} 파일이 ComfyUI_21\\models\\diffusion_models 에 없습니다. 넣은 뒤 ComfyUI를 다시 켜 주세요.")
    opts = c.options("CLIPLoader", "clip_name") or []
    have = [n for n in CLIP21 if n in opts]
    if have:
        CLIP = have[0]
    else:
        problems.append(f"{CLIP21[0]} (또는 w4a8판) 파일이 ComfyUI_21\\models\\text_encoders 에 없습니다.")
    if VAE21 not in (c.options("VAELoader", "vae_name") or []):
        problems.append(f"{VAE21} 파일이 ComfyUI_21\\models\\vae 에 없습니다.")
    if UPSCALE_MODEL and UPSCALE_MODEL not in (c.options("UpscaleModelLoader", "model_name") or []):
        problems.append(f"{UPSCALE_MODEL} 파일이 ComfyUI_21\\models\\upscale_models 에 없습니다. 키우지 않으려면 --upscale 0.")
    USE_CACHE21 = c.options("QwenImage21Cache", "device") is not None
    if problems:
        sys.exit("준비가 덜 됐습니다 (2.1):\n  - " + "\n  - ".join(problems))


# ---------------------------------------------------------------- 그림 한 장 요청서
def to_wh(size):
    if size in SIZE_MAP:
        return SIZE_MAP[size]
    try:
        w, h = [int(x) for x in size.lower().split("x")]
    except Exception:
        return SIZE_MAP["1536x1024"]
    scale = (1024 * 1024 / (w * h)) ** 0.5
    m = 32 if ENGINE == "2.1" else 16
    return max(256, round(w * scale / m) * m), max(256, round(h * scale / m) * m)


def build_workflow21(prompt, ref_names, w, h, seed, steps, cfg, prefix):
    """공식 템플릿(image_qwen_image_2_1_t2i / image_edit)의 노드 연결을 그대로 옮긴 것."""
    wf = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": UNET21, "weight_dtype": "default"}},
        "3": {"class_type": "CLIPLoader", "inputs": {"clip_name": CLIP, "type": "qwen_image", "device": "default"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": VAE21}},
        "5": {"class_type": "TextEncodeQwenImage21", "inputs": {"clip": ["3", 0], "prompt": prompt,
                                                                "negative_prompt": "", "resolution": 1024}},
        "6": {"class_type": "EmptyLatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "9": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["5", 0], "negative": ["5", 1],
                                                   "latent_image": ["6", 0], "seed": seed, "steps": steps, "cfg": cfg,
                                                   "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
        "10": {"class_type": "VAEDecode", "inputs": {"samples": ["9", 0], "vae": ["4", 0]}},
        "11": {"class_type": "SaveImage", "inputs": {"images": ["10", 0], "filename_prefix": prefix}},
    }
    if USE_CACHE21:
        wf["2"] = {"class_type": "QwenImage21Cache", "inputs": {"model": ["1", 0], "device": "auto", "dtype": "default"}}
        wf["9"]["inputs"]["model"] = ["2", 0]
    if ref_names:
        wf["5"]["inputs"]["vae"] = ["4", 0]
        for i, name in enumerate(ref_names[:MAXREF], start=1):
            nid = str(20 + i)
            wf[nid] = {"class_type": "LoadImage", "inputs": {"image": name}}
            wf["5"]["inputs"][f"images.image_{i}"] = [nid, 0]
        if KEEP_REF_SIZE:
            wf["9"]["inputs"]["latent_image"] = ["5", 2]
            del wf["6"]
    if UPSCALE_MODEL and UPSCALE > 1:
        wf["12"] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": UPSCALE_MODEL}}
        wf["13"] = {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": ["12", 0], "image": ["10", 0]}}
        wf["14"] = {"class_type": "ImageScaleBy", "inputs": {"image": ["13", 0], "upscale_method": "lanczos", "scale_by": UPSCALE / 4.0}}
        wf["11"]["inputs"]["images"] = ["14", 0]
    return wf


def build_workflow(prompt, ref_names, w, h, seed, steps, cfg, prefix):
    if ENGINE == "2.1":
        return build_workflow21(prompt, ref_names, w, h, seed, steps, cfg, prefix)
    wf = {
        "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": UNET}},
        "2": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": LORA, "strength_model": 1.0}},
        "3": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["2", 0] if LORA else ["1", 0], "shift": 3.1}},
        "4": {"class_type": "CLIPLoader", "inputs": {"clip_name": CLIP, "type": "qwen_image", "device": "default"}},
        "5": {"class_type": "VAELoader", "inputs": {"vae_name": VAE}},
        "6": {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {"clip": ["4", 0], "vae": ["5", 0], "prompt": prompt}},
        "7": {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {"clip": ["4", 0], "vae": ["5", 0], "prompt": "" if LORA else NEG_MAX}},
        "8": {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "9": {"class_type": "KSampler", "inputs": {"model": ["3", 0], "positive": ["6", 0], "negative": ["7", 0],
                                                   "latent_image": ["8", 0], "seed": seed, "steps": steps, "cfg": cfg,
                                                   "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
        "10": {"class_type": "VAEDecode", "inputs": {"samples": ["9", 0], "vae": ["5", 0]}},
        "11": {"class_type": "SaveImage", "inputs": {"images": ["10", 0], "filename_prefix": prefix}},
    }
    if not LORA:
        del wf["2"]
    if UPSCALE_MODEL and UPSCALE > 1:
        wf["12"] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": UPSCALE_MODEL}}
        wf["13"] = {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": ["12", 0], "image": ["10", 0]}}
        wf["14"] = {"class_type": "ImageScaleBy", "inputs": {"image": ["13", 0], "upscale_method": "lanczos", "scale_by": UPSCALE / 4.0}}
        wf["11"]["inputs"]["images"] = ["14", 0]
    for i, name in enumerate(ref_names[:3], start=1):
        nid = str(20 + i)
        wf[nid] = {"class_type": "LoadImage", "inputs": {"image": name}}
        wf["6"]["inputs"][f"image{i}"] = [nid, 0]
        wf["7"]["inputs"][f"image{i}"] = [nid, 0]
    return wf


def wait_idle(c, limit=7200):
    """ComfyUI 대기열이 빌 때까지 기다린다 (앞 그림이 아직 돌고 있으면 겹쳐 보내지 않기)."""
    t0 = time.time()
    while time.time() - t0 < limit:
        try:
            q = c.get_json("/queue")
            if not q.get("queue_running") and not q.get("queue_pending"):
                return
        except Exception:
            return
        time.sleep(3)


def cancel(c, pid):
    """시간을 넘긴 그림을 ComfyUI에서 멈추고 대기열에서 지운다."""
    for path, body in (("/queue", {"delete": [pid]}), ("/interrupt", {})):
        try:
            c._req(path, json.dumps(body).encode("utf-8"), {"Content-Type": "application/json"})
        except Exception:
            pass
    wait_idle(c, 300)


def run_one(c, key, prompt, ref_paths, size, seed, steps, cfg, out_dir, timeout, keep_ref=None):
    wait_idle(c)
    names = []
    for i, p in enumerate(ref_paths[:MAXREF]):
        ext = os.path.splitext(p)[1].lower() or ".png"
        names.append(c.upload(p, f"qwenlocal_{key}_{i}_{uuid.uuid4().hex[:6]}{ext}"))
    w, h = to_wh(size)
    global KEEP_REF_SIZE
    saved = KEEP_REF_SIZE
    if keep_ref is not None:
        KEEP_REF_SIZE = keep_ref
    try:
        wf = build_workflow(prompt, names, w, h, seed, steps, cfg, ("qwen21/" if ENGINE == "2.1" else "qwenlocal/") + key)
    finally:
        KEEP_REF_SIZE = saved
    res = c.post_json("/prompt", {"prompt": wf, "client_id": c.client_id})
    if res.get("node_errors"):
        raise RuntimeError("요청서 오류: " + json.dumps(res["node_errors"], ensure_ascii=False)[:1500])
    pid = res["prompt_id"]
    t0 = time.time()
    while True:
        time.sleep(1.5)
        hist = c.get_json("/history/" + pid)
        if pid in hist:
            entry = hist[pid]
            st = entry.get("status", {})
            if st.get("status_str") == "error":
                msgs = [m for m in st.get("messages", []) if m and m[0] == "execution_error"]
                detail = msgs[0][1].get("exception_message", "") if msgs else ""
                raise RuntimeError("ComfyUI 실행 오류: " + detail.strip()[:800])
            imgs = entry.get("outputs", {}).get("11", {}).get("images", [])
            if imgs:
                im = imgs[0]
                q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im.get("subfolder", ""), "type": im.get("type", "output")})
                data = c._req("/view?" + q, timeout=120)
                path = os.path.join(out_dir, key + ".png")
                with open(path, "wb") as f:
                    f.write(data)
                return path, (w, h)
            if st.get("completed"):
                raise RuntimeError("완료됐지만 결과 그림이 없습니다.")
        if time.time() - t0 > timeout:
            cancel(c, pid)
            raise TimeoutError(f"{timeout}초가 지나 멈췄습니다 (건너뜀, 나중에 다시 실행하면 다시 시도).")


# ---------------------------------------------------------------- GPT 꾸러미 → 로컬용 프롬프트
LOCAL_MARK = "Local rules (Qwen):"
NAME_MAP = {"x1": "X1", "x2": "X2", "x3": "X3", "doc": "the Professor", "prof": "the Professor", "asst": "Haru",
            "haru": "Haru", "sia": "Sia", "moa": "Moa", "teacher": "the drawing teacher", "robot": "the abacus robot",
            "fly": "the fruit fly", "doctor": "the Professor", "ql_haru": "Haru", "ql_moa": "Moa", "ql_sia": "Sia",
            "ql_doctor": "the Professor", "ql_teacher": "the drawing teacher"}
TEXT_FREE = ("Every board, screen, monitor, paper, book, sign and poster is either blank or shows only a few large, "
             "plain, solid-color shapes with clean edges. Nothing anywhere looks like writing: no letters, no glyphs, "
             "no symbols resembling characters, no numbers, no scribbles, no lines of fake text.")
BOARD_OLD = "The board uses only shapes, bars, lines, icons and colors — no writing."
BOARD_NEW = "Everything on the board is large plain solid-color shapes and arrows only; the rest of the board is empty white."


def ref_label(r):
    if r.startswith("out:"):
        return f"the earlier image {r[4:]}"
    stem = os.path.splitext(os.path.basename(r))[0]
    tok = stem[4:] if stem.startswith("ref_") else stem
    for suf in ("_sheet", "_anime_base", "_base", "_front", "_face", "_full", "_bust"):
        if tok.endswith(suf):
            tok = tok[: -len(suf)]
    return NAME_MAP.get(tok.lower(), tok)


EDIT_CLEAN = ("Keep exactly the same clean smooth lineart, the same colors and the same flat clean white background "
              "as Picture 1; no paper texture, no grain, no noise, no sketchy lines.")


def edit_clean(p):
    """'Same image' 편집 줄에 바탕·선 깨끗하게 유지 줄을 붙인다 (편집 때 잡티가 생기는 것 막기)."""
    if p.startswith("Same image") and EDIT_CLEAN not in p:
        first, _, rest = p.partition("\n")
        return first + "\n" + EDIT_CLEAN + ("\n" + rest if rest else "")
    return p


def localize(j):
    """GPT용 프롬프트를 로컬 Qwen용으로 바꾼다. 이미 바꾼 프롬프트는 그대로 둔다."""
    p = edit_clean(j["prompt"])
    if LOCAL_MARK in p:
        return p
    import re
    refs = j.get("refs", [])[:MAXREF]
    lines = []
    if refs:
        mapping = " ".join(f"Picture {i + 1} is the reference for {ref_label(r)}." for i, r in enumerate(refs))
        lines.append(mapping + " Use the pictures only for each character's design (face, hair, colors, outfit); "
                     "do not copy the sheet layout, multiple views, panels, frames or any writing from them. "
                     "Draw each character once, in a new image.")
    low = p.lower()
    if re.search(r"close-up|bust|chest up|head and shoulders|portrait", low) and "full body" not in low.split("\n")[0]:
        crop = "a face close-up (top of the head to the collar)" if "close-up" in low else "a bust portrait cut at the chest"
        lines.append(f"Framing is strict: {crop}. Even if a reference picture shows the full body, "
                     "this image must not show the waist, legs or feet.")
    p = p.replace(BOARD_OLD, BOARD_NEW)
    for m in re.finditer(r"(man|woman) in (his|her) (forties|fifties|sixties)", p):
        age = {"forties": 45, "fifties": 55, "sixties": 65}[m.group(3)]
        lines.append(f"The {m.group(1)} in {m.group(2)} {m.group(3)} must look clearly about {age} years old: "
                     "fine wrinkles at the eyes, mature face.")
        break
    first, _, rest = p.partition("\n")
    return first + "\n" + LOCAL_MARK + " " + " ".join(lines + [TEXT_FREE]) + ("\n" + rest if rest else "")


def warnings_for(j):
    import re
    w = []
    if len(j.get("refs", [])) > MAXREF:
        w.append(f"참고 그림 {len(j['refs'])}장 → 앞 {MAXREF}장만 씀 (GPT 권장)")
    m = re.search(r"exactly (\d+|three|four|five) characters", j["prompt"])
    if m and m.group(1) not in ("1", "2", "one", "two"):
        w.append("인물 3명 이상 → 로컬은 얼굴이 섞이기 쉬움 (GPT 권장)")
    if re.search(r"\b([4-9]|four|five|six|seven|eight|nine) (rounded |small |large )?(boxes|items|rows|cards|icons|steps|bars)", j["prompt"]):
        w.append("도형 4개 이상 지시 → 개수가 틀리기 쉬움 (3개 이하로 줄이거나 칠판을 비워 두기 권장)")
    return w


def open_package(path):
    """zip 또는 폴더를 받아 jobs.jsonl이 있는 폴더를 돌려준다. zip은 옆 폴더에 푼다."""
    import zipfile
    if os.path.isdir(path):
        base = path
    elif path.lower().endswith(".zip"):
        base = os.path.splitext(path)[0] + "_local"
        if not os.path.isdir(base):
            with zipfile.ZipFile(path) as z:
                z.extractall(base)
            print(f"압축을 풀었습니다: {base}")
    else:
        sys.exit(f"zip 파일이나 폴더가 아닙니다: {path}")
    for root, _dirs, files in os.walk(base):
        if "jobs.jsonl" in files:
            return root
    sys.exit(f"{path} 안에서 jobs.jsonl을 찾지 못했습니다.")


# ---------------------------------------------------------------- jobs.jsonl
def load_jobs(path):
    jobs = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    keys = {j["key"] for j in jobs}
    for j in jobs:
        for r in j.get("refs", []):
            if r.startswith("out:") and r[4:] not in keys:
                sys.exit(f"{j['key']}: 참고 그림 {r} 이 jobs.jsonl에 없습니다")
    order, seen, by = [], set(), {j["key"]: j for j in jobs}

    def visit(k, stack=()):
        if k in seen:
            return
        if k in stack:
            sys.exit("참고 그림이 서로 물려 있습니다: " + " → ".join(stack + (k,)))
        for r in by[k].get("refs", []):
            if r.startswith("out:"):
                visit(r[4:], stack + (k,))
        seen.add(k)
        order.append(by[k])

    for j in jobs:
        visit(j["key"])
    return order


def main():
    ap = argparse.ArgumentParser(description="로컬 Qwen(2511 또는 2.1)으로 그림 만들기")
    ap.add_argument("--engine", choices=["2511", "2.1"], default="2.1", help="2.1(기본, 포트 8189) · 2511(상업용일 때만 --engine 2511, 포트 8188)")
    ap.add_argument("--keep-ref-size", action="store_true", help="2.1: 출력 크기를 첫 참고 그림에 맞춤 (편집용)")
    ap.add_argument("package", nargs="?", help="GPT 작업 꾸러미 zip 또는 그 폴더 (그대로 넣으면 됨)")
    ap.add_argument("--text", help="한 장 바로 만들기: 프롬프트(영어 권장)")
    ap.add_argument("--ref", action="append", default=[], help="한 장 모드의 참고 그림 (최대 3번)")
    ap.add_argument("--name", default="", help="한 장 모드의 파일 이름 (기본: quick_시각)")
    ap.add_argument("--size", default="1536x1024", help="1536x1024(가로) · 1024x1536(세로) · 1024x1024")
    ap.add_argument("--jobs", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--all", action="store_true", help="engine 필드와 상관없이 모든 줄을 만든다")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--variants", type=int, default=1, help="그림마다 몇 장씩 뽑을지 (2 이상이면 키__v2, 키__v3 …로 저장해 고르기)")
    ap.add_argument("--seed", type=int, default=-1, help="-1이면 매번 무작위")
    ap.add_argument("--quality", choices=["fast", "high", "max"], default="high", help="2511: fast 4·high 8·max 30단계 / 2.1: fast 12·high 25·max 40단계")
    ap.add_argument("--upscale", type=float, default=None, help="결과를 몇 배로 키울지 (0이면 끔. 기본 2511=2, 2.1=0)")
    ap.add_argument("--steps", type=int, default=0, help="0이면 화질 단계에 맞춤")
    ap.add_argument("--cfg", type=float, default=0, help="0이면 화질 단계에 맞춤")
    ap.add_argument("--timeout", type=int, default=1200, help="한 장 최대 대기 초 (넘으면 ComfyUI에서 멈추고 다음 장으로)")
    ap.add_argument("--server", default="", help="기본: 2511은 http://127.0.0.1:8188, 2.1은 http://127.0.0.1:8189")
    a = ap.parse_args()
    global LORA, UPSCALE, UPSCALE_MODEL, ENGINE, MAXREF, KEEP_REF_SIZE
    ENGINE = a.engine
    if ENGINE == "2.1":
        LORA, qs, qc = None, QUALITY21[a.quality], 1.0
        MAXREF, KEEP_REF_SIZE = 10, a.keep_ref_size
        a.server = a.server or "http://127.0.0.1:8189"
        if a.upscale is None:
            a.upscale = 0
    else:
        LORA, qs, qc = QUALITY[a.quality]
        a.server = a.server or "http://127.0.0.1:8188"
        if a.upscale is None:
            a.upscale = 2.0
    a.steps = a.steps or qs
    a.cfg = a.cfg or qc
    UPSCALE = a.upscale
    if UPSCALE <= 1:
        UPSCALE_MODEL = None
    print(f"엔진: {ENGINE} ({a.server}) · 화질: {a.quality} (단계 {a.steps}, cfg {a.cfg}, LoRA {LORA or '없음'}) · 키우기 {UPSCALE if UPSCALE_MODEL else '끔'}")

    base = HERE
    if a.package and not a.text:
        base = open_package(a.package)
        a.jobs = a.jobs or os.path.join(base, "jobs.jsonl")
    a.jobs = a.jobs or os.path.join(HERE, "jobs.jsonl")
    if a.jobs and not a.package:
        base = os.path.dirname(os.path.abspath(a.jobs))
    a.out = a.out or os.path.join(base if not a.text else HERE, "out_21" if ENGINE == "2.1" else "out")
    os.makedirs(a.out, exist_ok=True)
    c = Comfy(a.server)

    # ----- 한 장 바로 만들기
    if a.text:
        for p in a.ref:
            if not os.path.exists(p):
                sys.exit(f"참고 그림 파일이 없습니다: {p}")
        if len(a.ref) > MAXREF:
            print(f"참고 그림은 {MAXREF}장까지만 씁니다. 앞의 {MAXREF}장만 사용합니다.")
        check_server(c)
        key = a.name or time.strftime("quick_%m%d_%H%M%S")
        seed = a.seed if a.seed >= 0 else random.randint(0, 2**31 - 1)
        print(f"만드는 중: {key} (첫 장은 1분 가까이, 이후 30~40초)")
        t0 = time.time()
        try:
            path, (w, h) = run_one(c, key, a.text, a.ref, a.size, seed, a.steps, a.cfg, a.out, a.timeout)
        except Exception as e:
            sys.exit(f"실패: {e}")
        print(f"완료: {path}  ({w}x{h}, {time.time() - t0:.1f}초, seed {seed})")
        return

    # ----- jobs.jsonl 묶음
    if not os.path.exists(a.jobs):
        sys.exit(f"jobs.jsonl이 없습니다: {a.jobs}\n한 장만 만들려면 --text \"프롬프트\" 를 쓰세요.")
    jobs = load_jobs(a.jobs)
    mine = [j for j in jobs if a.all or j.get("engine", "qwen-local") == "qwen-local"]
    with open(os.path.join(base, "jobs_local.jsonl"), "w", encoding="utf-8") as f:
        for j in mine:
            j["prompt"] = localize(j)
            f.write(json.dumps(j, ensure_ascii=False) + "\n")
    warned = [(j["key"], w) for j in mine for w in warnings_for(j)]
    if warned:
        print("주의 (로컬이 약한 그림):")
        for k, w in warned:
            print(f"  {k}: {w}")
    def outkeys(j):
        return [j["key"] if v == 1 else f"{j['key']}__v{v}" for v in range(1, max(1, a.variants) + 1)]
    exists = lambda k: os.path.exists(os.path.join(a.out, k + ".png"))
    todo = [(j, k) for j in mine if j["key"].startswith(a.only) for k in outkeys(j) if not exists(k)]
    print(f"전체 {len(jobs)}장 · 로컬 담당 {len(mine)}장 · 한 장당 {max(1, a.variants)}개 · 이번에 만들 {len(todo)}개")
    if a.dry_run:
        for j, k in todo:
            refs = j.get("refs", [])
            more = f"  ※ 참고 {len(refs)}장 중 앞 {MAXREF}장만" if len(refs) > MAXREF else ""
            print(f"  {k:<26} {j.get('size', '1536x1024'):<10} 참고 {', '.join(refs) or '없음'}{more}")
        return
    check_server(c)

    logp = os.path.join(base, "log_21.csv" if ENGINE == "2.1" else "log.csv")
    new = not os.path.exists(logp)
    log = open(logp, "a", newline="", encoding="utf-8")
    wr = csv.writer(log)
    if new:
        wr.writerow(["time", "key", "status", "seconds", "tries", "model", "quality", "size", "refs", "message"])
    made = 0
    for j, okey in todo:
        if a.limit and made >= a.limit:
            print(f"--limit {a.limit}장에 닿아 멈춥니다.")
            break
        refs, missing = [], False
        for r in j.get("refs", []):
            p = os.path.join(a.out, r[4:] + ".png") if r.startswith("out:") else os.path.join(base, r)
            if not os.path.exists(p):
                print(f"  {j['key']}: 참고 그림 {r} 이 아직 없어 건너뜁니다")
                missing = True
                break
            refs.append(p)
        size = j.get("size", "1536x1024")
        if missing:
            wr.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), okey, "skipped", 0, 0, "qwen-local", "", size, ";".join(j.get("refs", [])), "missing ref"])
            log.flush()
            continue
        seed = a.seed if a.seed >= 0 else (int(j["seed"]) + (int(okey.rsplit('__v', 1)[1]) - 1 if '__v' in okey else 0) if "seed" in j else random.randint(0, 2**31 - 1))
        KEEP_REF_SIZE = ENGINE == "2.1" and (a.keep_ref_size or bool(j.get("keep_ref_size")))
        t0, tries, ok, msg = time.time(), 0, False, ""
        while tries < 2 and not ok:
            tries += 1
            try:
                keep = True if (j.get("keep_ref_size") or (refs and j.get("refs", [""])[0].startswith("out:")
                                                             and j["prompt"].startswith("Same image")
                                                             and "Change only the framing" not in j["prompt"].split("\n")[0])) else None
                run_one(c, okey, j["prompt"], refs, size, seed, a.steps, a.cfg, a.out, a.timeout, keep)
                ok, msg = True, f"seed {seed}"
            except ConnectionError:
                log.close()
                sys.exit("ComfyUI 연결이 끊겼습니다. ComfyUI 창이 켜져 있는지 확인하고 다시 실행하면 이어서 만듭니다.")
            except Exception as e:
                msg = str(e).replace("\n", " ")[:400]
                print(f"  {okey} 시도 {tries} 실패: {msg}")
                if isinstance(e, TimeoutError):
                    break
                if "out of memory" in msg.lower():
                    print("  → 그래픽 메모리 부족: 그림 크기를 줄이거나 다른 프로그램을 닫아 주세요.")
                    break
        sec = round(time.time() - t0, 1)
        wr.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), okey, "ok" if ok else "failed", sec, tries, "qwen-local" if ENGINE == "2511" else "qwen-2.1", f"{a.quality}-steps{a.steps}-x{UPSCALE if UPSCALE_MODEL else 1}", size, ";".join(j.get("refs", [])), msg])
        log.flush()
        if ok:
            made += 1
            print(f"완료: {okey} ({sec}초)")
    log.close()
    print(f"새로 만든 그림 {made}장 → {a.out}")


if __name__ == "__main__":
    main()
