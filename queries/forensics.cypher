// Run vector retrieval, bind the returned IDs, then traverse recorded citations.
// $embedding is a 64-dimension lexical hash vector, explicitly not a semantic model.
MATCH (s:SocialPost)
RETURN s.id AS id, s.text AS text,
       vector.similarity.cosine(s.embedding, vector($embedding, 64, FLOAT32)) AS score
ORDER BY score DESC LIMIT 2;

MATCH (d:Decision)-[:INFLUENCED_BY*0..2]->(origin:Decision)-[:SEEDED_BY]->(s:SocialPost)
WHERE s.id IN $ids AND d.group='networked'
RETURN DISTINCT d.id AS decision, origin.id AS origin, s.id AS seed,
       d.round AS round, d.archetype AS archetype
LIMIT 200;
