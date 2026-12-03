# FamilySearch access: endpoints that work

All calls use the user's `fssessionid` as `Authorization: Bearer <token>` unless noted.
Use **only** `api.familysearch.org` and `sg30p0.familysearch.org`. `www.familysearch.org` has bot protection: don't call it.

## Images

| What | URL | Notes |
|---|---|---|
| Full image | `https://sg30p0.familysearch.org/service/records/storage/deepzoomcloud/dz/v1/<ark-or-apid>/dist.jpg` | needs token. `<ark>` is like `3:1:3QS7-89SL-MQNW` |
| Thumbnail | `https://sg30p0.familysearch.org/service/records/storage/dascloud/das/v2/<apid>/thumb_p200.jpg` | works without a session |
| das/v2 dist.jpg | — | returns 302: don't use, use deepzoom |
| Page list of a TH- image group | `https://sg30p0.familysearch.org/service/records/storage/dascloud/das/v2/<groupId>/children` | XML with `apid="..." order="N"`; `scripts/fs_pages.ps1` parses it |
| Folder and neighbours of any image | `https://api.familysearch.org/platform/records/images/3:1:<ark>` (Accept: application/json) | returns the waypoint chain and next/prev image links |

## Browsing collections (waypoints)

- Collection root: `https://api.familysearch.org/platform/records/collections/<cc>/waypoints`
- Folder: `https://api.familysearch.org/platform/records/waypoints/<wc-id>?cc=<cc>&start=N&count=1000`
  - The response lists child folders and the ordered image arks; `scripts/list.ps1 <saved.json>` prints them.
  - Large folders need several calls with `start=0,1000,2000...`.
  - **In some volumes the order is scrambled.** If the pages don't follow each other, walk the image API's "next" links instead.

## Family Tree

- Search: `https://api.familysearch.org/platform/tree/search?q.surname=X&q.givenName=Y` (`q.surname` works; `q=` is obsolete). Summarise with `scripts/tree_summary.ps1`.
- Person with family: `.../platform/tree/persons/<PID>/families`; sources: `.../platform/tree/persons/<PID>/sources`. Use `scripts/person_summary.ps1`.
- Record persona: `.../platform/records/personas/<id>`. Use `scripts/record_brief.ps1`.
- The records **search** API (`/platform/records/search`) returns 404 with this token type: don't rely on it.

## Errors

- **401 "Bad or Expired session"**: the token expired (it lasts a few hours). Ask the user for a fresh `fssessionid`, and don't retry.
- **403 on deepzoom**: the image is restricted (e.g. some Brazilian immigration cards). The user must view it on the website.
- **302**: you used das/v2 dist.jpg. Switch to deepzoom.

## Useful collection and place ids

- 1943763 = Moldova, Church Books 1811–1936 (Bessarabian colonies 1823–1858 under "Бессарабия (губерния), Колонии").
- 1985804 = Moldova revision lists (volumes labelled only by year and number).
- Odesa-archive metric books (1900s–1920s) are not a searchable collection. They are reached only as TH- image groups, from links the user supplies.
- Place 12198097 = Glăvani; 12032418 = Akkerman uezd.
