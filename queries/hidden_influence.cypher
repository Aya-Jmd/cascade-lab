// For each source: how many of the 10 final answers it reaches through citations between AIs,
// and how many of those answers cite it themselves. The gap is influence that is invisible
// without following INFLUENCED_BY relationships.
MATCH (d:Decision {group:'networked', round:3})
      -[:INFLUENCED_BY*0..2]->(origin:Decision)-[:SEEDED_BY]->(s:SocialPost)
RETURN s.id AS seed, s.author AS author,
       count(DISTINCT d) AS final_AIs_reached,
       count(DISTINCT CASE WHEN origin.id = d.id THEN d.id END) AS cite_it_directly
ORDER BY final_AIs_reached DESC, cite_it_directly;
