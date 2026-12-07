#!/usr/bin/env python3
"""
Auto-syncs Barinas TV live feeds into static JSON so GitHub Pages serves
instant, zero-CORS, always-current data with zero manual edits:
  1. assets/data/deportes.json — Current First-Division scores & standings:
     - Zamora FC & Liga FUTVE (Primera División de Venezuela)
     - LVBP (Liga Venezolana de Béisbol Profesional)
     - NBA (Primera División Baloncesto)
     - LaLiga (Primera División Fútbol España)
  2. assets/data/tiktok.json + assets/tt_clip_1..5.webp — Latest 5 TikToks of @antoniomezabarinastv
"""
import io
import json
import os
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(ROOT, "assets")
DATA_DIR = os.path.join(ASSETS_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)


def fetch_bytes(url: str, timeout: int = 18) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
            "Accept-Language": "es-VE,es;q=0.9,en;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch_json(url: str):
    return json.loads(fetch_bytes(url).decode("utf-8", "ignore"))


def espn_logo(team: dict) -> str:
    if not team:
        return ""
    if team.get("logo"):
        return team["logo"]
    logos = team.get("logos") or []
    if logos and isinstance(logos[0], dict):
        return logos[0].get("href", "")
    return ""


def espn_score(comp: dict) -> str:
    sc = comp.get("score")
    if sc is None or sc == "":
        return "—"
    if isinstance(sc, dict):
        return str(sc.get("displayValue", "—"))
    return str(sc)


def parse_espn_event(ev: dict, label: str, highlight_id: str | None = None) -> dict | None:
    comps_wrap = ev.get("competitions") or []
    if not comps_wrap:
        return None
    c = comps_wrap[0]
    competitors = c.get("competitors") or []
    if len(competitors) < 2:
        return None
    home = next((x for x in competitors if x.get("homeAway") == "home"), competitors[0])
    away = next((x for x in competitors if x.get("homeAway") == "away"), competitors[1])
    st_type = (c.get("status") or {}).get("type") or {}
    state = st_type.get("state", "post")
    detail = st_type.get("shortDetail") or "Final"
    if detail == "FT":
        detail = "Final"
    is_barinas = bool(
        highlight_id
        and (
            str((home.get("team") or {}).get("id")) == str(highlight_id)
            or str((away.get("team") or {}).get("id")) == str(highlight_id)
        )
    )
    return {
        "id": str(ev.get("id", "")),
        "date": ev.get("date", ""),
        "label": label,
        "state": state,
        "detail": detail,
        "isBarinas": is_barinas,
        "home": {
            "id": str((home.get("team") or {}).get("id", "")),
            "name": (home.get("team") or {}).get("shortDisplayName") or (home.get("team") or {}).get("displayName", ""),
            "abbr": (home.get("team") or {}).get("abbreviation", ""),
            "logo": espn_logo(home.get("team") or {}),
            "score": "—" if state == "pre" else espn_score(home),
        },
        "away": {
            "id": str((away.get("team") or {}).get("id", "")),
            "name": (away.get("team") or {}).get("shortDisplayName") or (away.get("team") or {}).get("displayName", ""),
            "abbr": (away.get("team") or {}).get("abbreviation", ""),
            "logo": espn_logo(away.get("team") or {}),
            "score": "—" if state == "pre" else espn_score(away),
        },
    }


def sync_sports() -> None:
    now = datetime.now(timezone.utc)
    out = {"updatedAt": now.strftime("%Y-%m-%dT%H:%M:%SZ")}

    # 1. Zamora FC & Liga FUTVE (Primera División de Venezuela)
    try:
        z_team = fetch_json("https://site.api.espn.com/apis/site/v2/sports/soccer/ven.1/teams/6763").get("team", {})
        z_sched = fetch_json("https://site.api.espn.com/apis/site/v2/sports/soccer/ven.1/teams/6763/schedule")
        futve_sb = fetch_json("https://site.api.espn.com/apis/site/v2/sports/soccer/ven.1/scoreboard")
        futve_st = fetch_json("https://site.api.espn.com/apis/v2/sports/soccer/ven.1/standings")

        standing_txt = (z_team.get("standingSummary") or "Primera División de Venezuela")
        standing_txt = standing_txt.replace("in Venezuelan Primera División", "en Primera División")
        standing_txt = re.sub(r"(\d+)(st|nd|rd|th)", r"\1.º", standing_txt)
        rec_items = (z_team.get("record") or {}).get("items") or []
        rec_summary = rec_items[0].get("summary", "Temporada 2026") if rec_items else "Temporada 2026"

        seen = set()
        matches = []
        for ev in (futve_sb.get("events") or [])[:2]:
            parsed = parse_espn_event(ev, "Liga FUTVE · Jornada Actual", "6763")
            if parsed and parsed["id"] not in seen:
                seen.add(parsed["id"])
                matches.append(parsed)
        for ev in (z_sched.get("events") or []):
            if len(matches) >= 6:
                break
            parsed = parse_espn_event(ev, "Zamora FC · Liga FUTVE", "6763")
            if parsed and parsed["id"] not in seen:
                seen.add(parsed["id"])
                matches.append(parsed)

        groups = []
        for ch in futve_st.get("children") or []:
            entries = (ch.get("standings") or {}).get("entries") or []
            rows = []
            for e in entries:
                st = {s["name"]: s.get("displayValue", "0") for s in (e.get("stats") or [])}
                st_val = {s["name"]: s.get("value", 99) for s in (e.get("stats") or [])}
                rows.append({
                    "rank": int(st_val.get("rank", 99)),
                    "id": str((e.get("team") or {}).get("id", "")),
                    "name": (e.get("team") or {}).get("shortDisplayName") or (e.get("team") or {}).get("displayName", ""),
                    "logo": espn_logo(e.get("team") or {}),
                    "pj": st.get("gamesPlayed", "0"),
                    "dg": st.get("pointDifferential", "0"),
                    "pts": st.get("points", "0"),
                })
            rows.sort(key=lambda r: r["rank"])
            if rows:
                groups.append({"name": (ch.get("name") or "Tabla").replace("Group ", "Grupo "), "rows": rows})

        out["futve"] = {
            "spotlight": {
                "name": "Zamora FC · Barinas",
                "subtitle": "Club activo de Barinas en la Primera División de Venezuela (Liga FUTVE) · Estadio La Carolina",
                "logo": espn_logo(z_team) or "https://a.espncdn.com/i/teamlogos/soccer/500/6763.png",
                "standing": standing_txt,
                "record": rec_summary,
            },
            "matches": matches,
            "standings": groups,
        }
    except Exception as err:
        print("Aviso FUTVE:", err)

    # 2. LVBP (Primera División de Béisbol de Venezuela)
    try:
        start_d = (now - timedelta(days=2)).strftime("%Y-%m-%d")
        end_d = (now + timedelta(days=1)).strftime("%Y-%m-%d")
        season = now.year if now.month >= 9 else now.year - 1
        sched = fetch_json(
            f"https://statsapi.mlb.com/api/v1/schedule?sportId=17&leagueId=135&startDate={start_d}&endDate={end_d}&hydrate=team,linescore"
        )
        stand = fetch_json(
            f"https://statsapi.mlb.com/api/v1/standings?leagueId=135&season={season}&standingsTypes=regularSeason"
        )
        def norm_lvbp(name: str) -> str:
            return (name or "").replace("Aguilas", "Águilas").replace("Anzoategui", "Anzoátegui")

        live_g, final_g, pre_g = [], [], []
        for dt in sched.get("dates") or []:
            for g in dt.get("games") or []:
                st_code = (g.get("status") or {}).get("abstractGameState", "Final")
                ls = g.get("linescore") or {}
                away = g["teams"]["away"]
                home = g["teams"]["home"]
                item = {
                    "date": g.get("gameDate") or dt["date"],
                    "state": "in" if st_code == "Live" else ("pre" if st_code == "Preview" else "post"),
                    "detail": (
                        f"{'Baja' if ls.get('inningHalf') == 'Bottom' else 'Alta'} {ls.get('currentInningOrdinal', '')}".strip()
                        if st_code == "Live"
                        else ("Programado" if st_code == "Preview" else "Final")
                    ),
                    "away": {
                        "name": norm_lvbp(away["team"]["name"]),
                        "score": "—" if st_code == "Preview" else str(away.get("score", "0")),
                    },
                    "home": {
                        "name": norm_lvbp(home["team"]["name"]),
                        "score": "—" if st_code == "Preview" else str(home.get("score", "0")),
                    },
                }
                if item["state"] == "in":
                    live_g.append(item)
                elif item["state"] == "post":
                    final_g.append(item)
                else:
                    pre_g.append(item)
        final_g.reverse()  # Most recent completed games first!
        lvbp_games = (live_g + final_g[:6] + pre_g[:2])[:8]

        recs = ((stand.get("records") or [{}])[0]).get("teamRecords") or []
        lvbp_stand = [
            {
                "rank": tr.get("leagueRank") or (idx + 1),
                "name": norm_lvbp(tr["team"]["name"]),
                "w": tr.get("wins", 0),
                "l": tr.get("losses", 0),
                "pct": tr.get("winningPercentage", ".000"),
                "gb": tr.get("leagueGamesBack") or tr.get("gamesBack") or "-",
            }
            for idx, tr in enumerate(recs)
        ]
        out["lvbp"] = {
            "season": f"{season}-{str(season + 1)[-2:]}",
            "games": lvbp_games,
            "standings": lvbp_stand,
        }
    except Exception as err:
        print("Aviso LVBP:", err)

    # 3. NBA (Matches + Top 5 Eastern & Western Conference Standings)
    try:
        nba_sb = fetch_json("https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard")
        nba_matches = [parse_espn_event(ev, "NBA") for ev in (nba_sb.get("events") or [])[:8]]
        nba_st = fetch_json("https://site.api.espn.com/apis/v2/sports/basketball/nba/standings")
        nba_groups = []
        for ch in nba_st.get("children") or []:
            rows = []
            for e in (ch.get("standings") or {}).get("entries") or []:
                st = {s["name"]: s.get("displayValue", "0") for s in (e.get("stats") or [])}
                sv = {s["name"]: s.get("value", 99) for s in (e.get("stats") or [])}
                rows.append({
                    "rank": int(sv.get("playoffSeed", 99)),
                    "name": (e.get("team") or {}).get("shortDisplayName") or (e.get("team") or {}).get("displayName", ""),
                    "logo": espn_logo(e.get("team") or {}),
                    "w": st.get("wins", "0"),
                    "l": st.get("losses", "0"),
                    "pct": st.get("winPercent", ".000"),
                    "gb": st.get("gamesBehind", "-"),
                })
            rows.sort(key=lambda r: r["rank"])
            if rows:
                g_name = (ch.get("name") or "").replace("Eastern Conference", "Conferencia Este").replace("Western Conference", "Conferencia Oeste")
                nba_groups.append({"name": g_name, "rows": rows[:5]})
        out["nba"] = {
            "matches": [x for x in nba_matches if x],
            "standings": nba_groups,
        }
    except Exception as err:
        print("Aviso NBA:", err)

    # 4. LaLiga (Matches + Top 8 Standings)
    try:
        ll_sb = fetch_json("https://site.api.espn.com/apis/site/v2/sports/soccer/esp.1/scoreboard")
        ll_matches = [parse_espn_event(ev, "LaLiga") for ev in (ll_sb.get("events") or [])[:8]]
        ll_st = fetch_json("https://site.api.espn.com/apis/v2/sports/soccer/esp.1/standings")
        ll_rows = []
        for ch in (ll_st.get("children") or [])[:1]:
            for e in (ch.get("standings") or {}).get("entries") or []:
                st = {s["name"]: s.get("displayValue", "0") for s in (e.get("stats") or [])}
                sv = {s["name"]: s.get("value", 99) for s in (e.get("stats") or [])}
                ll_rows.append({
                    "rank": int(sv.get("rank", 99)),
                    "name": (e.get("team") or {}).get("shortDisplayName") or (e.get("team") or {}).get("displayName", ""),
                    "logo": espn_logo(e.get("team") or {}),
                    "pj": st.get("gamesPlayed", "0"),
                    "dg": st.get("pointDifferential", "0"),
                    "pts": st.get("points", "0"),
                })
        ll_rows.sort(key=lambda r: r["rank"])
        out["laliga"] = {
            "matches": [x for x in ll_matches if x],
            "standings": ll_rows[:8],
        }
    except Exception as err:
        print("Aviso LaLiga:", err)

    out_path = os.path.join(DATA_DIR, "deportes.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(
        f"Synced sports -> {out_path} | FUTVE:{len(out.get('futve',{}).get('matches',[]))} "
        f"LVBP:{len(out.get('lvbp',{}).get('games',[]))} NBA:{len(out.get('nba',{}).get('matches',[]))} "
        f"LaLiga:{len(out.get('laliga',{}).get('matches',[]))}"
    )


def sync_tiktok() -> None:
    handle = "antoniomezabarinastv"
    html = fetch_bytes(f"https://www.tiktok.com/embed/@{handle}").decode("utf-8", "ignore")
    m = re.search(r'id="__FRONTITY_CONNECT_STATE__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        print("Aviso TikTok: no se encontró estado embed.")
        return
    state = json.loads(m.group(1))
    raw_videos = []
    followers = None

    def walk(obj):
        nonlocal followers
        if isinstance(obj, dict):
            if "followerCount" in obj and followers is None:
                followers = obj.get("followerCount")
            if "id" in obj and "desc" in obj and ("originCoverUrl" in obj or "coverUrl" in obj):
                vid_id = str(obj["id"])
                if vid_id.isdigit() and len(vid_id) >= 18:
                    raw_videos.append(obj)
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for v in obj:
                walk(v)

    walk(state)
    by_id = {str(v["id"]): v for v in raw_videos}
    newest = sorted(by_id.values(), key=lambda x: int(x["id"]), reverse=True)[:5]
    if not newest:
        return

    def fmt_n(val):
        try:
            n = int(val)
        except Exception:
            return ""
        if n >= 1_000_000:
            return f"{n / 1_000_000:.1f}M"
        if n >= 1_000:
            return f"{n / 1_000:.1f}K"
        return str(n)

    clips = []
    for idx, v in enumerate(newest, start=1):
        vid_id = str(v["id"])
        cover_url = v.get("originCoverUrl") or v.get("coverUrl")
        thumb_rel = f"./assets/tt_clip_{idx}.webp"
        thumb_abs = os.path.join(ASSETS_DIR, f"tt_clip_{idx}.webp")
        if cover_url:
            try:
                im = Image.open(io.BytesIO(fetch_bytes(cover_url))).convert("RGB")
                im = im.resize((450, 800), Image.Resampling.LANCZOS)
                im.save(thumb_abs, "WEBP", quality=84, method=6)
            except Exception as err:
                print(f"Aviso portada TikTok {idx}:", err)
        txt = re.sub(r"#\S+", "", v.get("desc", "") or "")
        txt = re.sub(r"\s+", " ", txt).strip()
        if len(txt) > 78:
            txt = txt[:75].rsplit(" ", 1)[0].rstrip(".,;:!?") + "…"
        plays = fmt_n(v.get("playCount"))
        clips.append({
            "id": vid_id,
            "title": txt or f"Nuevo TikTok de @{handle}",
            "meta": f"TikTok · @{handle}" + (f" · {plays} vistas" if plays else ""),
            "thumb": thumb_rel,
            "url": f"https://www.tiktok.com/@{handle}/video/{vid_id}",
        })

    payload = {
        "handle": handle,
        "followers": fmt_n(followers) or "46.9K",
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "clips": clips,
    }
    with open(os.path.join(DATA_DIR, "tiktok.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"Synced {len(clips)} newest TikToks -> assets/data/tiktok.json")


if __name__ == "__main__":
    sync_sports()
    sync_tiktok()
