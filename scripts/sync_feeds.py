#!/usr/bin/env python3
"""
Auto-syncs Barinas TV live feeds into static JSON so GitHub Pages serves
instant, zero-CORS, always-current data with zero manual edits:
  1. assets/data/deportes.json — Elite Senior Venezuelan Sports (ZERO youth/juvenile leagues):
     - futve: Liga FUTVE (Primera División de Venezuela — Fase Final/Final + Zamora FC Barinas + Tablas)
     - lvbp: LVBP (Liga Venezolana de Béisbol Profesional — Resultados + Tabla oficial)
     - spb: SPB Venezuela (Superliga Profesional de Baloncesto — Resultados + Tabla oficial)
     - vinotinto: La Vinotinto Absoluta (Selección Mayor de Venezuela — FIFA / CONMEBOL + Tabla)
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

COUNTRY_ES = {
    "Russia": "Rusia",
    "Jordan": "Jordania",
    "South Korea": "Corea del Sur",
    "Korea Republic": "Corea del Sur",
    "Japan": "Japón",
    "Iraq": "Irak",
    "Brazil": "Brasil",
    "Peru": "Perú",
    "United States": "EE. UU.",
    "USA": "EE. UU.",
    "Mexico": "México",
    "Canada": "Canadá",
    "Jamaica": "Jamaica",
    "Italy": "Italia",
    "Guatemala": "Guatemala",
    "Germany": "Alemania",
    "Spain": "España",
    "France": "Francia",
    "England": "Inglaterra",
    "Türkiye": "Turquía",
    "Turkey": "Turquía",
}

SPB_NAME_ES = {
    "Gaiteros Del Zulia": "Gaiteros del Zulia",
    "Cocodrilos De Caracas": "Cocodrilos de Caracas",
    "Heroes de Falcon": "Héroes de Falcón",
    "Diablos De Miranda": "Diablos de Miranda",
    "Spartans": "Spartans Distrito Capital",
}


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


def translate_name(name: str, mapping: dict) -> str:
    return mapping.get(name, name)


def parse_espn_event(
    ev: dict,
    label: str,
    highlight_id: str | None = None,
    name_map: dict | None = None,
) -> dict | None:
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
    if detail in ("FT", "Full Time"):
        detail = "Final"
    elif detail == "HT":
        detail = "Entretiempo"
    is_highlight = bool(
        highlight_id
        and (
            str((home.get("team") or {}).get("id")) == str(highlight_id)
            or str((away.get("team") or {}).get("id")) == str(highlight_id)
        )
    )
    h_name = (home.get("team") or {}).get("shortDisplayName") or (home.get("team") or {}).get("displayName", "")
    a_name = (away.get("team") or {}).get("shortDisplayName") or (away.get("team") or {}).get("displayName", "")
    if name_map:
        h_name = translate_name(h_name, name_map)
        a_name = translate_name(a_name, name_map)

    return {
        "id": str(ev.get("id", "")),
        "date": ev.get("date", ""),
        "label": label,
        "state": state,
        "detail": detail,
        "isBarinas": is_highlight,
        "home": {
            "id": str((home.get("team") or {}).get("id", "")),
            "name": h_name,
            "abbr": (home.get("team") or {}).get("abbreviation", ""),
            "logo": espn_logo(home.get("team") or {}),
            "score": "—" if state == "pre" else espn_score(home),
        },
        "away": {
            "id": str((away.get("team") or {}).get("id", "")),
            "name": a_name,
            "abbr": (away.get("team") or {}).get("abbreviation", ""),
            "logo": espn_logo(away.get("team") or {}),
            "score": "—" if state == "pre" else espn_score(away),
        },
    }


def sync_sports() -> None:
    now = datetime.now(timezone.utc)
    out = {"updatedAt": now.strftime("%Y-%m-%dT%H:%M:%SZ")}

    # 1. LIGA FUTVE (Primera División de Venezuela — Grandes clubes + Zamora FC Barinas)
    try:
        z_team = fetch_json("https://site.api.espn.com/apis/site/v2/sports/soccer/ven.1/teams/6763").get("team", {})
        z_sched = fetch_json("https://site.api.espn.com/apis/site/v2/sports/soccer/ven.1/teams/6763/schedule")
        futve_sb = fetch_json("https://site.api.espn.com/apis/site/v2/sports/soccer/ven.1/scoreboard")
        futve_st = fetch_json("https://site.api.espn.com/apis/v2/sports/soccer/ven.1/standings")

        # Pull latest Liga FUTVE Fase Final / Final matches from top Venezuelan Primera clubs
        top_club_events = []
        for cid in ("4818", "6037", "4811"):  # Deportivo Táchira, Carabobo FC, Caracas FC
            try:
                csch = fetch_json(f"https://site.api.espn.com/apis/site/v2/sports/soccer/ven.1/teams/{cid}/schedule")
                top_club_events.extend((csch.get("events") or [])[:4])
            except Exception:
                pass

        standing_txt = (z_team.get("standingSummary") or "Primera División de Venezuela")
        standing_txt = standing_txt.replace("in Venezuelan Primera División", "en Primera División")
        standing_txt = re.sub(r"(\d+)(st|nd|rd|th)", r"\1.º", standing_txt)
        rec_items = (z_team.get("record") or {}).get("items") or []
        rec_summary = rec_items[0].get("summary", "Temporada 2026") if rec_items else "Temporada 2026"

        # Deduplicate & sort recent top-flight Liga FUTVE matches (newest first) + latest Zamora FC match
        by_id = {}
        for ev in (futve_sb.get("events") or []):
            parsed = parse_espn_event(ev, "Liga FUTVE · Primera División", "6763")
            if parsed:
                by_id[parsed["id"]] = parsed
        for ev in top_club_events:
            parsed = parse_espn_event(ev, "Liga FUTVE · Primera División", "6763")
            if parsed and parsed["id"] not in by_id:
                by_id[parsed["id"]] = parsed

        top_sorted = sorted(by_id.values(), key=lambda x: x["date"], reverse=True)[:5]
        matches = list(top_sorted)
        seen_ids = {m["id"] for m in matches}

        # Guarantee Zamora FC (Barinas's active Primera División club) appears in the board
        for ev in (z_sched.get("events") or []):
            if len(matches) >= 6:
                break
            parsed = parse_espn_event(ev, "Zamora FC · Liga FUTVE", "6763")
            if parsed and parsed["id"] not in seen_ids:
                seen_ids.add(parsed["id"])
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
                "name": "Zamora FC · Barinas (Primera División)",
                "subtitle": "Club profesional barinés en la máxima categoría del fútbol venezolano (Liga FUTVE) · Estadio La Carolina",
                "logo": espn_logo(z_team) or "https://a.espncdn.com/i/teamlogos/soccer/500/6763.png",
                "standing": standing_txt,
                "record": rec_summary,
            },
            "matches": matches,
            "standings": groups,
        }
    except Exception as err:
        print("Aviso FUTVE:", err)

    # 2. LVBP (Liga Venezolana de Béisbol Profesional — 8 equipos profesionales)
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
        final_g.reverse()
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

    # 3. SPB VENEZUELA (Superliga Profesional de Baloncesto — Primera División de Baloncesto)
    try:
        spb_st = fetch_json(
            "https://webws.365scores.com/web/standings/?appTypeId=5&langId=29&timezoneName=America/Caracas&competitions=5616"
        )
        spb_res = fetch_json(
            "https://webws.365scores.com/web/games/results/?appTypeId=5&langId=29&timezoneName=America/Caracas&competitions=5616"
        )
        try:
            spb_cur = fetch_json(
                "https://webws.365scores.com/web/games/current/?appTypeId=5&langId=29&timezoneName=America/Caracas&competitions=5616"
            )
        except Exception:
            spb_cur = {"games": []}

        def spb_logo(comp: dict) -> str:
            cid = comp.get("id")
            ver = comp.get("imageVersion") or 1
            if not cid:
                return ""
            return f"https://imagecache.365scores.com/image/upload/f_png,w_48,h_48,c_limit,q_auto:eco,dpr_2,d_Competitors:default1.png/v{ver}/Competitors/{cid}"

        def parse_spb_game(g: dict) -> dict:
            h = g.get("homeCompetitor") or {}
            a = g.get("awayCompetitor") or {}
            st_grp = g.get("statusGroup")  # 2=pre, 3=live, 4=final
            state = "in" if st_grp == 3 else ("pre" if st_grp == 2 else "post")
            stage = g.get("stageName") or "SPB Venezuela"
            h_sc = "—" if state == "pre" or h.get("score", -1) < 0 else str(int(round(float(h.get("score", 0)))))
            a_sc = "—" if state == "pre" or a.get("score", -1) < 0 else str(int(round(float(a.get("score", 0)))))
            return {
                "id": str(g.get("id", "")),
                "date": g.get("startTime", ""),
                "label": f"SPB · {stage}",
                "state": state,
                "detail": g.get("shortStatusText") or ("Final" if state == "post" else "En Vivo"),
                "isBarinas": False,
                "home": {
                    "id": str(h.get("id", "")),
                    "name": translate_name(h.get("name", ""), SPB_NAME_ES),
                    "abbr": (h.get("symbolicName") or h.get("name", "SPB"))[:3].upper(),
                    "logo": spb_logo(h),
                    "score": h_sc,
                },
                "away": {
                    "id": str(a.get("id", "")),
                    "name": translate_name(a.get("name", ""), SPB_NAME_ES),
                    "abbr": (a.get("symbolicName") or a.get("name", "SPB"))[:3].upper(),
                    "logo": spb_logo(a),
                    "score": a_sc,
                },
            }

        spb_seen = set()
        spb_matches = []
        for g in (spb_cur.get("games") or []) + (spb_res.get("games") or []):
            gid = str(g.get("id", ""))
            if gid and gid not in spb_seen:
                spb_seen.add(gid)
                spb_matches.append(parse_spb_game(g))
            if len(spb_matches) >= 6:
                break

        raw_rows = ((spb_st.get("standings") or [{}])[0]).get("rows") or []
        spb_stand = []
        for r in raw_rows[:10]:
            comp = r.get("competitor") or {}
            spb_stand.append({
                "rank": r.get("position", 0),
                "name": translate_name(comp.get("name", ""), SPB_NAME_ES),
                "logo": spb_logo(comp),
                "pj": str(r.get("gamePlayed", 0)),
                "w": str(r.get("gamesWon", 0)),
                "l": str(r.get("gamesLost", 0)),
                "pts": str(int(round(float(r.get("points", 0))))),
            })

        out["spb"] = {
            "season": "SPB 2026",
            "spotlight": {
                "name": "Superliga Profesional de Baloncesto (SPB)",
                "subtitle": "Máxima liga profesional de baloncesto de Venezuela · Marinos de Oriente, Cocodrilos, Trotamundos, Gaiteros, Guaiqueríes y Spartans",
                "champion": "Marinos de Oriente (Campeón SPB 2026)",
                "clubs": f"{len(raw_rows) or 13} franquicias profesionales",
            },
            "matches": spb_matches,
            "standings": spb_stand,
        }
    except Exception as err:
        print("Aviso SPB:", err)

    # 4. SELECCIONES NACIONALES DE VENEZUELA (FÚTBOL + BALONCESTO FIBA + BÉISBOL CLÁSICO MUNDIAL — SOLO MAYORES)
    try:
        v_friendly = fetch_json("https://site.api.espn.com/apis/site/v2/sports/soccer/fifa.friendly/teams/213/schedule")
        v_conmebol = fetch_json("https://site.api.espn.com/apis/site/v2/sports/soccer/fifa.worldq.conmebol/teams/213/schedule")
        v_st = fetch_json("https://site.api.espn.com/apis/v2/sports/soccer/fifa.worldq.conmebol/standings")

        def logo_365(comp: dict) -> str:
            cid = comp.get("id")
            ver = comp.get("imageVersion") or 1
            if not cid:
                return ""
            return f"https://imagecache.365scores.com/image/upload/f_png,w_48,h_48,c_limit,q_auto:eco,dpr_2,d_Competitors:default1.png/v{ver}/Competitors/{cid}"

        def parse_365_nat(g: dict, sport_key: str, sport_label: str, ven_id: str) -> dict:
            h = g.get("homeCompetitor") or {}
            a = g.get("awayCompetitor") or {}
            st_grp = g.get("statusGroup")
            state = "in" if st_grp == 3 else ("pre" if st_grp == 2 else "post")
            comp_disp = g.get("competitionDisplayName") or sport_label
            stage = g.get("stageName")
            lbl = f"{sport_label} · {stage}" if stage and stage not in comp_disp else f"{sport_label} · {comp_disp}"
            if len(lbl) > 36:
                lbl = f"{sport_label} · {stage or comp_disp.split(' - ')[0]}"
            h_sc = "—" if state == "pre" or h.get("score", -1) < 0 else str(int(round(float(h.get("score", 0)))))
            a_sc = "—" if state == "pre" or a.get("score", -1) < 0 else str(int(round(float(a.get("score", 0)))))
            return {
                "id": f"{sport_key}-{g.get('id', '')}",
                "sport": sport_key,
                "date": g.get("startTime", ""),
                "label": lbl,
                "state": state,
                "detail": g.get("shortStatusText") or ("Final" if state == "post" else "En Vivo"),
                "isBarinas": True,
                "home": {
                    "id": str(h.get("id", "")),
                    "name": translate_name(h.get("name", ""), COUNTRY_ES),
                    "abbr": (h.get("symbolicName") or h.get("name", "VEN"))[:3].upper(),
                    "logo": logo_365(h),
                    "score": h_sc,
                },
                "away": {
                    "id": str(a.get("id", "")),
                    "name": translate_name(a.get("name", ""), COUNTRY_ES),
                    "abbr": (a.get("symbolicName") or a.get("name", "VEN"))[:3].upper(),
                    "logo": logo_365(a),
                    "score": a_sc,
                },
            }

        # 4a. Fútbol · La Vinotinto Absoluta (Masculina + Femenina Dic 2026)
        v_by_id = {}
        for ev in (v_friendly.get("events") or []):
            parsed = parse_espn_event(ev, "Fútbol · La Vinotinto", "213", COUNTRY_ES)
            if parsed:
                parsed["sport"] = "futbol"
                v_by_id[parsed["id"]] = parsed
        for ev in (v_conmebol.get("events") or []):
            parsed = parse_espn_event(ev, "Fútbol · CONMEBOL", "213", COUNTRY_ES)
            if parsed and parsed["id"] not in v_by_id:
                parsed["sport"] = "futbol"
                v_by_id[parsed["id"]] = parsed
        try:
            vf_res = fetch_json("https://webws.365scores.com/web/games/results/?appTypeId=5&langId=29&timezoneName=America/Caracas&competitors=47859")
            for g in (vf_res.get("games") or [])[:3]:
                p_fem = parse_365_nat(g, "futbol", "Vinotinto Fem.", "47859")
                v_by_id[p_fem["id"]] = p_fem
        except Exception as vf_err:
            print("Aviso Vinotinto Femenina:", vf_err)
        futbol_matches = sorted(v_by_id.values(), key=lambda x: x["date"], reverse=True)[:6]

        # 4b. Baloncesto · Vinotinto de las Alturas (FIBA)
        baloncesto_matches = []
        try:
            bk_cur = fetch_json("https://webws.365scores.com/web/games/current/?appTypeId=5&langId=29&timezoneName=America/Caracas&competitors=26371")
            bk_res = fetch_json("https://webws.365scores.com/web/games/results/?appTypeId=5&langId=29&timezoneName=America/Caracas&competitors=26371")
            seen_bk = set()
            for g in (bk_cur.get("games") or []) + (bk_res.get("games") or []):
                gid = str(g.get("id", ""))
                if gid and gid not in seen_bk:
                    seen_bk.add(gid)
                    baloncesto_matches.append(parse_365_nat(g, "baloncesto", "Baloncesto", "26371"))
                if len(baloncesto_matches) >= 5:
                    break
        except Exception as bk_err:
            print("Aviso Baloncesto Selección:", bk_err)

        # 4c. Béisbol · Selección Nacional de Venezuela (Clásico Mundial / Internacional)
        beisbol_matches = []
        try:
            bb_cur = fetch_json("https://webws.365scores.com/web/games/current/?appTypeId=5&langId=29&timezoneName=America/Caracas&competitors=10514")
            bb_res = fetch_json("https://webws.365scores.com/web/games/results/?appTypeId=5&langId=29&timezoneName=America/Caracas&competitors=10514")
            seen_bb = set()
            for g in (bb_cur.get("games") or []) + (bb_res.get("games") or []):
                gid = str(g.get("id", ""))
                if gid and gid not in seen_bb:
                    seen_bb.add(gid)
                    beisbol_matches.append(parse_365_nat(g, "beisbol", "Béisbol", "10514"))
                if len(beisbol_matches) >= 5:
                    break
        except Exception as bb_err:
            print("Aviso Béisbol Selección:", bb_err)

        # 4d. Voleibol · Selección Nacional de Venezuela (Sudamericano / Copa Panamericana)
        voleibol_matches = []
        try:
            vb_m = fetch_json("https://webws.365scores.com/web/games/results/?appTypeId=5&langId=29&timezoneName=America/Caracas&competitors=21727")
            vb_f = fetch_json("https://webws.365scores.com/web/games/results/?appTypeId=5&langId=29&timezoneName=America/Caracas&competitors=48393")
            seen_vb = set()
            raw_vb = (vb_m.get("games") or [])[:3] + (vb_f.get("games") or [])[:3]
            raw_vb.sort(key=lambda x: x.get("startTime", ""), reverse=True)
            for g in raw_vb:
                gid = str(g.get("id", ""))
                if gid and gid not in seen_vb:
                    seen_vb.add(gid)
                    voleibol_matches.append(parse_365_nat(g, "voleibol", "Voleibol", "21727"))
                if len(voleibol_matches) >= 6:
                    break
        except Exception as vb_err:
            print("Aviso Voleibol Selección:", vb_err)

        # Balanced overview across ALL 4 Venezuelan national sports (2 Fútbol + 2 Baloncesto + 2 Béisbol + 2 Voleibol = 8)
        featured_nat = futbol_matches[:2] + baloncesto_matches[:2] + beisbol_matches[:2] + voleibol_matches[:2]

        v_stand = []
        for ch in (v_st.get("children") or [])[:1]:
            for e in (ch.get("standings") or {}).get("entries") or []:
                st = {s["name"]: s.get("displayValue", "0") for s in (e.get("stats") or [])}
                sv = {s["name"]: s.get("value", 99) for s in (e.get("stats") or [])}
                raw_n = (e.get("team") or {}).get("shortDisplayName") or (e.get("team") or {}).get("displayName", "")
                v_stand.append({
                    "rank": int(sv.get("rank", 99)),
                    "id": str((e.get("team") or {}).get("id", "")),
                    "name": translate_name(raw_n, COUNTRY_ES),
                    "logo": espn_logo(e.get("team") or {}),
                    "pj": st.get("gamesPlayed", "0"),
                    "dg": st.get("pointDifferential", "0"),
                    "pts": st.get("points", "0"),
                })
        v_stand.sort(key=lambda r: r["rank"])

        out["vinotinto"] = {
            "spotlight": {
                "name": "Las Vinotintos · Selecciones Nacionales",
                "subtitle": "Selecciones mayores de Venezuela en acción: Fútbol (Masc. y Fem.), Baloncesto FIBA, Béisbol y Voleibol",
                "logo": "https://a.espncdn.com/i/teamlogos/countries/500/ven.png",
                "category": "Fútbol · Baloncesto · Béisbol · Voleibol",
                "confed": "Solo Categoría Absoluta",
            },
            "matches": featured_nat,
            "bySport": {
                "futbol": futbol_matches,
                "baloncesto": baloncesto_matches,
                "beisbol": beisbol_matches,
                "voleibol": voleibol_matches,
            },
            "standings": v_stand,
        }
    except Exception as err:
        print("Aviso Vinotinto:", err)

    out_path = os.path.join(DATA_DIR, "deportes.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(
        f"Synced sports -> {out_path} | FUTVE:{len(out.get('futve',{}).get('matches',[]))} "
        f"LVBP:{len(out.get('lvbp',{}).get('games',[]))} SPB:{len(out.get('spb',{}).get('matches',[]))} "
        f"Selecciones:{len(out.get('vinotinto',{}).get('matches',[]))}"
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
    likes = None

    def walk(obj):
        nonlocal followers, likes
        if isinstance(obj, dict):
            if "followerCount" in obj and followers is None:
                followers = obj.get("followerCount")
            if "heartCount" in obj and likes is None:
                likes = obj.get("heartCount")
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
        "followers": fmt_n(followers) or "47.7K",
        "likes": fmt_n(likes) or "486.8K",
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "clips": clips,
    }
    with open(os.path.join(DATA_DIR, "tiktok.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"Synced {len(clips)} newest TikToks ({payload['followers']} followers, {payload['likes']} likes) -> assets/data/tiktok.json")


if __name__ == "__main__":
    sync_tiktok()
