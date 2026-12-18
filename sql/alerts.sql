-- Один результат на оповещение, включая оповещения без подходящего входа.
WITH candidates AS (
    SELECT a.event_id AS alert_id, a.host, a.occurred_at AS alert_time,
           e.event_id AS login_id,
           a.occurred_at - e.occurred_at AS gap_s,
           a.received_at - a.occurred_at AS delay_s,
           ROW_NUMBER() OVER (
               PARTITION BY a.event_id
               ORDER BY e.occurred_at DESC, e.event_id
           ) AS position
    FROM events AS a
    LEFT JOIN events AS e
      ON e.host = a.host
     AND e.kind = 'login'
     AND e.occurred_at BETWEEN a.occurred_at - :window_s AND a.occurred_at
    WHERE a.kind = 'alert'
)
SELECT alert_id, host, login_id, gap_s, delay_s
FROM candidates
WHERE position = 1
ORDER BY alert_time, alert_id;
