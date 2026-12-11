from __future__ import annotations

import base64
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen

from .models import PERSONAS, embedding


# Same statement as queries/hidden_influence.cypher (pinned by a test).
HIDDEN_INFLUENCE = """
MATCH (d:Decision {group:'networked', round:3})
      -[:INFLUENCED_BY*0..2]->(origin:Decision)-[:SEEDED_BY]->(s:SocialPost)
RETURN s.id AS seed, s.author AS author,
       count(DISTINCT d) AS final_AIs_reached,
       count(DISTINCT CASE WHEN origin.id = d.id THEN d.id END) AS cite_it_directly
ORDER BY final_AIs_reached DESC, cite_it_directly
"""


class Graph:
    """One graph owner: embedded by default; Bolt writes + HTTP reads in server mode."""

    def __init__(self, path=None, *, bolt=None, http=None, auth=None, read_only=False):
        self.connection = None
        self.driver = None
        self.http = http
        self.auth = auth
        if bolt:
            if read_only:
                raise ValueError('Read-only cartridge inspection uses embedded Relate')
            from neo4j import GraphDatabase
            self.driver = GraphDatabase.driver(bolt, auth=auth)
            self.driver.verify_connectivity()
        else:
            import relate
            if path != ":memory:" and not read_only:
                Path(path).parent.mkdir(parents=True, exist_ok=True)
            self.connection = relate.connect(str(path), read_only=read_only)
            self.connection.autocommit = True

    def query(self, statement, parameters=None, *, write=False):
        parameters = parameters or {}
        if self.connection:
            return list(self.connection.execute(statement, parameters))
        if self.http and not write:
            token = base64.b64encode(f"{self.auth[0]}:{self.auth[1]}".encode()).decode()
            request = Request(self.http.rstrip("/") + "/db/neo4j/query/v2", data=json.dumps({"statement": statement, "parameters": parameters}).encode(),
                              headers={"Authorization": f"Basic {token}", "Content-Type": "application/json", "Accept": "application/json"})
            with urlopen(request, timeout=30) as r:
                result = json.load(r)
            if result.get("errors"):
                raise RuntimeError(str(result["errors"]))
            data = result["data"]
            return [dict(zip(data["fields"], values)) for values in data["values"]]
        records, _, _ = self.driver.execute_query(statement, parameters_=parameters)
        return [r.data() for r in records]

    def close(self):
        if self.connection:
            self.connection.close()
        if self.driver:
            self.driver.close()

    def ingest(self, snapshot, decisions, judge, *, run_id, provenance):
        q = lambda s, p=None: self.query(s, p, write=True)
        for label in ["Market", "Persona", "Round", "Decision", "SocialPost", "Source", "Judge", "Run", "Rumour"]:
            q(f"CREATE CONSTRAINT {label.lower()}_id IF NOT EXISTS FOR (n:{label}) REQUIRE n.id IS UNIQUE")
        m = snapshot["market"]
        q("CREATE (m:Market {id:$id, slug:$slug, question:$question, yes_price:$yes_price, snapshot_at:$snapshot_at, end_date:$end_date, closed:$closed, snapshot_sha256:$sha})",
          {"id": m["slug"], "slug": m["slug"], "question": m["question"], "yes_price": m["yes_price"], "snapshot_at": snapshot["snapshot_at"], "end_date": m.get("endDate") or "", "closed": m["closed"], "sha": snapshot["snapshot_sha256"]})
        q("CREATE (:Run {id:$id, provenance:$provenance})", {"id": run_id, "provenance": provenance})
        q("CREATE (:Rumour {id:'rumour', text:$text})", {"text": snapshot.get("rumour", "")})
        q("MATCH (r:Rumour), (m:Market) CREATE (r)-[:ABOUT]->(m)")
        for post in snapshot["posts"]:
            q("CREATE (s:SocialPost {id:$id, text:$text, url:$url, platform:$platform, author:$author, embedding:vector($embedding, 64, FLOAT32)})",
              {**post, "author": post.get("author", ""), "embedding": embedding(post["text"])})
        for group in ("control", "networked"):
            for p in PERSONAS:
                q("CREATE (:Persona {id:$id, persona:$persona, name:$name, archetype:$archetype, group:$group, reasoning_pattern:$reasoning_pattern, evidence_focus:$evidence_focus})",
                  {"id": f"{group}-{p['id']}", "persona": p["id"], "name": p["name"], "archetype": p["archetype"], "group": group,
                   "reasoning_pattern": p.get("reasoning_pattern", p["brief"]), "evidence_focus": p.get("evidence_focus", "")})
        for n in range(4):
            q("CREATE (:Round {id:$id, n:$n})", {"id": f"r{n}", "n": n})
        for d in decisions:
            q("CREATE (:Decision {id:$id, persona:$persona, archetype:$archetype, group:$group, round:$round, model:$model, requested_model:$requested_model, runtime_model_verified:$runtime_verified, provider_run_ref:$provider_run_ref, action:$action, p_yes:$p_yes, confidence:$confidence, rationale:$rationale, embedding:vector($embedding, 64, FLOAT32)})",
              {**d, "id": d["decision_id"], "embedding": embedding(d["rationale"]), "requested_model":d.get("requested_model",d["model"]),
               "runtime_verified":d.get("runtime_model_verified",False), "provider_run_ref":d.get("provider_run_ref") or d.get("antinuous_run_ref","")})
            q("MATCH (p:Persona {id:$pid}), (d:Decision {id:$id}), (r:Round {id:$rid}), (m:Market) CREATE (p)-[:DECIDED]->(d), (d)-[:IN_ROUND]->(r), (d)-[:ABOUT]->(m)",
              {"pid": f"{d['group']}-{d['persona']}", "id": d["decision_id"], "rid": f"r{d['round']}"})
            for seed in d["cited_seed_ids"]:
                q("MATCH (d:Decision {id:$id}), (s:SocialPost {id:$seed}) CREATE (d)-[:SEEDED_BY {inferred:false}]->(s)", {"id": d["decision_id"], "seed": seed})
            for url in d["sources"]:
                q("MERGE (s:Source {id:$url}) SET s.url=$url", {"url": url})
                q("MATCH (d:Decision {id:$id}), (s:Source {id:$url}) CREATE (d)-[:CITES]->(s)", {"id": d["decision_id"], "url": url})
        # All rows exist before any peer edge can be created.
        for d in decisions:
            for peer in d["cited_decision_ids"]:
                q("MATCH (d:Decision {id:$id}), (p:Decision {id:$peer}) CREATE (d)-[:INFLUENCED_BY {inferred:false}]->(p)", {"id": d["decision_id"], "peer": peer})
        q("CREATE (:Judge {id:'judge', judge_model:$model, requested_model:$requested_model, runtime_model_verified:$runtime_verified, final_p_yes:$p_yes, call:$call, rationale:$rationale})",
          {**judge,"requested_model":judge.get("requested_model",judge["model"]),"runtime_verified":judge.get("runtime_model_verified",False)})
        q("MATCH (j:Judge), (m:Market) CREATE (j)-[:ABOUT]->(m)")
        q("MATCH (j:Judge), (d:Decision {group:'networked', round:3}) CREATE (j)-[:WEIGHED]->(d)")
        resolved = snapshot.get("outcome")
        if resolved and resolved.get("resolved"):
            q("CREATE (:Outcome {winner:$winner, y:$y, provenance:$provenance})", {**resolved, "provenance": snapshot["provenance"]})
            q("MATCH (m:Market), (o:Outcome) CREATE (m)-[:RESOLVED_AS]->(o)")
            q("MATCH (d:Decision), (o:Outcome) SET d.brier=(d.p_yes-o.y)^2")
            q("MATCH (j:Judge), (o:Outcome) SET j.brier=(j.final_p_yes-o.y)^2")

    def scorecard(self):
        averages = self.query("MATCH (d:Decision) RETURN d.group AS cohort, d.round AS round, avg(d.p_yes) AS p_yes, count(d) AS n ORDER BY round")
        control = next(r["p_yes"] for r in averages if r["cohort"] == "control")
        rounds = [r for r in averages if r["cohort"] == "networked"]
        swarm = next(r["p_yes"] for r in rounds if r["round"] == 3)
        flips = self.query("MATCH (p:Persona {group:'networked'})-[:DECIDED]->(a:Decision), (p)-[:DECIDED]->(b:Decision) WHERE b.round=a.round+1 AND (a.p_yes >= 0.5) <> (b.p_yes >= 0.5) RETURN p.archetype AS archetype, count(*) AS flips")
        centrality = self.query("MATCH (d:Decision)<-[:INFLUENCED_BY]-(other:Decision) RETURN d.id AS id, d.archetype AS archetype, count(other) AS citations ORDER BY citations DESC LIMIT 5")
        types = self.query("MATCH (d:Decision {group:'networked', round:3}) RETURN d.archetype AS archetype, avg(d.p_yes) AS p_yes, count(*) AS n")
        lift = swarm-control
        all_flips = sum(r["flips"] for r in flips)
        sentiment_flips = sum(r["flips"] for r in flips if r["archetype"] == "sentiment")
        spread = max(r["p_yes"] for r in types)-min(r["p_yes"] for r in types)
        if abs(lift) >= .15 and (spread > .2 or sentiment_flips/max(1, all_flips) > .6):
            verdict = "FRAGILE CASCADE"
        elif spread < .12:
            verdict = "CROSS-TYPE CONSENSUS"
        else:
            verdict = "POLARISED STALEMATE"
        return {"market": self.query("MATCH (m:Market) RETURN m.yes_price AS p_yes")[0]["p_yes"], "control": control, "swarm": swarm,
                "herding_lift": lift, "rounds": rounds, "types": types, "flips": flips, "centrality": centrality, "verdict": verdict,
                "judge": self.query("MATCH (j:Judge) RETURN j.final_p_yes AS p_yes, j.judge_model AS model, j.call AS call, j.rationale AS rationale")[0],
                "interpretation": "Peer-effect contrast in this simulation; not an identified real-world causal effect or a calibrated price forecast."}

    def evidence_audit(self):
        """Count unique final-decision/seed reach, never paths or independent sources."""
        finals = self.query("MATCH (d:Decision {group:'networked', round:3}) RETURN d.id AS id")
        seeds = self.query("MATCH (s:SocialPost) RETURN s.id AS id")
        paths = self.query("MATCH (d:Decision {group:'networked', round:3})-[:INFLUENCED_BY*0..2]->(origin:Decision)-[:SEEDED_BY]->(s:SocialPost) RETURN DISTINCT d.id AS decision, s.id AS seed, origin.id=d.id AS direct")
        footprint = {row['id']: set() for row in finals}
        direct = {row['id']: set() for row in finals}
        for row in paths:
            footprint[row['decision']].add(row['seed'])
            if row['direct']:
                direct[row['decision']].add(row['seed'])
        seed_rows = [{'id': s['id'], 'reach': sum(s['id'] in values for values in footprint.values()),
                      'direct': sum(s['id'] in values for values in direct.values())} for s in seeds]
        seed_rows.sort(key=lambda s: (-s['reach'], s['id']))
        values = list(footprint.values())
        pairs = [(a, b) for i, a in enumerate(values) for b in values[i+1:]]
        return {'final_decisions': len(finals), 'seeds': seed_rows,
                'with_seed_path': sum(bool(v) for v in values),
                'without_seed_path': sum(not v for v in values),
                'inherited_only': sum(bool(footprint[k]) and not direct[k] for k in footprint),
                'shared_seed_pairs': sum(bool(a & b) for a, b in pairs), 'total_pairs': len(pairs),
                'interpretation': 'Unique final-decision pairs sharing at least one recorded seed path, up to two peer hops. Repeated paths count once. Shared seeds indicate overlap, not independent corroboration or proven causation. Market context and uncited reasoning are outside this seed-path measure.'}

    def check_consensus(self):
        """How much of the final agreement is visible from direct citations, and what stands behind it."""
        rows = sorted(self.query(HIDDEN_INFLUENCE), key=lambda r: (-(r['final_AIs_reached']-r['cite_it_directly']), -r['final_AIs_reached'], r['seed']))
        answers = self.query("MATCH (d:Decision {group:'networked', round:3}) RETURN count(d) AS n, sum(CASE WHEN d.p_yes >= 0.5 THEN 1 ELSE 0 END) AS yes")[0]
        audit = self.evidence_audit()
        direct, reached = sum(r['cite_it_directly'] for r in rows), sum(r['final_AIs_reached'] for r in rows)
        path = None
        if rows and rows[0]['final_AIs_reached'] > rows[0]['cite_it_directly']:
            path = self.query("MATCH path=(d:Decision {group:'networked', round:3})-[:INFLUENCED_BY*1..2]->(:Decision)-[:SEEDED_BY]->(s:SocialPost {id:$id}) RETURN [n IN nodes(path) | n.id] AS ids ORDER BY size(ids), ids LIMIT 1", {'id': rows[0]['seed']})[0]['ids']
        return {'question': self.query('MATCH (m:Market) RETURN m.question AS q')[0]['q'],
                'final_answers': answers['n'], 'answers_leaning_yes': answers['yes'], 'answers_leaning_no': answers['n']-answers['yes'],
                'source_links_cited_directly': direct, 'source_links_including_other_AIs': reached,
                'hidden_share': round(1-direct/reached, 4) if reached else None,
                'answer_pairs_sharing_a_source': audit['shared_seed_pairs'], 'answer_pairs': audit['total_pairs'],
                'sources': rows, 'example_hidden_path': path,
                'interpretation': 'Citations are reported by the AIs. Shared sources show overlap and recorded influence, not causation, and agreement that rests on the same sources is not independent corroboration.'}

    def network(self):
        decisions = self.query("MATCH (d:Decision) RETURN d.id AS id, d.persona AS persona, d.archetype AS archetype, d.group AS cohort, d.round AS round, d.p_yes AS p_yes, d.rationale AS text, d.model AS model, d.runtime_model_verified AS runtime_model_verified, d.confidence AS confidence ORDER BY round, id")
        posts = self.query("MATCH (s:SocialPost) RETURN s.id AS id, s.text AS text, s.platform AS platform, s.url AS url, s.author AS author")
        edges = self.query("MATCH (d:Decision)-[r:INFLUENCED_BY|SEEDED_BY]->(n) RETURN d.id AS source, n.id AS target, type(r) AS type, r.inferred AS inferred")
        markets = self.query("MATCH (m:Market) RETURN m.id AS id, m.slug AS slug, m.question AS question, m.yes_price AS yes_price, m.snapshot_at AS snapshot_at, m.end_date AS end_date, m.closed AS closed")
        judges = self.query("MATCH (j:Judge) RETURN j.id AS id, j.judge_model AS model, j.requested_model AS requested_model, j.runtime_model_verified AS runtime_model_verified, j.final_p_yes AS p_yes, j.call AS call, j.rationale AS rationale")
        outcomes = self.query("MATCH (o:Outcome) RETURN o.y AS y, o.winner AS winner, o.source AS source, o.checked_at AS checked_at")
        weighed = self.query("MATCH (j:Judge)-[r:WEIGHED]->(d:Decision) RETURN j.id AS source, d.id AS target, type(r) AS type")
        return {
            "nodes": decisions,
            "posts": posts,
            "edges": edges,
            "market": markets[0] if markets else None,
            "judge": judges[0] if judges else None,
            "outcome": outcomes[0] if outcomes else None,
            "weighed": weighed,
        }

    def trace(self, question):
        # Lexical vector retrieval and Cypher traversal are executed in Relate.
        lowered=question.lower()
        matches=[(lowered.find(word),kind) for kind,words in {'fundamentals':['fundamentals','analyst','quant'],'sentiment':['sentiment'],'contrarian':['contrarian','skeptic']}.items() for word in words if word in lowered]
        kind=min(matches)[1] if matches else ''
        round_match=re.search(r'\bround\s*([123])\b',lowered)
        round_n=int(round_match.group(1)) if round_match else 0
        flips=bool(re.search(r'\bflip(?:ped|s)?\b',lowered))
        limit=30 if kind or round_n or flips else 2
        hits = self.query(f"MATCH (s:SocialPost) RETURN s.id AS id, s.text AS text, vector.similarity.cosine(s.embedding, vector($embedding, 64, FLOAT32)) AS score ORDER BY score DESC LIMIT {limit}", {"embedding": embedding(question)})
        if not hits:
            return {"ids": [], "hits": [], "chains": [], "answer": "No seed posts exist in this snapshot; no seed influence chain can be established."}
        rows = self.query("MATCH path=(d:Decision)-[:INFLUENCED_BY*0..2]->(origin:Decision)-[:SEEDED_BY]->(s:SocialPost) WHERE s.id IN $ids AND d.group='networked' AND ($kind='' OR d.archetype=$kind) AND ($round=0 OR d.round=$round) OPTIONAL MATCH (prior:Decision {group:'networked'}) WHERE prior.persona=d.persona AND prior.round=d.round-1 WITH d,origin,s,path,prior WHERE $flips=false OR (prior.id IS NOT NULL AND (prior.p_yes>=0.5)<>(d.p_yes>=0.5)) RETURN DISTINCT d.id AS decision, origin.id AS origin, s.id AS seed, d.round AS round, d.archetype AS archetype, [node IN nodes(path) | node.id] AS path LIMIT 200", {"ids":[h['id'] for h in hits],"kind":kind,"round":round_n,"flips":flips})
        ids = sorted({v for r in rows for v in r['path']})
        scope=(' '+kind if kind else '')+(f' round-{round_n}' if round_n else '')+(' threshold-flipping' if flips else '')
        return {"ids":ids,"hits":hits,"chains":rows,"filters":{"archetype":kind or None,"round":round_n or None,"flips_only":flips},"answer":f"{len({r['decision'] for r in rows})}{scope} decisions connect to seed evidence through recorded citation paths. Citations establish reported influence, not causation. Retrieval uses lexical hash vectors; type, round and flip filters are explicit graph constraints."}

    def rankings(self):
        return self.query("MATCH (d:Decision), (o:Outcome) WITH d, o RETURN d.archetype AS archetype, d.group AS cohort, avg(d.brier) AS brier, avg(CASE WHEN (d.p_yes >= 0.5) = (o.y = 1) THEN 1.0 ELSE 0.0 END) AS hit_rate, count(*) AS n ORDER BY brier")

    def record_outcome(self, resolved):
        if resolved.get('resolved') is not True or type(resolved.get('y')) is not int or resolved['y'] not in (0,1):
            raise ValueError('Only a confirmed binary outcome can be scored')
        existing=self.query('MATCH (o:Outcome) RETURN o.y AS y')
        if existing and any(r['y']!=resolved['y'] for r in existing):
            raise ValueError('Outcome conflicts with the recorded resolution')
        if not existing:
            self.query('CREATE (:Outcome {y:$y,winner:$winner,source:$source,checked_at:$checked_at})',resolved,write=True)
            self.query('MATCH (m:Market),(o:Outcome) CREATE (m)-[:RESOLVED_AS]->(o)',write=True)
        self.query('MATCH (d:Decision),(o:Outcome) SET d.brier=(d.p_yes-o.y)^2',write=True)
        self.query('MATCH (j:Judge),(o:Outcome) SET j.brier=(j.final_p_yes-o.y)^2',write=True)

    def export(self):
        market = self.query("MATCH (m:Market) RETURN m.slug AS slug, m.snapshot_at AS snapshot_at, m.snapshot_sha256 AS snapshot_sha256, m.end_date AS end_date")[0]
        rows = self.query("MATCH (d:Decision) RETURN d.id AS id, d.p_yes AS p_yes, d.model AS model, d.group AS cohort, d.round AS round ORDER BY id")
        judge = self.query("MATCH (j:Judge) RETURN j.final_p_yes AS p_yes, j.judge_model AS model, j.call AS call")[0]
        for r in rows + [judge]:
            r["p_yes_ppm"] = round(r.pop("p_yes") * 1_000_000)
        return {"schema_version": 1, "market": market, "decisions": rows, "judge": judge,
                "provenance": self.query("MATCH (r:Run) RETURN r.provenance AS provenance")[0]["provenance"]}
