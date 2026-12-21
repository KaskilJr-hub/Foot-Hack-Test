"""Mise à jour rapide des résultats (toutes les 30 min) : scores des matchs terminés depuis football-data.org (jeton gratuit FD_TOKEN).
Ne télécharge aucun historique : évalue les pronostics déjà figés dans predictions.json. Sans jeton, ne fait rien."""
import os, sys, json, datetime as dt
import update as U

def main():
    today = dt.date.today()
    jeton = os.environ.get("FD_TOKEN", "").strip()
    if not jeton and not U.SRC:
        print("Pas de jeton FD_TOKEN : scores rapides ignorés."); return
    a, b = (today - dt.timedelta(days=2)).isoformat(), (today + dt.timedelta(days=1)).isoformat()
    o = U.lire_json("fdorg_FIN.json", "https://api.football-data.org/v4/matches?dateFrom=%s&dateTo=%s&status=FINISHED" % (a, b), {"X-Auth-Token": jeton})
    if not o or not o.get("matches"): print("Aucun match terminé reçu."); return
    try: pred = json.load(open("predictions.json", encoding="utf-8"))
    except Exception: print("predictions.json absent : lancez d'abord la mise à jour quotidienne."); return
    # index : (ligue, nom) -> clé de pronostic ; seulement les pronostics qui connaissent leur ligue
    noms = {}
    for cle, p in pred.items():
        d, h, a_ = cle.split("|", 2)[0], cle.split("|")[1], cle.split("|")[2]
        if p.get("lg"): noms.setdefault(p["lg"], {})[h] = 1; noms[p["lg"]][a_] = 1
    rap = U.charger_rapides(); deja = {(x["date"], x["home"], x["away"]) for x in rap}
    try: suivi = json.load(open("suivi.json", encoding="utf-8"))
    except Exception: suivi = dict(matchs=[], derniere="", dernieres={})
    lignes = suivi.get("matchs", []); vus = {(l["date"], l["home"], l["away"]) for l in lignes}
    ajout = 0
    for m in o["matches"]:
        lg = U.COMPS_FD.get((m.get("competition") or {}).get("code"))
        sc = ((m.get("score") or {}).get("fullTime")) or {}
        if not lg or sc.get("home") is None or sc.get("away") is None or lg not in noms: continue
        ids = {(lg, n): n for n in noms[lg]}
        h = U.trouver((m["homeTeam"].get("name") or ""), ids); a_ = U.trouver((m["awayTeam"].get("name") or ""), ids)
        if not (h and a_): continue
        dm = dt.date.fromisoformat(m["utcDate"][:10])
        for k in (0, -1, 1):
            d = dm + dt.timedelta(days=k); cle = "%s|%s|%s" % (d.isoformat(), h, a_)
            if cle in pred: break
        else: continue
        if (d.isoformat(), h, a_) not in deja:
            rap.append(dict(date=d.isoformat(), lg=lg, home=h, away=a_, gh=sc["home"], ga=sc["away"]))
        if (d.isoformat(), h, a_) not in vus:
            lignes.append(U.fabriquer_ligne(lg, d, h, a_, sc["home"], sc["away"], {}, pred[cle])); ajout += 1
    if not ajout: print("Rien de nouveau."); return
    limite = (today - dt.timedelta(days=U.FENETRE)).isoformat()
    lignes = [l for l in lignes if l["date"] >= limite]
    nouveau = U.agreger(lignes, today, [])
    nouveau["derniere"] = max(suivi.get("derniere", ""), max(l["date"] for l in lignes))
    nouveau["dernieres"] = suivi.get("dernieres", {}); nouveau["rapide"] = dt.datetime.now(dt.timezone.utc).strftime("%d/%m %H:%M UTC")
    with open("suivi.json", "w", encoding="utf-8") as f: json.dump(nouveau, f, ensure_ascii=False, separators=(",", ":"))
    with open("rapides.json", "w", encoding="utf-8") as f: json.dump(rap[-400:], f, ensure_ascii=False)
    print("Scores rapides ajoutés :", ajout)

if __name__ == "__main__": main()
