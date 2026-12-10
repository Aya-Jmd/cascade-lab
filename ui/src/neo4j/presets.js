// Saved queries, colours and captions shown in Neo4j Browser.
export const FIRST_QUERY=`// How the most hidden source reached the final answers
MATCH (d:Decision {group:'networked', round:3})-[:INFLUENCED_BY*0..2]->(origin:Decision)-[:SEEDED_BY]->(s:SocialPost)
WITH s, count(DISTINCT d) AS reached, count(DISTINCT CASE WHEN origin.id = d.id THEN d.id END) AS direct
ORDER BY reached - direct DESC, reached DESC, s.id LIMIT 1
MATCH path=(:Decision {group:'networked', round:3})-[:INFLUENCED_BY*0..2]->(:Decision)-[:SEEDED_BY]->(s)
UNWIND relationships(path) AS link
WITH DISTINCT link
RETURN startNode(link) AS reader, link, endNode(link) AS cited`;

const favorite=(id,name,query)=>({id:'cascade-'+id,content:`// ${name}\n${query}`});
export const FAVORITES=[
 {id:'cascade-first',content:FIRST_QUERY.replace('// ','// 1. ')},
 favorite('hidden','2. Hidden influence: answers reached vs answers that cite the source',`MATCH (d:Decision {group:'networked', round:3})-[:INFLUENCED_BY*0..2]->(origin:Decision)-[:SEEDED_BY]->(s:SocialPost)
RETURN s.author AS source, s.text AS text, count(DISTINCT d) AS final_AIs_reached,
       count(DISTINCT CASE WHEN origin.id = d.id THEN d.id END) AS cite_it_directly
ORDER BY final_AIs_reached DESC, cite_it_directly`),
 favorite('flow','3. The whole discussion: sources and citations',`MATCH (d:Decision {group:'networked'})-[r:INFLUENCED_BY|SEEDED_BY]->(x) RETURN d, r, x`),
 favorite('peers','4. Who influenced whom',`MATCH (a:Decision)-[r:INFLUENCED_BY]->(b:Decision) RETURN a, r, b`),
 favorite('judge','5. How the judge decided',`MATCH (j:Judge)-[r:WEIGHED|ABOUT]->(x) OPTIONAL MATCH (x)-[o:RESOLVED_AS]->(y) RETURN j, r, x, o, y`),
 favorite('control','6. Answering alone vs after discussion',`MATCH (d:Decision) RETURN d.group AS cohort, d.round AS round, avg(d.p_yes) AS average_yes, min(d.p_yes) AS lowest, max(d.p_yes) AS highest ORDER BY round`),
 favorite('model','7. Data model: one example of each relationship',`MATCH (a)-[r]->(b) WITH type(r) AS kind, head(collect([a, r, b])) AS example RETURN example[0] AS from, example[1] AS link, example[2] AS to`),
 favorite('all','8. Every node and relationship',`MATCH (n) OPTIONAL MATCH (n)-[r]->() RETURN n, r`),
];

const colour=(color,border,text='#FFFFFF')=>({color,'border-color':border,'text-color-internal':text});
export const STYLE={
 'node.Decision':{...colour('#57C7E3','#23B3D7','#2A2C34'),diameter:'80px',caption:'{name}{persona} round {round}: {p_yes}'},
 'node.SocialPost':{...colour('#F79767','#F36924'),diameter:'80px',caption:'{name}{author}'},
 'node.Judge':{...colour('#C990C0','#B261A5'),diameter:'80px',caption:'{name}{call} {final_p_yes}'},
 'node.Market':{...colour('#4C8EDA','#2870C2'),diameter:'80px',caption:'{name}{question}'},
 'node.Outcome':{...colour('#8DCC93','#5DB665','#2A2C34'),diameter:'65px',caption:'{name}{winner}'},
 'node.Persona':{...colour('#ECB5C9','#DA7298','#2A2C34'),diameter:'65px',caption:'{name}'},
 'node.Source':{...colour('#D9C8AE','#C0A378','#2A2C34'),diameter:'50px',caption:'{name}{url}'},
 'node.Round':{...colour('#FFC454','#D7A013','#2A2C34'),diameter:'50px',caption:'{name}{id}'},
};
