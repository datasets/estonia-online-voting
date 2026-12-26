"""Build Estonia's online and paper votes by election, party and municipality from the State Electoral Office's
open data (CC BY 4.0), the only source used.

2013 to 2019 come from the zip files on www.valimised.ee; later elections from opendata.valimised.ee/api.
Elections already in data/ are kept as they are, except the newest one, which is read again to pick up corrections.
A new election is added once every polling station and the online votes are counted and two weeks have passed.

Run: python3 scripts/build.py [--all] [--cache DIR]
  --all    read every election again (about 360 files; the server is slow, allow an hour)
  --cache  keep downloads in DIR and reuse them
Standard library only.
"""
import argparse
import csv
import datetime
import gzip
import io
import json
import re
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://opendata.valimised.ee/api"
ZIPS = "https://www.valimised.ee/sites/default/files/uploads/misc/{}_election_result_data.zip"
UA = {"User-Agent": "DataHub (+https://datahub.io)", "Accept-Encoding": "gzip"}
TYPES = {"RK": "Parliamentary", "KOV": "Local", "EP": "European"}
# The zip files do not give the election date
OLD = {"KOV2013": "2013-10-20", "EP2014": "2014-05-25", "RK2015": "2015-03-01",
       "KOV2017": "2017-10-15", "RK2019": "2019-03-03", "EP2019": "2019-05-26"}
TALLINN = "0784"
INDEPENDENT, LISTS = "Independent candidates", "Local lists"
# The source's names, lower case, and ours. A party not listed keeps the source's name.
PARTIES = {
    "eesti reformierakond": "Reform Party",
    "eesti keskerakond": "Centre Party",
    "eesti konservatiivne rahvaerakond": "EKRE (Conservative People's Party)",
    "ekre - eesti konservatiivne rahvaerakond": "EKRE (Conservative People's Party)",
    "erakond isamaa ja res publica liit": "Isamaa",
    "isamaa erakond": "Isamaa",
    "sotsiaaldemokraatlik erakond": "Social Democratic Party",
    "erakond eesti 200": "Estonia 200",
    "erakond eestimaa rohelised": "Greens",
    "eesti vabaerakond": "Free Party",
    "eestimaa ühendatud vasakpartei": "United Left Party",
    "elurikkuse erakond": "Biodiversity Party",
    "eesti tulevikuerakond": "Party for the Future",
    "erakond parempoolsed": "Parempoolsed (Right-wingers)",
    "rahva ühtsuse erakond": "People's Unity Party",
    "eesti iseseisvuspartei": "Independence Party",
    "eesti rahvuslased ja konservatiivid": "Estonian Nationalists and Conservatives",
    "koos organisatsioon osutab suveräänsusele": "KOOS",
    "üksikkandidaat": INDEPENDENT,
    "üksikkandidaadid": INDEPENDENT,
    "valimisliidud": LISTS,
}


def english(name):
    return PARTIES.get(re.sub(r"\s+", " ", name).strip().lower(), name.strip())


def num(s):
    return int((s or "").strip() or 0)


def pct(part, whole):
    return round(100 * part / whole, 1) if whole else None


def tree(data):
    root = ET.fromstring(data)
    for e in root.iter():
        e.tag = e.tag.split("}")[-1]
    return root


def cells(node):
    return {c.findtext("name"): c.findtext("value") for c in node.iter("votesDistributionCell")}


class Source:
    def __init__(self, cache):
        self.cache = Path(cache) if cache else None

    def get(self, url):
        kept = self.cache and self.cache / re.sub(r"^https://[^/]+/", "", url).replace("/", "_")
        if kept and kept.exists():
            return kept.read_bytes()
        for attempt in range(5):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                    data = r.read()
                    if r.headers.get("Content-Encoding") == "gzip":
                        data = gzip.decompress(data)
                break
            except urllib.error.HTTPError as err:
                if err.code < 500 or attempt == 4:
                    raise  # a refusal is an answer: do not retry it
            except OSError:
                if attempt == 4:
                    raise
            time.sleep(10)
        time.sleep(0.2)
        if kept:
            self.cache.mkdir(parents=True, exist_ok=True)
            kept.write_bytes(data)
        return data


def counties_from(root, out):
    """Municipality code -> county name, from a participation file's tree."""
    for county in root.find("data").findall("adminUnit"):
        for unit in county.findall("childAdminUnits/adminUnit"):
            out[unit.findtext("code")] = (unit.findtext("name"), county.findtext("name").replace(" maakond", ""))


class Election:
    """One election's files, whichever of the two places they come from."""
    def __init__(self, src, code):
        self.code, self.kind = code, re.match("RK|KOV|EP", code)[0]
        if code in OLD:
            z = zipfile.ZipFile(io.BytesIO(src.get(ZIPS.format(code))))
            self.names, self.read, self.date = z.namelist(), z.read, OLD[code]
        else:
            self.names = [f["name"] for f in json.loads(src.get(f"{API}/{code}/"))]
            self.read = lambda n: src.get(f"{API}/{code}/{n}")
            self.date = tree(self.read("RESULTS.xml")).findtext("electionDate")
        assert self.date[:4] == code[-4:], (code, self.date)

    def one(self, pattern):
        found = [n for n in self.names if re.search(pattern, n)]
        assert len(found) == 1, (self.code, pattern, found)
        return tree(self.read(found[0]))

    def municipalities(self):
        for n in sorted(self.names):
            m = re.search(r"(?:PARISH|ELECTION_RESULT)_(\d{4})(?:_\d+)?\.xml$", n)
            if m:
                yield m[1], tree(self.read(n))


def ready(src, code):
    """A new election counts as finished when all stations and the online votes are in and two weeks have passed."""
    if not any(f["name"] == "RESULTS.xml" for f in json.loads(src.get(f"{API}/{code}/"))):
        return False
    root = tree(src.get(f"{API}/{code}/RESULTS.xml"))
    s = root.find(".//statistics")
    if s is None or not root.findtext("electionDate"):
        return False
    old = (datetime.date.today() - datetime.date.fromisoformat(root.findtext("electionDate"))).days >= 14
    return (old and num(s.findtext("votes")) > 0 and s.findtext("eVotesCounted") == "true"
            and s.findtext("confirmedPollingStationsCount") == s.findtext("totalPollingStationsCount"))


def build(src, code, places):
    el = Election(src, code)
    key = {"election_date": el.date, "election_type": TYPES[el.kind]}

    # Votes by municipality and party, adding up the candidates. In parliamentary and European elections the files give
    # Tallinn by city district, and the districts are added up into Tallinn. Their separate Tallinn file is left out: in
    # 2015 it repeats the districts and in 2014 it holds only votes from abroad.
    files = list(el.municipalities())
    codes = [c for c, _ in files]
    assert len(set(codes)) == len(codes) > 70, (code, len(codes))
    by_place, voted = defaultdict(lambda: [0, 0]), [0, 0, 0]
    if el.kind == "KOV" and code in OLD:
        counties_from(el.one("POSTELECTION_PARTICIPATION_INFO"), places)
    elif code not in OLD:
        meta = json.loads(el.read("metadata.json"))
        big = {g["ehak"]: g["name"].replace(" maakond", "") for g in meta["greaterMunicipalities"]}
        for m in meta["municipalities"]:
            # In 2025 one name carries a note on a merger: "Jõhvi vald (ühinevad Jõhvi vald ja Toila vald)"
            places[m["ehak"]] = (re.sub(r"\s*\(.*\)$", "", m["name"]), big[m["parentEhak"]])
    # The participation files list the two big cities apart from the counties; Lääne-Saare was formed in December 2014
    places.update({TALLINN: ("Tallinn", "Harju"), "0795": ("Tartu linn", "Tartu"), "0793": ("Tartu linn", "Tartu"),
                   "0433": ("Lääne-Saare vald", "Saare")})
    districts = [c for c, root in files if (root.findtext(".//adminUnitName") or "").endswith("linnaosa")]
    assert len(districts) == (0 if el.kind == "KOV" else 8), (code, districts)
    for c, root in files:
        if districts and c == TALLINN:
            continue
        place = TALLINN if c in districts else c
        for party in root.iter("party"):
            name = party.findtext("partyName") or party.findtext("name")
            for cand in party.iter("candidate"):
                v = cells(cand)
                total = v["R"] if el.kind == "KOV" else v["K"]
                assert num(total) >= num(v["E"]), (code, c, v)
                by_place[place, name][0] += num(total)
                by_place[place, name][1] += num(v["E"])
        for row in root.iter("participationRow"):
            if re.fullmatch("KOKKU" if code in OLD else r"R\d+", row.findtext("name")):  # since 2021 a row a district
                voted[0] += num(row.findtext("totalVotersInList"))
                voted[1] += num(row.findtext("votedCount"))
                voted[2] += num(row.findtext("eVotes"))
            elif row.findtext("name") == "E" and code in OLD:
                voted[2] += num(row.findtext("votedCount"))

    # Votes by party in the whole country, and the number of voters
    party = defaultdict(lambda: [0, 0])
    if el.kind == "KOV":
        if code == "KOV2013":
            nat = el.one("VOTING_RESULT_BY_PARTIES").find(".//partiesVotingResultInAdminUnit")
            official = {p.findtext("partyName"): num(p.findtext("givenVotesCount")) for p in nat.iter("partyVotes")}
            valid = num(nat.findtext("totalVotesInAdminUnit"))
        else:
            nat = el.one(r"(^|KOV2017_)RESULTS").find(".//resultsInAdminUnit")
            box = nat.find("parties") if nat.find("parties") is not None else nat.find("votesAndMandates")
            official = {p.findtext("name"): num(p.findtext("votesCount") or p.findtext("votes")) for p in box}
            valid = num(nat.findtext("totalVotes") or nat.findtext("statistics/votes"))
        known = {english(n) for n in official}
        for (place, name), (v, e) in by_place.items():
            n = english(name)
            if n not in known and n != INDEPENDENT:
                n = LISTS
            party[n][0] += v
            party[n][1] += e
        for n, v in official.items():
            assert party[english(n)][0] == v, (code, n, v, party[english(n)])
        eligible, voters, online = voted
    else:
        nat = el.one("VOTING_RESULT_IN_COUNTIES").find(".//votingResult")
        stats = {s.findtext("name"): num(s.findtext("value")) for s in nat.iter("statisticsRow")}
        eligible, voters, online = (stats[k] for k in ("Valijaid", "Hääletanuid", "Elektrooniliselt hääletanuid"))
        valid = stats["Kehtivaid sedeleid"]
        for p in nat.findall(".//stateVotesDistributionByParties/party") or nat.findall("districts/district/votesDistributionByParties/party"):
            for cand in p.findall("candidates/candidate"):
                v = cells(cand)
                party[english(p.findtext("partyName"))][0] += num(v.get("Ringkond kokku") or v["Hääli kokku"])
                party[english(p.findtext("partyName"))][1] += num(v["E-hääled"])
    if code not in OLD:
        t = json.loads(el.read("total-voters.json"))["TOTAL"]
        assert abs(t["online-voters"] - online) <= 5 and abs(t["total-voters"] - voters) <= 5, (code, t, voted)
        eligible, voters, online = t["eligible-voters"], t["total-voters"], t["online-voters"]
    votes, evotes = (sum(p[i] for p in party.values()) for i in (0, 1))
    assert votes == valid, (code, votes, valid)
    assert 0 <= online - evotes < 0.005 * online and 0 <= voters - votes < 0.02 * voters, (code, online, evotes, voters, votes)
    local = [sum(p[i] for p in by_place.values()) for i in (0, 1)]
    # Votes from abroad and, since 2023, paper votes cast outside the voter's own district are counted by district, not by
    # municipality, so in parliamentary and European elections the municipalities add up to a little less than the country
    assert 0 <= votes - local[0] < 0.05 * votes and 0 <= evotes - local[1] < 0.03 * evotes, (code, votes, evotes, local)

    e_rows = [{**key, "eligible_voters": eligible, "voters": voters, "turnout_pct": pct(voters, eligible),
               "online_voters": evotes, "paper_voters": voters - evotes, "online_share_pct": pct(evotes, voters)}]
    p_rows = [{**key, "party": n, "votes": v, "online_votes": e, "paper_votes": v - e, "online_share_pct": pct(e, v),
               "share_of_all_votes_pct": pct(v, votes), "share_of_online_votes_pct": pct(e, evotes),
               "share_of_paper_votes_pct": pct(v - e, votes - evotes)}
              for n, (v, e) in sorted(party.items(), key=lambda x: (-x[1][0], x[0]))]
    merged = defaultdict(lambda: [0, 0])
    for (place, name), (v, e) in by_place.items():
        for k in ((place, english(name)), (place, None)):
            merged[k][0] += v
            merged[k][1] += e
    m_rows, mp_rows = [], []
    for (place, n), (v, e) in sorted(merged.items(), key=lambda x: (places[x[0][0]][1], places[x[0][0]][0], -x[1][0], x[0][1] or "")):
        row = {**key, "county": places[place][1], "municipality": places[place][0], "municipality_code": place}
        if n is None:
            m_rows.append({**row, "votes": v, "online_votes": e, "paper_votes": v - e, "online_share_pct": pct(e, v)})
        else:
            mp_rows.append({**row, "party": n, "votes": v, "online_votes": e, "paper_votes": v - e, "online_share_pct": pct(e, v)})
    return {"elections": e_rows, "votes-by-party": p_rows, "votes-by-municipality": m_rows,
            "votes-by-municipality-and-party": mp_rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--cache")
    args = ap.parse_args()
    src = Source(args.cache)
    data = ROOT / "data"
    old = {}
    if not args.all:
        for f in data.glob("*.csv"):
            with open(f, newline="") as fh:
                old[f.stem] = list(csv.DictReader(fh))
    have = {(r["election_date"][:4], r["election_type"]) for r in old.get("elections", [])}
    listed = [d["name"] for d in json.loads(src.get(f"{API}/")) if re.fullmatch(r"(RK|KOV|EP)_20\d\d", d["name"])]
    assert len(listed) >= 4, listed
    live = sorted((c for c in listed if ready(src, c)), key=lambda c: tree(src.get(f"{API}/{c}/RESULTS.xml")).findtext("electionDate"))
    label = lambda c: (c[-4:], TYPES[re.match("RK|KOV|EP", c)[0]])
    todo = [c for c in [*OLD, *live] if label(c) not in have or c == live[-1]]
    redo = {label(c) for c in todo}
    out, places = defaultdict(list), {}
    for name, rows in old.items():
        out[name] = [r for r in rows if (r["election_date"][:4], r["election_type"]) not in redo]
    for c in todo:
        for name, rows in build(src, c, places).items():
            out[name] += rows
        print("read", c)
    assert len(out["elections"]) == len(have | redo)
    data.mkdir(exist_ok=True)
    for name, rows in out.items():
        rows.sort(key=lambda r: r["election_date"])  # stable: keeps the order within an election
        with open(data / f"{name}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows({k: "" if v is None else v for k, v in r.items()} for r in rows)
        print(name, len(rows))


if __name__ == "__main__":
    main()
