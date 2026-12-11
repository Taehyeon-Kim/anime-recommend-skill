# anime-recommend-skill

좋아한 작품에서 출발해 애니를 추천하는 에이전트 스킬입니다. 세 단계로만 진행하고, 단계마다 채팅 안에 컴포넌트 하나를 띄웁니다. 컴포넌트를 못 띄우는 곳(터미널 등)에서는 같은 내용을 글 카드로 보냅니다.

```text
① 취향   한 줄로 답하는 취향 카드 (좋아한 작품 / 기분 / 분량)
② 방향   취향 해석 한 줄 + 방향 A·B·C (C는 늘 "익숙한 감정, 낯선 장르")
③ 추천   방향별 포스터 카드 A1…C2, "A1 봤음 · B2 별로 · A3 더"로 피드백
```

작품 정보(포스터, 평점, 화수, 볼 곳)는 [AniList](https://anilist.co) 공개 API에서 받고, AniList가 막힌 환경에서는 [Kitsu](https://kitsu.io) API를 씁니다. 로컬 경로나 API 키가 없어서 코딩 에이전트와 클라우드 앱(ChatGPT dots, Muse)에서 똑같이 쓸 수 있습니다.

<img src="docs/preview.png" width="460" alt="① 취향, ② 방향, ③ 추천 컴포넌트 예시">

## 구성

```text
skills/anime-recommend/
├── SKILL.md               # 3단계 흐름, 거르는 기준, 단계별 글 카드, 취향 기록
├── scripts/cards.py       # 단계별 컴포넌트 생성 (AniList id → 포스터 포함 HTML, 표준 라이브러리만)
└── references/
    ├── anilist.md         # AniList GraphQL 질의문
    ├── kitsu.md           # AniList가 막혔을 때 쓰는 Kitsu 질의
    └── hosts.md           # 앱별로 컴포넌트를 띄우는 법과 확인 결과
```

## 설치

| 쓰는 곳 | 방법 |
|---|---|
| Claude Code | `ln -s "$PWD/skills/anime-recommend" ~/.claude/skills/anime-recommend` |
| Codex | `ln -s "$PWD/skills/anime-recommend" ~/.codex/skills/anime-recommend` |
| Antigravity | 링크가 아니라 **복사**해야 읽는다. `cp -R skills/anime-recommend <프로젝트>/.agents/skills/` |
| T3 Code | 쓰는 공급자(Claude, Codex)의 스킬 폴더를 그대로 쓴다 |
| ChatGPT (dots) | `cd skills/anime-recommend && zip -r ../../anime-recommend.zip .` 후 "Upload a skill"에 올리고 dot의 Skills에 붙인다 |
| Muse | 저장소 주소를 주고 clone해서 `~/workspace/custom-skills/anime-recommend`에 설치해 달라고 요청한다 |

## 앱별 확인 결과

같은 대화(`애니 추천해줘` → `프리렌, 바이올렛 에버가든 / D / 2` → `전부`)로 확인했다. 자세한 내용은 [references/hosts.md](skills/anime-recommend/references/hosts.md).

| 앱 | 결과 |
|---|---|
| Claude Code | 세 단계 모두 형식대로, 글 카드 9편, 취향 기록 생성 |
| Codex | 세 단계 모두 `visualize` 컴포넌트로 생성 (터미널에는 참조 줄이 그대로 보임) |
| Antigravity | 복사 설치 후 세 단계 모두 형식대로, 글 카드 9편, 취향 기록 생성. 링크 설치는 스킬을 못 찾음 |
| T3 Code | 세 단계 컴포넌트를 채팅 안에 렌더링, 밝은·어두운 테마 확인 |
| Muse | 스킬 인식, 취향 컴포넌트를 채팅 안에 표시. 작업 공간에서 AniList가 403으로 막혀 Kitsu로 대체 |
| ChatGPT · dots · Pickle | 아직 확인 전 |

## 반복해서 쓰기

파일을 쓸 수 있는 에이전트는 `anime-taste.md`에 좋아한 작품, 별로였던 작품, 본 작품, 최근 추천을 기록하고 다음 추천 때 먼저 읽습니다. "봤어", "별로였어"라고 말하면 기록이 갱신됩니다.

## 한계

- 볼 곳은 AniList에 등록된 스트리밍 링크 기준입니다. 국내 서비스(라프텔, 티빙 등) 제공 여부는 따로 확인해야 합니다.
- AniList에는 한국어 제목이 거의 없어서, 모르는 한국어 제목은 지어내지 않고 영어나 로마자 제목을 씁니다.
