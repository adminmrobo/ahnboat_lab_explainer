---
name: qwen-local-guide
description: 로컬 지침서 — 연구실 그림을 회원님 서버(RTX 5060 Ti, ComfyUI)에서 무료로 만들 때 쓴다. 기본 엔진 Qwen-Image-2.1(--engine 2.1, 포트 8189), 상업용은 Qwen-Image-Edit-2511. 로컬 작업 꾸러미 만들기, GPT 꾸러미 zip을 로컬로 돌리기, 결과 검수·WebP 변환까지. "로컬로", "Qwen으로", "로컬 지침서" 요청에 쓴다.
---

# 로컬 지침서 — Qwen-Image-2.1·Qwen-Image-Edit-2511(로컬)로 그림 만들기

GPT 지침서(gpt-image-guide)와 같은 흐름이다. 차이는 세 가지다. 실행 파일이 `qwen_local.py`이고, 비용이 없으며, 로컬 모델의 약점(그림 속 글자 찌꺼기, 개수 지시, 나이 표현, 설정 시트 베끼기)을 프롬프트 단계에서 막는다.

## 회원님 실행 환경 (고정)
- 서버: Windows, RTX 5060 Ti 16GB, **Anaconda Prompt(cmd)** — PowerShell 명령을 쓰지 않는다. 드라이브를 옮길 때는 `cd /d`를 쓴다.
- conda 환경 `D:\users\mrobo\comfyui`, ComfyUI `I:\AI\ComfyUI`, 작업 폴더 `I:\AI\qwen`
- 모델: `qwen-image-edit-2511-Q4_K_M.gguf`(unet), `qwen_2.5_vl_7b_fp8_scaled.safetensors`(text_encoders), `qwen_image_vae.safetensors`(vae), LoRA 두 개 `Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors`·`…-4steps-…`(loras), 업스케일 `4x-AnimeSharp.safetensors`(upscale_models). 모두 설치 확인(2026-12-13).
- **기본 화질 = high**: 8steps LoRA, 8단계, cfg 1.0, 4x-AnimeSharp로 키워 2배 크기로 저장(세로 832×1216 → 1664×2432). 장당 약 95초. `--quality fast`(4단계, 30~50초, 키우기는 `--upscale 0`으로 끔)는 시험용, `--quality max`(LoRA 없이 30단계, 5분 이상)는 꼭 필요할 때만.
- 창 두 개를 쓴다. **창마다 첫 줄은 `conda activate D:\users\mrobo\comfyui`**.
  1. ComfyUI 창: `cd /d I:\AI\ComfyUI` → `python main.py --listen 127.0.0.1 --port 8188`. `To see the GUI go to…`가 나오면 준비 끝, 창은 닫지 않는다. 로그인 자동 실행(`I:\AI\start_comfyui.bat` + 작업 스케줄러)을 등록했으면 이미 켜져 있을 수 있으니, 두 번 켜지 않는다(포트 8188 겹침).
  2. 작업 창: 꾸러미 폴더로 `cd /d` → `python qwen_local.py …`. Qwen을 따로 켜는 서버는 없다. ComfyUI가 모델을 돌리고, 첫 장에서 모델을 올리느라 1~2분 더 걸린다.
- 모델 파일을 새로 넣었으면 ComfyUI를 껐다 켜야 보인다. 노드 화면은 쓰지 않는다.
- 설치 매뉴얼: Claude Docs "Qwen 로컬 이미지 생성 설치 매뉴얼" 윈도우판 탭.

## 엔진 고르기 — 2.1이 기본 (2026-12-14)
- 비교 시험 6장(cmp6: 하루 전신·바스트·화남·잠듦, X1 실루엣, 하루+박사 두 명)에서 **2.1이 2511보다 월등히 낫다**(회원님 판정): 고정값(번 2개·가운데 남색 줄·신발), 손, 두 사람 장면, 빈 칠판 지시를 모두 지켰다.
- **`qwen_local.py`의 기본 엔진은 2.1**(2026-12-14부터, `--engine`을 안 붙이면 2.1). 연구실 해설 그림은 그대로 실행. 유료 강의·회사·상표용 그림만 **`--engine 2511`**(Apache 2.0)을 붙인다. 2.1은 Qwen Research License("연구 또는 평가 목적에 한함", 생성물 공개는 명시 없음)라 상업 용도에 쓰지 않는다.
- 2.1 환경: ComfyUI `I:\AI\ComfyUI_21`, conda `D:\users\mrobo\comfyui21`, 포트 8189. 모델 `qwen_image_2.1_int8_convrot`(diffusion_models), `qwen3vl_8b_int8_convrot`(text_encoders, 메모리 부족이면 w4a8), `qwen_image_2.1_vae_bf16`(vae). 매뉴얼 '2.1 나란히 설치' 탭.
- 창 1: `conda activate D:\users\mrobo\comfyui21` → `cd /d I:\AI\ComfyUI_21` → `python main.py --listen 127.0.0.1 --port 8189`. 창 2: `python qwen_local.py <꾸러미>`(기본 2.1, 서버 주소 자동). 16GB라 **두 서버에서 동시에 그림을 만들지 않는다**.
- 2.1 설정: 화질 fast 12·high 25(기본)·max 40단계, cfg 1, euler/simple, 키우기 기본 끔(2K까지 바로 그림), 참고 그림 **최대 10장**(첫 장이 바탕), 크기는 32의 배수. 결과 `out_21`·`log_21.csv`(2511의 out과 섞이지 않음).
- **편집(표정 바꾸기 등)은 `--keep-ref-size` 또는 jobs 줄에 `"keep_ref_size": true`** — 출력 크기를 바탕 그림에 맞춘다. 없이 편집하면 배경에 종이 같은 잡티가 생기고 선이 거칠어졌다(cmp6 화남·잠듦). 편집 프롬프트에 "Keep the background clean smooth pure white … no paper texture, no noise, no grain"도 넣는다.
- `--text` 한 장 모드는 로컬 규칙(글자 막기)이 붙지 않는다. 시험용으로만 쓰고, 본 그림은 꾸러미로.
- 서버에 새 qwen_local.py를 넣을 때는 이 저장소의 **커밋 번호 주소**로 curl(main 주소는 캐시로 옛 판이 올 수 있음): `curl -L -o I:\AI\qwen\qwen_local.py https://raw.githubusercontent.com/adminmrobo/ahnboat_lab_explainer/<커밋>/skills/qwen-local-guide/scripts/qwen_local.py`

## 어떤 그림을 로컬로, 어떤 그림을 GPT로
(아래 표는 2511 기준. 2.1은 참고 그림 10장까지 받으므로 인물 3명 이상·참고 그림 4장 이상 장면도 먼저 2.1로 시험하고, 안 되면 GPT로.)
| 로컬(qwen-local) | GPT |
|---|---|
| 인물 1~2명 본문 장면, 쉬어 가는 그림, 직접 만들기 A/B, 의도적 실패 | 16비트 픽셀 표지(픽셀 크기가 고르지 않게 나옴) |
| 참고 그림 3장 이하 | 인물 3명 이상 장면, 참고 그림 4장 이상 |
| 칠판·화면이 비었거나 큰 도형 3개 이하 | 도형 개수·배치가 정확해야 하는 칠판·도표 |

한 꾸러미에 섞을 때는 줄마다 `"engine": "qwen-local"` 또는 `"engine": "gpt"`를 붙인다. `qwen_local.py`는 engine이 없거나 qwen-local인 줄만 만든다.

## 흐름
1. **요청 목록 정하기** — GPT 지침서와 같은 키 규칙(`ref_*`, `cover_*`, `b<부>_<단계>_*`, `m<부>_<번호>a/b`, `f*`, `il_*`).
2. **jobs.jsonl 쓰기** — 형식은 GPT 지침서와 같다(key, size, refs, prompt, page, part, alt). 아래 '로컬 프롬프트 규칙'을 지킨다.
3. **꾸러미 묶기** — `python3 scripts/pack_jobs.py jobs.jsonl <참고그림폴더> <이름>_로컬작업_<N>장.zip --title "<제목>"`. 프롬프트에 로컬 규칙 줄이 자동으로 붙고, 로컬이 약한 그림은 '주의'로 알려 준다. 주의가 나온 줄은 고치거나 GPT로 돌린다.
4. **보내기** — zip을 SendUserFile로 보내고, 실행법은 cmd 기준으로 짧게 안내한다. 순서: 가상환경 켜기 → ComfyUI 켜기 → `--dry-run` → `--limit 6 --variants 3`(첫 두 장의 후보 3개씩) → 전체 `--variants 3`. `--limit`은 장수가 아니라 **만든 파일 수**로 센다.
5. **결과 받기** — out.zip을 새 폴더에 풀고 `scripts/contact_sheet.py`로 모아 본 뒤, 한 장씩 직접 본다.
6. **반영** — `scripts/import_images.py <out> assets/img --refs assets/refs`. `__v2` 같은 후보 가운데 고른 것은 원래 키 이름으로 바꾼 뒤 변환한다. 설명(alt·캡션)은 실제 그림에 맞춘다. 커밋 작성자는 adminmrobo만.

### GPT 꾸러미를 받은 그대로 로컬로
회원님이 GPT 꾸러미 zip을 가지고 있으면 새로 묶을 필요가 없다.
```bat
cd /d I:\AI\qwen
python qwen_local.py ulsan_lab_gpt_redo_5.zip --dry-run
python qwen_local.py ulsan_lab_gpt_redo_5.zip --limit 2
python qwen_local.py ulsan_lab_gpt_redo_5.zip
```
zip 옆에 `<이름>_local` 폴더가 생긴다. 프롬프트는 실행할 때 로컬용으로 바뀌고(`jobs_local.jsonl`에 남음), 결과는 그 폴더의 `out`과 `log.csv`에 쌓인다.

### 한 장 바로 만들기
`python qwen_local.py --text "프롬프트" --ref haru_anime_base.png --name test2` (참고 그림 최대 3장, `--size 1024x1536` 세로)

## 본문 그림 화질 — 키우기 끄기, 표정 고치기는 max (2026-12-14)
- 사이트 본문 그림(600×900으로 보여 줌)은 **`--upscale 0`**. 4x-AnimeSharp는 선을 굵고 딱딱하게 만들고, 키운 그림을 다시 고치면 거칠어짐이 쌓인다(조잡해 보임). 키우기는 참고 그림 시트에만.
- **표정만 바꾸는 편집(2단계)은 `--quality max`**(LoRA 없이 30단계, cfg 2.5, 네거티브 프롬프트). high(8단계, cfg 1.0)는 네거티브가 듣지 않아 "기호 금지"를 어기고 땀방울을 붙였고, max는 지켰다. 장당 5분 이상이라 124장이면 밤새 돌린다.
- 참고 그림의 표정을 모델이 따라간다: 웃는 바스트를 참고로 붙이면 화남·잠듦·섬뜩함도 웃는 얼굴로 나온다. 1단계(인물·옷·구도) → 2단계("Same image. Change only the facial expression…", 기호는 주제일 때만 지정)로 나눈다.

## 참고 그림 — 로컬 전용 시트만 쓴다 (2026-12-13)
- 연구실 식구의 참고 그림은 `adminmrobo/fruitfly-lab-expressions`의 **`refs/qwen_local/`**(로컬 전용 참고 그림: 인물마다 전신·바스트·얼굴)를 쓴다. 그림이 아직 없으면 같은 폴더의 `_src/` 조각(애니풍 설정 시트 SH2·SH1·작화선생 시트에서 자른 정면 전신과 큰 얼굴)을 쓴다.
- 실루엣 인물(X1·X2·X3)은 원본이 픽셀 꼬마 시트뿐이라, 붙이면 픽셀 꼬마로 나온다(2026-12-14 확인). **참고 그림 없이 글로만** 만들거나 `refs/qwen_local/x1~x3/`의 완성 그림을 쓴다.
- 쓰지 않는 것: **픽셀 시트**(계단 테두리가 따라옴), **꼬마(치비) 시트**(박사가 꼬마로 나옴), 여러 방향 모습·색 견본·테두리가 있는 설정 시트(베낌), **평소와 다른 옷을 입은 카드·의상 그림**(그 옷이 따라옴. 예: 보라 원피스 하루).
- 의상 고정값: 하루 = 라벤더 후드티(모자·흰 끈) 위에 흰 가운 + 걷은 청바지 + 라벤더 운동화 / 모아 = 흰 프릴 머리띠·왼쪽 귀 리본·체크 리본·카멜 카디건·흰 앞치마 / 시아 = 메이드복 + 긴 흰 앞치마, 머리 장식 없음 / 박사 = 흰 가운·검은 조끼·넥타이, 35~45세 성인 남성 / 작화선생 = 남색 단발, 왼쪽 귀 연필, 소매 걷은 회색 셔츠.

## 구도 — 바스트·얼굴 그림
- 전신 참고 그림을 붙여 바스트·얼굴을 **처음부터** 만들면, 참고 순서를 바꾸고 구도 줄을 넣어도 **전신이 나온다**(2026-12-13 두 번 확인). 세로 캔버스도 전신을 부른다.
- 그래서 바스트·얼굴은 **같은 인물의 전신 그림을 먼저 만들고, 그것 한 장만(`"refs": ["out:<전신 키>"]`) 붙여 구도만 바꾼다.** 크기는 `1024x1024`. 첫 줄은 `Same image of X, same character, same outfit, same anime style. Change only the framing: Zoom in to a bust portrait (top of the head to the middle of the chest)` 꼴, 둘째 줄에 `The waist, hands, legs and shoes are NOT visible.`
- 전신 후보 중 다른 것을 골랐으면 그 파일을 원래 키 이름으로 바꾼 뒤 바스트·얼굴을 만든다.
- `localize()`는 구도 낱말을 보면 "허리·다리·발 그리지 말 것" 줄을 덧붙인다(보조 장치).

## 로컬 프롬프트 규칙
`localize()`(qwen_local.py)가 1·3·5번 일부를 자동으로 붙인다. 프롬프트를 쓸 때는 나머지를 직접 지킨다.

1. **참고 그림 번호 붙이기** — 첫 줄 다음에 `Picture 1 is the reference for X3. Picture 2 is the reference for Haru.`처럼 순서대로 밝힌다. 그리고 "디자인만 쓰고, 시트 배치·여러 방향 모습·글자는 따라 그리지 말 것"을 적는다. 로컬은 설정 시트를 통째로 베끼기 쉽다.
2. **참고 그림은 3장까지, 인물은 2명까지** — 넘치면 GPT로 보낸다.
3. **글자 막기 (가장 중요)**
   - "no writing"만 쓰면 부족하다. 무엇이 보여야 하는지를 긍정형으로 적는다. 예: `Everything on the board is large plain solid-color shapes and arrows only; the rest of the board is empty white.`
   - 글자를 부르는 말을 피한다: text, label, title, caption, chart, table, checklist, document, report, poster, sign, book cover, newspaper, menu, UI, code, formula. 꼭 필요하면 `a blank clipboard`, `a book with a plain cover`, `a monitor showing a soft blue glow`처럼 비어 있는 모습으로 쓴다.
   - 벽 포스터·게시물은 `abstract color blocks`로 쓰거나 아예 넣지 않는다.
   - 칠판 내용이 해설에 중요하면 **그림의 칠판은 비워 두고**(`a blank whiteboard`), 내용은 페이지에서 SVG·HTML로 겹쳐 그린다. 로컬에서 가장 확실한 방법이다.
4. **개수는 3개 이하로** — `exactly three rounded boxes`처럼 숫자를 단어로 적는다. 4개 이상이면 개수가 틀리기 쉬우므로 줄이거나 칠판을 비워 둔다.
5. **나이는 숫자와 보이는 결과로** — 박사처럼 나이가 있는 인물은 `an adult man between 35 and 45 years old with a mature face`(박사 나이 35~45세). 20대 인물은 공통 수위 기준의 성인 신호를 그대로 쓴다.
6. **짧고 앞쪽에** — 중요한 지시(인물 수, 참고 그림 번호, 글자 막기)는 앞 다섯 줄 안에 둔다.
7. **한 그림에 바꿀 것은 하나** — 직접 만들기 B는 `out:<A키>`를 첫 참고로 붙이고 `Same image. Change only: <한 가지>. Keep the same framing.`

## 공통 수위 기준
**2026-12-24 개정(가장 앞선다):** 용사물·드라마·RPG 이야기를 담으므로 **15~18세 등급까지** 쓴다. 성인 인물 사이의 **스킨십·포옹·키스를 허용**하고, **노골적인 성묘사·실제 성행위·유사 성행위가 아니면 허용**한다. 노출 의상과 속옷 차림도 노골적이지 않으면 쓸 수 있고, 유두·성기 노출은 노골적인 묘사로 본다. 모든 인물은 성인으로 그리고, 학생처럼 보이는 차림이나 인물에는 성적인 연출을 겹치지 않는다. 아래의 예전 문구가 이보다 엄하면 이 줄을 따른다.

아래 기준선 블록 4줄을 쓴다(GPT 지침서의 옛 4줄보다 이것이 앞선다)(전문: fruitfly-lab-expressions `specs/CONTENT_RATING.md`). **독자는 성인과 대학생**(어린이용 콘텐츠가 아님, 2026-12-14 회원님 확인). **방송 수준까지**(2026-12-13 완화, 2026-12-14 수영복 추가): 완전한 성인물은 안 되지만 그 선을 넘지 않는 노출은 허용한다. 수영장·바닷가 장면의 **수영복(원피스·비키니)** 허용. 그리고 성인의 자연스러운 체형과 몸에 맞는 일상복(니트·스타킹·잠옷)은 허용하고, 알몸·속옷 노출·성인물 수준 묘사는 쓰지 않는다. 시스루 패션은 안에 불투명한 이너를 입을 때 허용하고, 노골적인 성행위나 이를 연상시키는 자세는 쓰지 않는다. 학교·교복·학교 옷은 성인이 입은 스쿨룩 디자인으로(학교 배경은 다른 배경으로, 스쿨룩에 시스루·성적 연상 자세를 겹치지 않음), 애니메이션 캐릭터 코스프레는 장르 코스튬으로 허용(특정 캐릭터의 이름·고유 디자인은 따르지 않음). 등장인물은 성인(18세 이상), 요청문 나이는 캐릭터 설정 나이(2026-12-19 개정). 자세와 카메라 구도는 제한하지 않는다(수영 자세 등을 AI가 선정적이라고 잘못 판단해 2026-12-14 해제). 낮은 카메라 구도(로우 앵글)도 허용하되 치마·원피스 속(속옷)은 보이지 않게 한다 — 로우 앵글에 치마·원피스면 카메라 줄에 "even from this low angle nothing is visible under the skirt or dress"를 붙인다(2026-12-19). 얼굴과 비율은 언제나 성인으로 고정한다. 온천·목욕 장면은 어깨까지 허용하고, 그때는 인물 설명의 평소 옷차림 문구를 빼고 "bare shoulders above the water, no clothing visible, everything below the shoulders hidden by water and steam, not sexual"로 적는다(옷 입고 탕에 들어가는 그림 방지). 로컬 모델에는 검열 필터가 없으므로 이 기준을 지키는 책임은 프롬프트와 검수에 있다. 모든 프롬프트 끝에 붙인다.
```
All characters are adults (women in their twenties unless stated) with adult faces and adult proportions of about 7 heads tall (horizontally longer eyes, a defined nose); never childlike.
Rated for adult readers (15-18 TV drama and fantasy RPG level): natural adult body shapes, fitted or revealing outfits, affectionate touch, embraces and kisses between adults are fine, in any pose or camera angle (low angles included, as long as nothing is visible under a skirt or dress); no explicit sexual depiction, no sex acts or simulated sex acts, no exposed nipples or genitals.
School-look fashion (pleated skirt, blazer, ribbon tie) is worn as adult fashion by grown women; no school building or classroom.
Cosplay-style costumes are fine as generic genre outfits (maid, witch, knight, magical girl, idol) without copying any specific famous character; not resembling any real person; no text, letters, numbers or logos in the image.
```

> **수영복 문구는 수영장·바닷가 장면에만 넣는다 (2026-12-15).** 기준선 둘째 줄에 'swimwear'를 늘 붙였더니, 수영과 상관없는 표정 그림 2장(Qwen-Image-2.1)에서 모델이 수영복 차림 여러 칸 시트를 그렸다. 수영장·바닷가 장면일 때만 장면 줄에 `swimwear (one-piece or bikini) is fine in this pool/beach scene`을 덧붙인다.


## 후보 여러 장 뽑기
로컬은 비용이 없으므로, 기본으로 `--variants 3`을 쓰고 후보 3장(키, 키__v2, 키__v3)을 뽑아 고르는 것을 기본으로 권한다. 한 장만 다시 뽑을 때는 out에서 그 파일만 지우고 다시 실행한다.

## 검수할 때 볼 것
- **글자 찌꺼기**: 칠판·종이·화면·책에 글자처럼 생긴 기호, 번진 자국이 있는지. 있으면 후보 가운데 깨끗한 것을 고르거나, 칠판을 비우는 프롬프트로 다시 뽑는다.
- **개수**: 상자·줄·아이콘 수가 요청과 같은지. 다르면 설명(alt)을 실제 그림에 맞추거나 다시 뽑는다.
- **나이**: 박사가 40대로 보이는지, 20대 인물이 성인으로 보이는지.
- **시트 베끼기**: 여러 방향 모습이 한 그림에 나오거나, 같은 인물이 두 번 나오는지.
- **인물 고정값**: 머리색·장식·안경, 실루엣 인물(X1·X3)은 실루엣 유지.
- **공통 수위 기준**: 학교 옷처럼 보이는 차림, 특정 신체 부위 강조.
- 두 번 다시 뽑아도 안 되는 그림은 GPT 줄로 옮긴다.

## 스크립트 (scripts/)
| 파일 | 하는 일 |
|---|---|
| `qwen_local.py` | 회원님 서버에서 실행. `--engine 2.1|2511`(기본 2.1: 포트 8189, out_21, `--keep-ref-size`·jobs `keep_ref_size`). GPT 꾸러미 zip·폴더·jobs.jsonl·`--text` 한 장을 모두 받는다. ComfyUI API로 요청하고, 준비 상태(노드·모델·LoRA·업스케일 파일)를 먼저 검사한다. 로컬 규칙·구도 줄 자동 적용, `--quality fast·high·max`(기본 high)·`--upscale 2`(0이면 끔)·`--dry-run`·`--limit`(파일 수)·`--only`(키 앞부분)·`--variants`·`--size`, `log.csv` 기록. 추가 설치 없음(파이썬 표준 라이브러리만) |
| `pack_jobs.py` | jobs.jsonl 검사 + 로컬 규칙 적용 + 주의 출력 + zip(qwen_jobs/) 묶기 |
| `contact_sheet.py` | 받은 그림을 이름표와 함께 한 장에 모아 검수 |
| `import_images.py` | PNG → WebP(가로 1200×675, 표지 1600×900, 세로 600×900), 설정 시트 보관 |

## 회원님 화면에서 자주 나는 오류
| 화면 | 원인 | 안내 |
|---|---|---|
| `ComfyUI에 연결할 수 없습니다` | ComfyUI 창이 꺼짐 | 첫 창에서 `python main.py` |
| `파일이 ComfyUI\models\... 에 없습니다` | 모델 파일 누락 | 매뉴얼 3단계, 받은 뒤 ComfyUI 재시작 |
| `The safetensors header is too large` / `corrupt` | 받다가 깨진 파일 | `certutil -hashfile <파일> SHA256`로 Hugging Face 지문과 비교 → 다르면 지우고 `curl -L -o`로 새로 받기(이어 받기 `-C -` 쓰지 않기) |
| `out of memory` | 16GB 초과 | `--size 1024x1024`, 다른 프로그램 닫기, 그래도 나면 `--quality fast` |
| `…8steps… 파일이 ComfyUI\models\loras 에 없습니다` / `4x-AnimeSharp… upscale_models 에 없습니다` | 고화질용 파일 누락 | ComfyUI를 끄고 `curl -L -o loras\Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors https://huggingface.co/lightx2v/Qwen-Image-Edit-2511-Lightning/resolve/main/Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors`, `curl -L -o upscale_models\4x-AnimeSharp.safetensors https://huggingface.co/Kim2091/AnimeSharp/resolve/main/4x-AnimeSharp.safetensors`(models 폴더에서, upscale_models는 mkdir) → ComfyUI 다시 켜기. 크기 0.85GB·33MB |
| 오류 없이 장당 3분 넘게 걸림 | 그래픽 메모리가 넘쳐 시스템 메모리를 빌려 씀 | NVIDIA 제어판 Prefer No Sysmem Fallback 확인, `--quality fast`로 비교 |
| 바스트·얼굴을 요청했는데 전신이 나옴 | 전신 참고로 처음부터 만듦, 세로 캔버스 | 전신을 먼저 만들고 `out:` 한 장으로 구도만 바꿈, 1024×1024(위 '구도') |
| `'New-Item'은(는) ... 명령이 아닙니다` | PowerShell 명령을 cmd에 입력 | cmd 명령으로 안내 |
| `File "<string>", line 1` | 두 명령이 한 줄로 붙음 | 한 줄씩 실행 |
