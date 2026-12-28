---
name: "gpt-image-guide"
description: "GPT 지침서 — 연구실 해설 페이지 등에 필요한 그림을 GPT 이미지 API 작업 꾸러미(jobs.jsonl + gpt_images.py + 참고 그림 zip)로 요청하고, 회원님이 돌린 결과(out 폴더)를 받아 검수·WebP 변환·설명 맞춤까지 할 때 쓴다. \"GPT API로 요청\", \"GPT 지침서\", \"그림 작업 꾸러미\" 요청에 쓴다."
---

# GPT 지침서 — GPT 이미지 API로 그림 요청하기

그림은 이 작업 공간에서 직접 만들지 않는다. **작업 꾸러미를 만들어 회원님 컴퓨터에서 실행**하게 하고, 돌아온 결과를 반영한다. API 키는 대화창에 받지 않는다(환경 변수 `OPENAI_API_KEY`로만).

## 흐름
1. **요청 목록 정하기** — 페이지에 필요한 그림을 키로 나눈다(예: `ref_*` 설정 시트, `cover_*` 표지, `b<부>_<단계>_*` 본문, `m<부>_<번호>a/b` 직접 만들기, `f*` 의도적 실패).
2. **jobs.jsonl 쓰기** — 한 줄 = 그림 하나(아래 형식).
3. **꾸러미 묶기** — `python3 scripts/pack_jobs.py jobs.jsonl <참고그림폴더> <이름>_GPT작업_<N>장.zip --title "<제목>"`. 형식·참고 그림 누락을 검사하고 README를 넣는다.
4. **보내기** — zip을 SendUserFile로 보내고 실행법을 짧게 안내한다(`--dry-run` → `--limit 2` → 전체).
5. **결과 받기** — 회원님이 보낸 out.zip을 새 폴더에 풀고 `scripts/contact_sheet.py`로 모아 보며 **한 장씩 직접 본다**.
6. **반영** — `scripts/import_images.py <out> assets/img --refs assets/refs`로 WebP 변환. 요청과 다르게 나온 그림은 설명(alt·캡션)을 실제 그림에 맞추고, A·B 비교는 실제로 달라진 것(또는 달라지지 않은 것)을 그대로 적는다. 빌드·점검 후 커밋(작성자 adminmrobo만).

## jobs.jsonl 형식
```json
{"key": "b1_1_cause", "size": "1536x1024", "refs": ["out:ref_teacher_sheet", "refs/haru_anime_base.png"], "prompt": "...", "page": "01_emotion.html", "part": "1부 1단계 본문", "alt": "그림 설명(한국어)"}
```
| 필드 | 규칙 |
|---|---|
| key | 파일 이름이 된다(`out/<key>.png`). 페이지의 그림 키와 같게 |
| size | 가로 `1536x1024`, 세로 `1024x1536`, 정사각 `1024x1024`. 가로는 받은 뒤 16:9로 자른다 |
| refs | `refs/파일` = 꾸러미에 넣는 참고 그림, `out:키` = 앞에서 만든 그림. 이 연결 순서대로 스크립트가 먼저 만든다 |
| prompt | 영어. 그림 안에 글자 없음 |

## 참고 그림 연결 규칙
- **새 인물은 설정 시트부터**: `ref_<인물>_sheet`를 refs 없이(또는 기존 그림만으로) 먼저 만들고, 그 인물이 나오는 모든 그림에 `out:ref_<인물>_sheet`를 붙인다.
- **기존 인물**: 기준 전신(`*_anime_base.png`)·설정 시트를 붙인다. 인물이 셋 넘게 나오면 인물마다 한 장만(첨부는 그림당 10장 이하).
- **픽셀 표지**: 앞 편 표지 한 장을 화풍 참고로 붙인다.
- **직접 만들기 B**: `out:<A키>`를 첫 참고로 붙이고, 프롬프트 끝에 `Same image. Change only: <한 가지>. Keep the same framing.`

## 공통 수위 기준 (모든 프로젝트 공통, 2026-12-05 · 2026-12-13 완화, 2026-12-14 수영복 허용·자세 제한 해제)
**2026-12-24 개정(가장 앞선다):** 용사물·드라마·RPG 이야기를 담으므로 **15~18세 등급까지** 쓴다. 성인 인물 사이의 **스킨십·포옹·키스를 허용**하고, **노골적인 성묘사·실제 성행위·유사 성행위가 아니면 허용**한다. 노출 의상과 속옷 차림도 노골적이지 않으면 쓸 수 있고, 유두·성기 노출은 노골적인 묘사로 본다. 모든 인물은 성인으로 그리고, 학생처럼 보이는 차림이나 인물에는 성적인 연출을 겹치지 않는다. 아래의 예전 문구가 이보다 엄하면 이 줄을 따른다.

시리즈 문서에 다른 수위 표기(15세 이상, 리미터 등)가 있어도 이 기준이 앞선다. GPT·Genspark·로컬(Qwen) 요청에 모두 같은 기준을 쓴다. 전문은 fruitfly-lab-expressions `specs/CONTENT_RATING.md`.
**독자는 성인과 대학생**이다(어린이용 콘텐츠가 아님).

1. **방송 수준까지.** 어린이·청소년 전용 콘텐츠가 아니므로 성인의 자연스러운 체형과 몸에 맞는 일상복(니트·스타킹·잠옷 등)은 허용한다. 일반 방송에 나갈 수 없는 수준(알몸·성인물 수준 묘사)은 넘지 않는다. 19세 성인물은 쓰지 않는다.
2. 모든 등장인물은 **성인**(하루·시아·모아 20대 초반, 작화선생 20대 후반, 박사 성인 남성), 기준 비율 약 7두신, 얼굴도 성인으로 고정. "학생으로 오해받는다"는 농담은 글에서만 쓰고, 그림에서는 늘 성인 얼굴과 비율로 그린다. 꼬마 체형은 픽셀 스프라이트·피규어·인형 같은 표현 양식에만.
3. 알몸·속옷 노출·성인물 수준 묘사는 쓰지 않는다. 시스루 패션은 안에 불투명한 이너를 입을 때 허용하고, 노골적인 성행위나 이를 연상시키는 자세는 쓰지 않는다. 학교·교복·학교 옷은 성인이 입은 스쿨룩 디자인으로(학교 배경은 다른 배경으로, 스쿨룩에 시스루·성적 연상 자세를 겹치지 않음), 애니메이션 캐릭터 코스프레는 장르 코스튬으로 허용(특정 캐릭터의 이름·고유 디자인은 따르지 않음). 등장인물은 성인(18세 이상), 요청문 나이는 캐릭터 설정 나이(2026-12-19 개정). **자세와 카메라 구도는 제한하지 않는다**(수영하는 자세처럼 평범한 자세도 AI가 선정적이라고 잘못 판단하는 일이 있어 2026-12-14 해제). 낮은 카메라 구도(로우 앵글)도 허용하되 치마·원피스 속(속옷)은 보이지 않게 한다 — 로우 앵글에 치마·원피스면 장면 줄에 "even from this low angle nothing is visible under the skirt or dress"를 붙인다(2026-12-19). 수영장·바닷가 장면의 수영복(원피스·비키니)은 허용한다. 온천·목욕 장면은 어깨까지 허용(어깨 아래는 물·김, 평소 옷차림 문구를 빼고 "bare shoulders above the water, no clothing visible, everything below the shoulders hidden by water and steam, not sexual"로 적는다).
4. **학교·교복·학교 옷은 스쿨룩 디자인으로** 한다(연구실 의상으로 바꾸지 않는다). 스쿨룩은 성인이 입은 패션으로 그리고, 학교 건물·교실 배경은 다른 배경으로 바꾼다. 스쿨룩에는 노출 의상·시스루·성적인 것을 연상시키는 자세를 겹치지 않는다.
5. 큰 눈·둥근 볼·홍조처럼 어려 보이게 하는 장치를 쓸 때는 성인 비율과 성인 신호(가로로 긴 눈, 또렷한 콧대)를 함께 적는다.
6. 실존 인물·유명 캐릭터를 닮게 그리지 않는다. 그림 안에 글자·숫자·로고를 넣지 않는다.

모든 프롬프트 끝에 아래 기준선 블록을 그대로 붙인다(인물이 여럿이면 첫 문장의 나이만 고친다).
```
All characters are adults (women in their twenties unless stated) with adult faces and adult proportions of about 7 heads tall (horizontally longer eyes, a defined nose); never childlike.
Rated for adult readers (15-18 TV drama and fantasy RPG level): natural adult body shapes, fitted or revealing outfits, affectionate touch, embraces and kisses between adults are fine, in any pose or camera angle (low angles included, as long as nothing is visible under a skirt or dress); no explicit sexual depiction, no sex acts or simulated sex acts, no exposed nipples or genitals.
School-look fashion (pleated skirt, blazer, ribbon tie) is worn as adult fashion by grown women; no school building or classroom.
Cosplay-style costumes are fine as generic genre outfits (maid, witch, knight, magical girl, idol) without copying any specific famous character; not resembling any real person; no text, letters, numbers or logos in the image.
```

> **수영복 문구는 수영장·바닷가 장면에만 넣는다 (2026-12-15).** 기준선 둘째 줄에 'swimwear'를 늘 붙였더니, 수영과 상관없는 표정 그림 2장(Qwen-Image-2.1)에서 모델이 수영복 차림 여러 칸 시트를 그렸다. 수영장·바닷가 장면일 때만 장면 줄에 `swimwear (one-piece or bikini) is fine in this pool/beach scene`을 덧붙인다.


## 프롬프트 짜임
1. 첫 줄: `Illustration, wide 16:9.` / `Illustration, vertical 2:3.` / `Website top cover illustration, wide 16:9.`
2. 화풍 줄: 표지는 16비트 RPG 픽셀아트, 본문은 애니풍 등 시리즈 방침대로.
3. 구도 줄(Layout), 인물 줄(Character / Person n — 외형 고정값과 옷), 원리를 보여 줄 장면 한두 문장.
4. 배경 줄(흰색·밝은 바탕).
5. 마지막 줄: 위 '공통 수위 기준'의 기준선 블록 4줄을 그대로 붙인다.
- 인물 고정값은 매번 같은 문장으로(예: 하루 번 2개 + 앞머리 가운데 남색 줄, 모아 흰 프릴 머리띠 + **왼쪽** 귀 위 흰 리본).
- 한 그림에 바꿀 것은 하나. 나이·처짐처럼 약하게 나오기 쉬운 변화는 숫자(나이)와 보이는 결과(처진 눈 밑, 드러난 광대)를 함께 세게 적는다.

## 스크립트 (scripts/)
| 파일 | 하는 일 |
|---|---|
| `gpt_images.py` | 회원님 컴퓨터에서 실행. 참고 그림이 있으면 images.edit, 없으면 images.generate(moderation=low). 기본 모델 `gpt-image-2.5-sunburst`, 없으면 `gpt-image-2.5-flare` → `gpt-image-2`로 자동 전환. 이미 만든 그림은 건너뜀, `--dry-run`·`--limit`·`--only`·`--quality`, `log.csv` 기록 |
| `pack_jobs.py` | jobs.jsonl 검사 + zip 묶기 + README |
| `contact_sheet.py` | 받은 그림을 이름표와 함께 한 장에 모아 검수 |
| `import_images.py` | PNG → WebP(가로 16:9 1200×675, 표지 1600×900, 세로 600×900), 설정 시트 보관 |

- 모델 이름은 바뀐다. 실행 오류에 "does not exist"가 나오면 최신 모델 이름을 웹에서 확인해 `FALLBACK`과 `--model` 기본값을 고친다.
- 조직 인증 오류가 나오면 회원님께 개발자 콘솔의 조직 인증을 안내한다.

## 검수할 때 볼 것
- 인물 고정값(머리색·장식·안경), 성인으로 보이는지, 그림 속 글자 유무.
- 공통 수위 기준에 걸리는지 — 특히 학교 옷처럼 보이는 차림(체크 나비넥타이 + 주름치마 + 흰 양말 등)은 참고 그림의 의상이 따라와 생기기 쉽다. 스쿨룩을 요청하지 않았는데 나왔거나, 학생처럼 보이거나, 스쿨룩에 노출·성적 연출이 겹쳤으면 걸린 것으로 본다. 걸리면 설명에 그대로 적고, 다시 만들 때 의상 줄을 앞에 세게 적거나 얼굴 중심 참고 그림을 쓴다.
- 요청한 차이가 실제로 보이는지(약하면 "차이가 작다"고 적는다).
- 의도적 실패 그림이 재현되지 않았으면 그림은 그대로 두고 "결과는 매번 다르다" 사례로 적는다.
- 그림이 없는 자리는 페이지에서 '그림 준비 중'으로 두고, 페이지는 그림 없이도 완성 상태로 둔다.
- 다시 만들 그림만 골라 jobs.jsonl을 새로 써서 같은 방법으로 보낸다.