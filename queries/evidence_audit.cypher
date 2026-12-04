// Unique final-decision/seed relationships, not path counts or independent sources.
// Multiple routes to the same seed must not inflate its reach.
MATCH (d:Decision {group:'networked', round:3})
      -[:INFLUENCED_BY*0..2]->(origin:Decision)-[:SEEDED_BY]->(s:SocialPost)
RETURN DISTINCT d.id AS decision, s.id AS seed, origin.id=d.id AS direct;
