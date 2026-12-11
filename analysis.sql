--Business Questions to answer after building the pipeline--
--1. How Many Transactions occur Daily, Week and monthly
-- Daily

SELECT transaction_date, 
   COUNT(transaction_id) AS Transaction_Count
FROM transactions
GROUP BY transaction_date
ORDER BY transaction_date DESC;
--Weekly Transactions
SELECT
    DATE_TRUNC('week', transaction_date::DATE)::DATE AS week_start,
	--ETRACT (WEEK FROM transaction_date::DATE) AS week_start, -- another way
    COUNT(*) AS total_transactions
FROM transactions
GROUP BY week_start
ORDER BY week_start;

--Transactions per month
SELECT
    DATE_TRUNC('month', transaction_date::DATE)::DATE AS Month_Start,
    COUNT(*) AS total_transactions
FROM transactions
GROUP BY Month_start
ORDER BY Month_start;

-- three transactions in one query

SELECT 
    DATE_TRUNC('day', transaction_date::DATE)::DATE AS period,
    'daily' AS period_type,
    COUNT(*) AS number_of_trans
FROM transactions
GROUP BY 1

UNION ALL

SELECT 
    DATE_TRUNC('week', transaction_date::DATE)::DATE AS period,
    'weekly' AS period_type,
    COUNT(*) AS number_of_trans
FROM transactions
GROUP BY 1

UNION ALL

SELECT
    DATE_TRUNC('month', transaction_date::DATE)::DATE AS period,
    'monthly' AS period_type,
    COUNT(*) AS number_of_trans
FROM transactions
GROUP BY 1

ORDER BY 2, 1;

--2 Total Transaction Value By Branch

SELECT * FROM transactions LIMIT 5;

SELECT branch_name, SUM(amount::NUMERIC) AS Total_Value
FROM transactions
GROUP BY branch_name
ORDER BY Total_Value DESC;

-- 3. WHICH CHANNELS ARE MOSTLY USED, POS, ATM, CASH, MOBILE, ONLINE

SELECT transaction_channel, COUNT(transaction_channel) AS Total_Trans FROM transactions
GROUP BY transaction_channel
ORDER BY Total_Trans  DESC;

--what percentage of transaction failed or remail pending
WITH summary AS (
    SELECT
        COUNT(*) AS all_transactions,
        COUNT(*) FILTER (WHERE status = 'Success') AS successful_trans,
        COUNT(*) FILTER (WHERE status = 'Failed') AS failed_trans,
        COUNT(*) FILTER (WHERE status = 'Pending') AS pending_trans
    FROM transactions
)

SELECT
    *,
    ROUND(successful_trans::NUMERIC * 100 / NULLIF(all_transactions, 0), 2) AS success_rate,
    ROUND(failed_trans::NUMERIC * 100 / NULLIF(all_transactions, 0), 2) AS failure_rate,
    ROUND(pending_trans::NUMERIC * 100 / NULLIF(all_transactions, 0), 2) AS pending_rate
FROM summary;

--which customers and branches generates the highest volume of ransactions

WITH information AS(
	SELECT 'Customer' AS entity_type,
			customer_id AS entity_name,
			COUNT(*) AS transaction_count,
			SUM(amount::NUMERIC) AS Total_Value
	FROM transactions
	GROUP BY customer_id

	UNION ALL

	SELECT 'Branch' AS entity_type,
			branch_name AS entity_name,
			COUNT(*) AS transaction_count,
			SUM(amount::NUMERIC) AS Total_Value
	FROM transactions
	GROUP BY branch_name	
)

SELECT *,
		RANK() OVER(
		PARTITION BY entity_type
		ORDER BY Total_Value DESC
		) AS rank_within_type
FROM information
ORDER BY entity_type, rank_within_type;

--6 are there high risk transaction based on risk score

SELECT customer_id, transaction_id, branch_name, amount, risk_score
FROM transactions
WHERE risk_score::NUMERIC>=70
ORDER BY risk_score DESC;