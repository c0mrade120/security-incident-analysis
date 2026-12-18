-- Пропуск нельзя считать ни совпадением, ни расхождением.
SELECT event_id, host, package, version,
       CASE
         WHEN NULLIF(TRIM(observed_digest), '') IS NULL THEN 'no_observation'
         WHEN NULLIF(TRIM(approved_digest), '') IS NULL THEN 'no_reference'
         WHEN observed_digest = approved_digest THEN 'match'
         ELSE 'mismatch'
       END AS status
FROM packages
ORDER BY event_id;
