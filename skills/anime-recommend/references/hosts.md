# 앱별로 컴포넌트를 띄우는 법

`scripts/cards.py`는 기본으로 HTML 조각을, `--page`를 붙이면 완성된 HTML 문서를 만든다. 포스터는 파일 안에 들어 있어(data URI) 외부 이미지를 막는 화면에서도 보인다. 컴포넌트 하나는 1MB를 넘지 않는다(포스터 3장 기준 약 0.5MB). 색은 앱 테마 변수(`--background`, `--foreground`, `--muted-foreground`, `--border`, `--primary`)를 따르고, 없으면 어두운 기본색을 쓴다.

| 앱 | 띄우는 법 | 확인 |
|---|---|---|
| ChatGPT 앱 · Codex 앱 · dots | `visualize` 스킬이 있으면 조각을 파일로 쓰고, 답변의 그 자리에 한 줄 `visualize{"path":"<절대 경로>.html"}`을 넣는다. 조각은 1MB 이하, 외부 요청 금지. | Codex CLI가 이 방식으로 세 단계를 냄 (앱 렌더링은 미확인) |
| T3 Code | `--page`로 만든 파일을 `html_render`(먼저 `html_preview`)에 넘긴다. 조각은 받지 않는다. | 세 단계 렌더링, 밝은·어두운 테마 확인 |
| 터미널 (Claude Code, Antigravity CLI, omp) | 컴포넌트를 띄울 수 없다. 글 카드만 쓴다. | 세 단계 모두 글 카드로 확인 |
| Codex CLI (터미널) | `visualize` 플러그인이 있으면 컴포넌트를 고르지만 터미널에는 `visualize{...}` 줄이 그대로 찍힌다. 터미널에서는 글 카드를 쓴다. | 확인 |
| Claude (웹·앱) | 인라인 시각화나 아티팩트로 `--page` 문서를 띄운다. | 미확인 |
| Muse | 저장소를 clone해 `~/workspace/custom-skills/anime-recommend`에 두면 스킬로 잡힌다. `--page` 결과를 채팅 안에 띄울 수 있다. 작업 공간에서 AniList는 Cloudflare 403으로 막히므로 `probe` 결과대로 Kitsu를 쓴다. | 스킬 인식·컴포넌트 표시·AniList 403 확인 |
| Pickle | 스킬 기능이 없다. 글 카드를 붙여 넣어 쓴다. | 앱 문구 기준 |

띄울 수 있는지 모르겠으면 글 카드로 보낸다. 컴포넌트를 띄웠으면 같은 내용을 글로 반복하지 않는다.
