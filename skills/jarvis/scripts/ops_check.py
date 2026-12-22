#!/usr/bin/env python3
"""One-shot health check of the user's Claude-run systems.

usage: ops_check.py [--config FILE] [--json]

For each repo in config.json (repo must be attached to the session for the
GitHub API): latest run of every workflow (failed / cancelled), workflows
that have not succeeded within their stale_hours, open PRs waiting longer
than pr_wait_hours, open issues. For each site: HTTP status and time.
Prints a short report; exit 0 = all OK, 1 = something needs attention,
2 = could not run. Stdlib + the `gh` CLI only.
"""
import argparse, json, os, subprocess, sys, time, urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))


def gh(path):
    p = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=60)
    if p.returncode:
        raise RuntimeError((p.stdout + p.stderr).strip().splitlines()[0][:160] if (p.stdout + p.stderr).strip() else "gh failed")
    return json.loads(p.stdout)


def age_h(ts):
    return (datetime.now(timezone.utc) - datetime.fromisoformat(ts.replace("Z", "+00:00"))).total_seconds() / 3600


def check_repo(r, pr_wait):
    name, out = r["name"], {"repo": r["name"], "alerts": [], "info": []}
    try:
        runs = gh(f"repos/{name}/actions/runs?per_page=100")["workflow_runs"]
    except Exception as e:
        out["alerts"].append(f"GitHub API unavailable ({e}). Attach the repo with add_repo access push.")
        return out
    latest, last_ok = {}, {}
    for w in runs:  # newest first
        n = w["name"]
        if w["status"] != "completed":
            continue
        latest.setdefault(n, w)
        if w["conclusion"] == "success":
            last_ok.setdefault(n, w)
    for n, w in sorted(latest.items()):
        if w["conclusion"] not in ("success", "skipped", "neutral"):
            out["alerts"].append(f"workflow '{n}' last run {w['conclusion']} {age_h(w['updated_at']):.1f}h ago: {w['html_url']}")
    for n, lim in r.get("stale_hours", {}).items():
        ok = last_ok.get(n)
        if not ok:
            out["alerts"].append(f"workflow '{n}': no success in the last 100 runs")
        elif age_h(ok["updated_at"]) > lim:
            out["alerts"].append(f"workflow '{n}': last success {age_h(ok['updated_at']):.1f}h ago (limit {lim}h)")
    out["info"].append(f"{len(latest)} workflows, last run {min((age_h(w['updated_at']) for w in latest.values()), default=0):.1f}h ago")
    try:
        prs = gh(f"repos/{name}/pulls?state=open&per_page=50")
        for p in prs:
            a = age_h(p["created_at"])
            line = f"PR #{p['number']} {p['title'][:70]} ({a:.0f}h{', draft' if p.get('draft') else ''})"
            (out["alerts"] if a > pr_wait else out["info"]).append("waiting for approval: " + line if a > pr_wait else line)
        iss = [i for i in gh(f"repos/{name}/issues?state=open&per_page=50") if "pull_request" not in i]
        for i in iss[:8]:
            out["info"].append(f"issue #{i['number']} {i['title'][:70]} ({age_h(i['updated_at']):.0f}h since update)")
        if len(iss) > 8:
            out["info"].append(f"... {len(iss) - 8} more open issues")
    except Exception as e:
        out["info"].append(f"PR/issue read failed: {e}")
    return out


def check_site(url):
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (ops check)"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            code = resp.status
    except urllib.error.HTTPError as e:
        code = e.code
    except Exception as e:
        msg = str(e)
        if "403" in msg or "Tunnel" in msg:
            return {"site": url, "ok": None, "note": "not checked: host blocked from this machine"}
        return {"site": url, "ok": False, "note": msg[:120]}
    ms = int((time.time() - t0) * 1000)
    return {"site": url, "ok": 200 <= code < 400 and ms < 10000, "note": f"HTTP {code}, {ms} ms"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.path.join(HERE, "..", "config.json"))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        cfg = json.load(open(a.config, encoding="utf-8"))
    except Exception as e:
        print(f"cannot read config: {e}", file=sys.stderr); sys.exit(2)
    repos = [check_repo(r, cfg.get("pr_wait_hours", 24)) for r in cfg.get("repos", [])]
    sites = [check_site(u) for u in cfg.get("sites", [])]
    n_alert = sum(len(r["alerts"]) for r in repos) + sum(s["ok"] is False for s in sites)
    if a.json:
        print(json.dumps({"alerts": n_alert, "repos": repos, "sites": sites}, ensure_ascii=False)); sys.exit(1 if n_alert else 0)
    now = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    print(f"OPS CHECK {now}: {'ALL OK' if not n_alert else f'{n_alert} ALERT(S)'}")
    for r in repos:
        print(f"[{r['repo']}]")
        for x in r["alerts"]:
            print("  ! " + x)
        for x in r["info"]:
            print("  - " + x)
    print("[sites]")
    for s in sites:
        mark = {True: "  - OK  ", False: "  ! DOWN", None: "  ~ skip"}[s["ok"]]
        print(f"{mark} {s['site']}  {s['note']}")
    sys.exit(1 if n_alert else 0)


if __name__ == "__main__":
    main()
