# Home page chart grouping reference

These notes were moved from the home page into repository documentation. This
file is outside `docs/`, so the Pages workflow does not publish it as part of
the website. It is still readable by anyone with access to this repository.

The breakdowns below are a snapshot of the current public export, saved on
December 11, 2026. The mapping rules were reviewed September 14, 2026.
After data refreshes, consult [site_data.json](../docs/data/site_data.json)
for the latest computed counts. The JSON mapping files linked below remain
the source of truth for grouping rules and research references.

## Big 4 label breakdown and counting method

Current subsidiary groupings, reviewed September 14, 2026, applied across all chart years. Each artist–title pair counts once per group, including songs appearing under multiple labels. Minority investments and distribution deals are excluded.

THEBLACKLABEL is excluded from YG; Woollim is excluded because current SM control was not established.

[Label mappings, exclusions, and sources](../docs/data/production_groups.json)

### Counting policy

Current parent/subsidiary classification applied to all chart years, not ownership at release time. Use production_agency only. Count distinct artist + song_title within each parent; co-credits within one parent count once. Minority investments and distribution relationships are excluded.

### Configured label mappings and sources

| Group | Included labels | Notes | Sources |
| --- | --- | --- | --- |
| HYBE | BIGHIT MUSIC, 플레디스, 쏘스뮤직, 빌리프랩, KOZ 엔터테인먼트, ADOR |  | [Source 1](https://hybecorp.com/eng/company/business) |
| SM | SM Entertainment, Label SJ | Label SJ is a historical SM imprint; SM co-credits such as PUBG are included through the SM production credit. | [Source 1](https://www.smentertainment.com/en/company/), [Source 2](https://en.wikipedia.org/wiki/Label_SJ) |
| JYP | JYP Entertainment | No separately credited JYP subsidiary labels appear in the current CSV. | [Source 1](https://www.jype.com/JYP) |
| YG | YG Entertainment | No additional current YG subsidiary production labels appear in the CSV. | [Source 1](https://ygfamily.com/en/artists/list) |

### Recorded label breakdown

| Group | Production credit | Unique songs |
| --- | --- | ---: |
| HYBE | ADOR | 17 |
| HYBE | BIGHIT MUSIC | 87 |
| HYBE | KOZ 엔터테인먼트 | 27 |
| HYBE | 빌리프랩 | 23 |
| HYBE | 쏘스뮤직 | 28 |
| HYBE | 플레디스 | 98 |
| **HYBE total** | **Distinct artist–title pairs** | **280** |
| SM | SM ENTERTAINMENT, PUBG: BATTLEGROUNDS | 1 |
| SM | SM Entertainment | 313 |
| SM | SM Entertainment, Label SJ | 3 |
| **SM total** | **Distinct artist–title pairs** | **317** |
| JYP | JYP Entertainment | 65 |
| **JYP total** | **Distinct artist–title pairs** | **65** |
| YG | YG Entertainment | 56 |
| **YG total** | **Distinct artist–title pairs** | **56** |

The sum of label counts may exceed a group total when credits overlap.
Each artist–title pair is counted once within each group.

### Exclusions

- **The Black Label:** Minority investment, not a current YG subsidiary. Excluded from this subsidiary-only grouping. [Source](https://www.medcom.id/hiburan/musik/nbw5lLDK-tak-ada-lagi-perwakilan-yg-di-theblacklabel-kini-resmi-jadi-agensi-mandiri)
- **울림 엔터테인먼트:** Former SM affiliation; current controlling-subsidiary status was not established by the reviewed sources. Excluded rather than assuming current ownership. [Source](https://en.wikipedia.org/wiki/Woollim_Entertainment)
- **YG PLUS / Dreamus / Kakao Entertainment:** Distribution credits do not determine production-label ownership. Other Kakao labels are not automatically SM subsidiaries.

## Distribution groupings, agreements, and exclusions

Counts use the distributor credited in the CSV. Genie Music and Stone Music form the requested CJ ENM alliance; this is not a corporate ownership claim. International partnerships are not applied to unrelated recordings. Each song counts once per group, but may appear in multiple groups over time.

[Mapping rules and research sources](../docs/data/distribution_groups.json)

### Counting policy

Count distinct artist + title per group from distribution_agency credits across all chart years. Genie/Stone is an analytical alliance, not a claim that CJ owns Genie. Direct recorded credits take precedence over general artist partnerships. International agreements require evidence covering the recording, territory and period; no blanket Sony/Warner/Universal reassignment. Songs can appear in multiple groups across historical credits. Unmapped credits are excluded only from this chart, never deleted from the CSV.

### Configured distributor mappings and sources

| Group | Included credits | Sources |
| --- | --- | --- |
| Kakao Entertainment | Kakao Entertainment | [Source 1](https://newsroom.kakaoent.com/news/kakao-entertainment-accelerates-global-expansion-in-partnership-with-sony-music-beginning-with-ives-north-america-debut/) |
| YG Plus | YG PLUS | [Source 1](https://www.ygplus.com/en/business/music) |
| DREAMUS | Dreamus | [Source 1](https://www.dreamuscompany.com/company/aboutus) |
| CJ ENM Alliance | `지니뮤직`; `지니뮤직, Stone Music Entertainment`; `Stone Music Entertainment`; `Genie Music`; `KT Genie Music` | [Source 1](https://gemstone.geniemusic.co.kr/signIn/popupLayerContactUs), [Source 2](https://cjenm.com/en/music/artist-and-label/) |

### Recorded distributor breakdown

| Group | Recorded credit | Unique songs |
| --- | --- | ---: |
| Kakao Entertainment | Kakao Entertainment | 381 |
| **Kakao Entertainment total** | **Distinct artist–title pairs** | **381** |
| YG Plus | YG PLUS | 306 |
| **YG Plus total** | **Distinct artist–title pairs** | **306** |
| DREAMUS | Dreamus | 266 |
| **DREAMUS total** | **Distinct artist–title pairs** | **266** |
| CJ ENM Alliance | 지니뮤직 | 14 |
| CJ ENM Alliance | 지니뮤직, Stone Music Entertainment | 98 |
| **CJ ENM Alliance total** | **Distinct artist–title pairs** | **112** |

### Excluded credits

| Recorded credit | Unique songs |
| --- | ---: |
| Beyond Music | 1 |
| NHN벅스 | 2 |
| Sony Music | 23 |
| Universal Music | 2 |
| Warner Music | 11 |
| 다날엔터테인먼트 | 1 |
| 블렌딩 | 1 |
| 인터파크 | 2 |
| 인터파크 / Warner Music | 3 |
| 케미컬레코드 | 1 |

Across all groups, 1,044 distinct songs are included; 45 songs have only excluded credits.
Group totals can overlap and are not market shares. Exclusion from this grouping
does not remove a song from the underlying rankings.

### Agreement review

- **Sony Music / Columbia:** Do not assign all Sony credits to Kakao. The announcement concerns IVE and North American activities; none of the Sony-credited artist/title pairs in this CSV are IVE. [Source](https://newsroom.kakaoent.com/news/kakao-entertainment-accelerates-global-expansion-in-partnership-with-sony-music-beginning-with-ives-north-america-debut/)
- **YG Plus partner labels:** YG PLUS explicitly lists HYBE, YG, THEBLACKLABEL and VLAST partnerships. Their rows already credited YG PLUS are included. Do not overwrite historical Dreamus or other distributor credits merely from artist affiliation. [Source](https://www.ygplus.com/en/business/music)
- **Beyond Music:** Excluded: the Dreamus distribution agreement ended in 2025. The old 2022 partnership is insufficient for a current blanket mapping. [Source](https://en.topdaily.kr/articles/8609)
- **Genie and Stone Music:** Combined per the requested CJ ENM alliance definition. Genie's own distribution portal lists separate Genie Music and CJ ENM (STONE MUSIC) contract contacts. [Source](https://gemstone.geniemusic.co.kr/signIn/popupLayerContactUs)
- **Other international / independent credits:** Warner, Universal, Interpark, NHN Bugs, Chemical Records, Danal, Blending and Music Brothers remain unassigned: no reviewed evidence establishes that the particular credited recordings belong to one of the four distribution groups. Missing evidence is not a claim that no agreement exists. [Source](https://kind.krx.co.kr/external/dst/irReference/17269/2Q25_KT%20GENIE%20MUSIC_IR%20Book%28KOR%29.pdf)
