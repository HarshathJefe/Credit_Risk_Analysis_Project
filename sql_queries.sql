-- Credit Risk Analysis: 20 SQL queries
USE credit_risk_db;

-- ===== Basic Queries =====

-- Q1. All records from loan_data
SELECT * FROM loan_data;

-- Q2. Applications with contract type and contract status
SELECT SK_ID_CURR, NAME_CONTRACT_TYPE, NAME_CONTRACT_STATUS
FROM loan_data;

-- Q3. Applications with status 'Approved'
SELECT *
FROM loan_data
WHERE NAME_CONTRACT_STATUS = 'Approved';

-- Q4. Applications with status 'Refused'
SELECT *
FROM loan_data
WHERE NAME_CONTRACT_STATUS = 'Refused';

-- Q5. Applications of 'Repeater' clients
SELECT *
FROM loan_data
WHERE NAME_CLIENT_TYPE = 'Repeater';

-- ===== Aggregation Queries =====

-- Q6. Total number of loan applications
SELECT COUNT(*) AS total_applications
FROM loan_data;

-- Q7. Total credit amount across all applications
SELECT SUM(AMT_CREDIT) AS total_credit_amount
FROM loan_data;

-- Q8. Average loan application amount
SELECT ROUND(AVG(AMT_APPLICATION), 2) AS avg_application_amount
FROM loan_data;

-- Q9. Applications per contract status
SELECT NAME_CONTRACT_STATUS, COUNT(*) AS total_applications
FROM loan_data
GROUP BY NAME_CONTRACT_STATUS
ORDER BY total_applications DESC;

-- Q10. Average annuity amount per contract type
SELECT NAME_CONTRACT_TYPE, ROUND(AVG(AMT_ANNUITY), 2) AS avg_annuity
FROM loan_data
GROUP BY NAME_CONTRACT_TYPE
ORDER BY avg_annuity DESC;

-- ===== Join-Based Queries =====

-- Q11. Applications with credit amount above 500,000
SELECT *
FROM loan_data
WHERE AMT_CREDIT > 500000;

-- Q12. Applications with down payment above 50,000
SELECT *
FROM loan_data
WHERE AMT_DOWN_PAYMENT > 50000;

-- Q13. Applications per client type
SELECT NAME_CLIENT_TYPE, COUNT(*) AS total_applications
FROM loan_data
GROUP BY NAME_CLIENT_TYPE
ORDER BY total_applications DESC;

-- Q14. Average credit amount per contract status
SELECT NAME_CONTRACT_STATUS, ROUND(AVG(AMT_CREDIT), 2) AS avg_credit_amount
FROM loan_data
GROUP BY NAME_CONTRACT_STATUS
ORDER BY avg_credit_amount DESC;

-- Q15. Top 5 product combinations by number of applications
SELECT PRODUCT_COMBINATION, COUNT(*) AS total_applications
FROM loan_data
GROUP BY PRODUCT_COMBINATION
ORDER BY total_applications DESC
LIMIT 5;

-- ===== Financial Tracking Queries =====

-- Q16. Total credit amount: Approved vs Refused
SELECT NAME_CONTRACT_STATUS, SUM(AMT_CREDIT) AS total_credit_amount
FROM loan_data
WHERE NAME_CONTRACT_STATUS IN ('Approved', 'Refused')
GROUP BY NAME_CONTRACT_STATUS;

-- Q17. Top 3 contract types by average credit amount
SELECT NAME_CONTRACT_TYPE, ROUND(AVG(AMT_CREDIT), 2) AS avg_credit_amount
FROM loan_data
GROUP BY NAME_CONTRACT_TYPE
ORDER BY avg_credit_amount DESC
LIMIT 3;

-- Q18. Total application amount per payment type
SELECT NAME_PAYMENT_TYPE, SUM(AMT_APPLICATION) AS total_application_amount
FROM loan_data
GROUP BY NAME_PAYMENT_TYPE
ORDER BY total_application_amount DESC;

-- Q19. Top 5 seller industries by total credit amount
SELECT NAME_SELLER_INDUSTRY, SUM(AMT_CREDIT) AS total_credit_amount
FROM loan_data
GROUP BY NAME_SELLER_INDUSTRY
ORDER BY total_credit_amount DESC
LIMIT 5;

-- Q20. Approval percentage per contract type
SELECT NAME_CONTRACT_TYPE,
       COUNT(*) AS total_applications,
       SUM(CASE WHEN NAME_CONTRACT_STATUS = 'Approved' THEN 1 ELSE 0 END) AS approved_applications,
       ROUND(100.0 * SUM(CASE WHEN NAME_CONTRACT_STATUS = 'Approved' THEN 1 ELSE 0 END) / COUNT(*), 2) AS approval_percentage
FROM loan_data
GROUP BY NAME_CONTRACT_TYPE
ORDER BY approval_percentage DESC;
