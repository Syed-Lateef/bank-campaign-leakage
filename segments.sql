-- Learn the response rate only on the earlier part of the file.
-- "Leaky" deliberately includes the length of the call being predicted.
WITH segments AS (
  SELECT split, subscribed, 'Prior outcome' AS strategy, prior AS segment
  FROM campaigns
  UNION ALL
  SELECT split, subscribed, 'With duration', prior || '/' ||
    CASE WHEN seconds < 60 THEN 'under 1 min'
         WHEN seconds < 180 THEN '1–3 min'
         WHEN seconds < 360 THEN '3–6 min'
         WHEN seconds < 600 THEN '6–10 min'
         ELSE '10+ min' END
  FROM campaigns
), counts AS (
  SELECT strategy, segment,
         SUM(split='train') AS train_n,
         SUM((split='train') * subscribed) AS train_yes,
         SUM(split='test') AS test_n,
         SUM((split='test') * subscribed) AS test_yes
  FROM segments GROUP BY strategy, segment
)
SELECT *, (train_yes + 1.0) / (train_n + 2) AS score
FROM counts ORDER BY strategy, score DESC, segment;
