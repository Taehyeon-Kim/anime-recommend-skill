# AniList API 질의문

- 주소: `POST https://graphql.anilist.co`
- 헤더: `Content-Type: application/json`, `Accept: application/json`
- 인증 없이 쓴다. 분당 요청 수 제한이 있으니(약 30~90회) 필요한 것만 묻는다.
- 본문은 `{"query": "...", "variables": {...}}` 형식이다.
- 카드에는 `coverImage.extraLarge`(포스터 URL)와 `coverImage.color`(대표 색, 없을 수 있음)를 쓴다.

## 1. 작품 검색

좋아한 작품의 id, 장르, 태그, 유사작을 한 번에 얻는다.

```graphql
query ($search: String) {
  Page(perPage: 5) {
    media(search: $search, type: ANIME, sort: SEARCH_MATCH) {
      id
      title { romaji english native }
      synonyms
      format episodes seasonYear status isAdult
      averageScore
      coverImage { extraLarge color }
      genres
      tags { name rank isMediaSpoiler }
      siteUrl
      recommendations(perPage: 10, sort: RATING_DESC) {
        nodes {
          rating
          mediaRecommendation {
            id
            title { romaji english native }
            format episodes seasonYear status isAdult averageScore
            coverImage { extraLarge color }
            genres
            siteUrl
          }
        }
      }
    }
  }
}
```

검색 결과 첫 번째가 맞는 작품인지 제목과 연도로 확인한다. 같은 이름의 속편이나 극장판이 먼저 나올 수 있다.

## 2. 장르·태그로 찾기

좋아한 작품들이 공통으로 가진 장르와 상위 태그(rank 높은 것, `isMediaSpoiler`가 아닌 것)로 찾는다.

```graphql
query ($genres: [String], $tags: [String], $minScore: Int, $page: Int) {
  Page(page: $page, perPage: 15) {
    media(type: ANIME, genre_in: $genres, tag_in: $tags,
          averageScore_greater: $minScore, isAdult: false,
          sort: [SCORE_DESC, POPULARITY_DESC]) {
      id
      title { romaji english native }
      format episodes seasonYear status averageScore
      coverImage { extraLarge color }
      genres
      tags { name rank }
      siteUrl
    }
  }
}
```

- `genre_in`, `tag_in`은 하나라도 맞으면 포함한다. 너무 넓으면 태그를 하나로 줄인다.
- 최근작만 원하면 `seasonYear_greater: 2019`를 더한다.
- 분량 조건은 `episodes_lesser: 14`(1쿨), `format_in: [MOVIE]`(영화)로 건다.

## 3. 볼 곳과 속편 관계

추천 후보를 확정한 뒤 한 번에 묻는다. `id_in`에 후보 id를 넣는다.

```graphql
query ($ids: [Int]) {
  Page(perPage: 10) {
    media(id_in: $ids, type: ANIME) {
      id
      title { romaji english }
      externalLinks { site type language url }
      relations {
        edges { relationType node { id title { romaji } type } }
      }
    }
  }
}
```

- 볼 곳은 `externalLinks`에서 `type: STREAMING`인 것만 쓴다.
- `relations`의 `PREQUEL`이 있으면 속편이다. 사용자가 앞 시리즈를 봤는지 확인한다.

## curl 예시

```bash
curl -s https://graphql.anilist.co \
  -H 'Content-Type: application/json' -H 'Accept: application/json' \
  -d '{"query":"query($s:String){Page(perPage:3){media(search:$s,type:ANIME){id title{romaji english} averageScore genres}}}","variables":{"s":"Frieren"}}'
```
