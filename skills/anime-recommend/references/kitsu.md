# Kitsu API (AniList가 막혔을 때)

AniList가 403 등으로 막힌 환경(예: Muse 작업 공간)에서 쓴다. 인증 없이 쓰고, 헤더는 `Accept: application/vnd.api+json`. `cards.py`에는 id를 `kitsu:<id>`로 넘긴다.

Kitsu에는 사용자 추천 기반 유사작 목록이 없다. 후보는 좋아한 작품의 카테고리로 찾거나 알고 있는 작품을 떠올린 뒤, **사실(평점·화수·볼 곳·속편 여부)은 반드시 아래로 확인**한다.

## 1. 제목으로 찾기

```bash
curl -s -g -H 'Accept: application/vnd.api+json' \
  'https://kitsu.io/api/edge/anime?filter[text]=frieren&page[limit]=5&fields[anime]=canonicalTitle,titles,averageRating,episodeCount,startDate,subtype,status,nsfw'
```

- `id`가 Kitsu id다. 첫 결과가 속편일 수 있으니 제목과 연도를 확인한다.
- `averageRating`은 100점 만점 문자열(`"88.86"`), `subtype`은 `TV`·`movie`·`ONA`·`OVA`.

## 2. 카테고리로 찾기

```bash
curl -s -g -H 'Accept: application/vnd.api+json' \
  'https://kitsu.io/api/edge/anime?filter[categories]=fantasy,adventure&filter[subtype]=TV&filter[episodeCount]=..13&filter[averageRating]=78..&sort=-averageRating&page[limit]=15&fields[anime]=canonicalTitle,averageRating,episodeCount,startDate,ageRating,nsfw'
```

- 카테고리는 하나라도 맞으면 포함된다. 결과에 속편이 많으니 3번으로 거른다.
- 범위는 `..13`(이하), `78..`(이상) 형식.
- 좋아한 작품의 카테고리는 3번 질의의 `categories`에서 얻는다.

## 3. 상세: 카테고리, 볼 곳, 속편 관계

```bash
curl -s -g -H 'Accept: application/vnd.api+json' \
  'https://kitsu.io/api/edge/anime?filter[id]=46474,13597&include=categories,streamingLinks.streamer,mediaRelationships'
```

- `included`의 `categories.title`이 장르·태그, `streamers.siteName`이 볼 곳이다.
- `mediaRelationships.role`이 `prequel`이면 속편이다. 앞 작품을 봤을 때만 추천한다.
- `nsfw: true`나 `ageRating: R18`은 사용자가 원할 때만 넣는다.
