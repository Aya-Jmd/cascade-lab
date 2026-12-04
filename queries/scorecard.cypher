// These are the actual forms used by the application.
MATCH (d:Decision)
RETURN d.group AS cohort, d.round AS round, avg(d.p_yes) AS p_yes, count(d) AS n
ORDER BY round;

MATCH (d:Decision)<-[:INFLUENCED_BY]-(other:Decision)
RETURN d.id AS id, d.archetype AS archetype, count(other) AS citations
ORDER BY citations DESC LIMIT 5;

MATCH (d:Decision), (o:Outcome)
RETURN d.archetype AS archetype, d.group AS cohort, avg(d.brier) AS brier,
       avg(CASE WHEN (d.p_yes >= 0.5) = (o.y = 1) THEN 1.0 ELSE 0.0 END) AS hit_rate,
       count(*) AS n
ORDER BY brier;
