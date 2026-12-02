-- VrikshaDB
-- PostgreSQL 16+; needs the pgcrypto extension for password hashing
-- queries.sql: the 12 retrieval queries of the Mid-Term Report

-- Q1. Species catalogue with family and IUCN status
-- Features: 2 inner joins; CASE expression; ORDER BY
SELECT s.species_id, s.scientific_name, s.common_name, f.family_name,
  cs.iucn_code AS status,
  CASE WHEN s.is_endemic THEN 'Yes' ELSE 'No' END AS endemic
FROM species s
JOIN plant_family f ON f.family_id = s.family_id
JOIN conservation_status cs ON cs.status_id = s.status_id
ORDER BY f.family_name, s.scientific_name;

-- Q2. Endangered trees of Karnataka in tropical wet evergreen forest (the flagship query)
-- Features: 5 inner joins across 6 tables; IN list; DISTINCT; ORDER BY
SELECT DISTINCT s.common_name, s.scientific_name, cs.iucn_code, cs.category_name
FROM species s
JOIN conservation_status cs ON cs.status_id = s.status_id
JOIN species_distribution d ON d.species_id = s.species_id
JOIN region r ON r.region_id = d.region_id
JOIN species_habitat sh ON sh.species_id = s.species_id
JOIN habitat h ON h.habitat_id = sh.habitat_id
WHERE r.state_name = 'Karnataka'
  AND h.habitat_type = 'Tropical Wet Evergreen Forest'
  AND cs.iucn_code IN ('CR','EN')
ORDER BY cs.iucn_code, s.common_name;

-- Q3. States with two or more threatened species (view threatened_species_by_state)
-- Features: view; GROUP BY with count(), sum(); CASE; HAVING; ORDER BY
SELECT state_name, count(*) AS threatened,
  sum(CASE WHEN iucn_code = 'CR' THEN 1 ELSE 0 END) AS cr,
  sum(CASE WHEN iucn_code = 'EN' THEN 1 ELSE 0 END) AS en,
  sum(CASE WHEN iucn_code = 'VU' THEN 1 ELSE 0 END) AS vu
FROM threatened_species_by_state
GROUP BY state_name
HAVING count(*) >= 2
ORDER BY threatened DESC, state_name;

-- Q4. Species richness per state: native vs. endemic (dashboard query)
-- Features: 1 left outer join; GROUP BY with count(), sum(); CASE; ORDER BY
SELECT r.state_name, r.biogeographic_zone, count(d.species_id) AS species,
  sum(CASE WHEN d.nativity = 'Endemic' THEN 1 ELSE 0 END) AS endemic,
  sum(CASE WHEN d.nativity = 'Native' THEN 1 ELSE 0 END) AS native
FROM region r
LEFT JOIN species_distribution d ON d.region_id = r.region_id
GROUP BY r.region_id, r.state_name, r.biogeographic_zone
ORDER BY species DESC, r.state_name;

-- Q5. Species that grow in more habitats than the average species (nested subquery)
-- Features: 1 inner join; GROUP BY ... HAVING with a scalar subquery on a derived table; ORDER BY
SELECT s.common_name, count(*) AS habitats
FROM species s
JOIN species_habitat sh ON sh.species_id = s.species_id
GROUP BY s.species_id, s.common_name
HAVING count(*) > (SELECT avg(c) FROM
                    (SELECT count(*) AS c FROM species_habitat GROUP BY species_id) t)
ORDER BY habitats DESC, s.common_name;

-- Q6. Tallest species within each family that has several species (window function)
-- Features: 1 inner join; IN subquery; window function RANK() OVER (PARTITION BY ...); ORDER BY
SELECT f.family_name, s.common_name, s.max_height_m,
  RANK() OVER (PARTITION BY f.family_id ORDER BY s.max_height_m DESC) AS height_rank
FROM species s
JOIN plant_family f ON f.family_id = s.family_id
WHERE f.family_id IN (SELECT family_id FROM species GROUP BY family_id HAVING count(*) > 1)
ORDER BY f.family_name, height_rank, s.common_name;

-- Q7. Number of species recorded per plant family, including empty families (outer join)
-- Features: 1 left outer join; GROUP BY with count(); ORDER BY
SELECT f.family_name, f.order_name, count(s.species_id) AS species
FROM plant_family f
LEFT JOIN species s ON s.family_id = f.family_id
GROUP BY f.family_id, f.family_name, f.order_name
ORDER BY species DESC, f.family_name;

-- Q8. Species that have no flower photograph yet (NOT EXISTS)
-- Features: NOT EXISTS (anti-join); ORDER BY
SELECT s.species_id, s.common_name, s.scientific_name
FROM species s
WHERE NOT EXISTS (SELECT 1 FROM species_image i
                  WHERE i.species_id = s.species_id AND i.plant_part = 'Flower')
ORDER BY s.species_id;

-- Q9. Species known by a Kannada name, with the number of local names (IN subquery)
-- Features: IN subquery; correlated scalar subquery; ORDER BY
SELECT s.common_name, s.scientific_name,
  (SELECT count(*) FROM species_local_name n WHERE n.species_id = s.species_id) AS local_names
FROM species s
WHERE s.species_id IN (SELECT species_id FROM species_local_name WHERE language = 'Kannada')
ORDER BY local_names DESC, s.common_name;

-- Q10. Search: species whose ecological importance mentions "resin" (keyword search)
-- Features: 1 inner join; ILIKE pattern search; ORDER BY
SELECT s.species_id, s.common_name, cs.iucn_code,
  substr(s.ecological_importance, 1, 52) || '...' AS importance
FROM species s JOIN conservation_status cs ON cs.status_id = s.status_id
WHERE s.ecological_importance ILIKE '%resin%'
ORDER BY s.species_id;

-- Q11. Admin workload: species managed by each administrator (outer join)
-- Features: 1 left outer join; GROUP BY with count(); ORDER BY; LIMIT
SELECT a.name, count(s.species_id) AS species_managed
FROM admin a
LEFT JOIN species s ON s.admin_id = a.admin_id
GROUP BY a.admin_id, a.name
ORDER BY species_managed DESC, a.name
LIMIT 8;

-- Q12. Audit trail: updates and deletes per administrator and table
-- Features: 1 inner join; WHERE; GROUP BY with count(), max(); ORDER BY
SELECT a.name AS admin, l.table_name, l.action, count(*) AS entries,
  max(l.changed_at) AS last_change
FROM audit_log l JOIN admin a ON a.admin_id = l.admin_id
WHERE l.action IN ('UPDATE','DELETE')
GROUP BY a.name, l.table_name, l.action
ORDER BY last_change DESC;
