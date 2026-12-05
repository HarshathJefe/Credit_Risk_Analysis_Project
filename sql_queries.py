"""
20 SQL queries for the Credit Risk project (table: loan_data).
Used by 4_SQL_Queries.ipynb now, and by the Streamlit app later:
from sql_queries import QUERIES
"""

QUERIES = [
    # ------------------------------ BASIC ------------------------------
    {"id": 1, "category": "Basic", "title": "All records from loan_data",
     "sql": "SELECT * FROM loan_data;"},

    {"id": 2, "category": "Basic", "title": "Applications with contract type and contract status",
     "sql": """SELECT SK_ID_CURR, NAME_CONTRACT_TYPE, NAME_CONTRACT_STATUS
FROM loan_data;"""},

    {"id": 3, "category": "Basic", "title": "Applications with status 'Approved'",
     "sql": """SELECT *
FROM loan_data
WHERE NAME_CONTRACT_STATUS = 'Approved';"""},

    {"id": 4, "category": "Basic", "title": "Applications with status 'Refused'",
     "sql": """SELECT *
FROM loan_data
WHERE NAME_CONTRACT_STATUS = 'Refused';"""},

    {"id": 5, "category": "Basic", "title": "Applications of 'Repeater' clients",
     "sql": """SELECT *
FROM loan_data
WHERE NAME_CLIENT_TYPE = 'Repeater';"""},

    # ---------------------------- AGGREGATION --------------------------
    {"id": 6, "category": "Aggregation", "title": "Total number of loan applications",
     "sql": """SELECT COUNT(*) AS total_applications
FROM loan_data;"""},

    {"id": 7, "category": "Aggregation", "title": "Total credit amount across all applications",
     "sql": """SELECT SUM(AMT_CREDIT) AS total_credit_amount
FROM loan_data;"""},

    {"id": 8, "category": "Aggregation", "title": "Average loan application amount",
     "sql": """SELECT ROUND(AVG(AMT_APPLICATION), 2) AS avg_application_amount
FROM loan_data;"""},

    {"id": 9, "category": "Aggregation", "title": "Applications per contract status",
     "sql": """SELECT NAME_CONTRACT_STATUS, COUNT(*) AS total_applications
FROM loan_data
GROUP BY NAME_CONTRACT_STATUS
ORDER BY total_applications DESC;"""},

    {"id": 10, "category": "Aggregation", "title": "Average annuity amount per contract type",
     "sql": """SELECT NAME_CONTRACT_TYPE, ROUND(AVG(AMT_ANNUITY), 2) AS avg_annuity
FROM loan_data
GROUP BY NAME_CONTRACT_TYPE
ORDER BY avg_annuity DESC;"""},

    # ------------------------------ JOIN-BASED -------------------------
    {"id": 11, "category": "Join-Based", "title": "Applications with credit amount above 500,000",
     "sql": """SELECT *
FROM loan_data
WHERE AMT_CREDIT > 500000;"""},

    {"id": 12, "category": "Join-Based", "title": "Applications with down payment above 50,000",
     "sql": """SELECT *
FROM loan_data
WHERE AMT_DOWN_PAYMENT > 50000;"""},

    {"id": 13, "category": "Join-Based", "title": "Applications per client type",
     "sql": """SELECT NAME_CLIENT_TYPE, COUNT(*) AS total_applications
FROM loan_data
GROUP BY NAME_CLIENT_TYPE
ORDER BY total_applications DESC;"""},

    {"id": 14, "category": "Join-Based", "title": "Average credit amount per contract status",
     "sql": """SELECT NAME_CONTRACT_STATUS, ROUND(AVG(AMT_CREDIT), 2) AS avg_credit_amount
FROM loan_data
GROUP BY NAME_CONTRACT_STATUS
ORDER BY avg_credit_amount DESC;"""},

    {"id": 15, "category": "Join-Based", "title": "Top 5 product combinations by number of applications",
     "sql": """SELECT PRODUCT_COMBINATION, COUNT(*) AS total_applications
FROM loan_data
GROUP BY PRODUCT_COMBINATION
ORDER BY total_applications DESC
LIMIT 5;"""},

    # -------------------------- FINANCIAL TRACKING ---------------------
    {"id": 16, "category": "Financial Tracking", "title": "Total credit amount: Approved vs Refused",
     "sql": """SELECT NAME_CONTRACT_STATUS, SUM(AMT_CREDIT) AS total_credit_amount
FROM loan_data
WHERE NAME_CONTRACT_STATUS IN ('Approved', 'Refused')
GROUP BY NAME_CONTRACT_STATUS;"""},

    {"id": 17, "category": "Financial Tracking", "title": "Top 3 contract types by average credit amount",
     "sql": """SELECT NAME_CONTRACT_TYPE, ROUND(AVG(AMT_CREDIT), 2) AS avg_credit_amount
FROM loan_data
GROUP BY NAME_CONTRACT_TYPE
ORDER BY avg_credit_amount DESC
LIMIT 3;"""},

    {"id": 18, "category": "Financial Tracking", "title": "Total application amount per payment type",
     "sql": """SELECT NAME_PAYMENT_TYPE, SUM(AMT_APPLICATION) AS total_application_amount
FROM loan_data
GROUP BY NAME_PAYMENT_TYPE
ORDER BY total_application_amount DESC;"""},

    ## 'Unknown' = missing seller industry
    {"id": 19, "category": "Financial Tracking", "title": "Top 5 seller industries by total credit amount",
     "sql": """SELECT NAME_SELLER_INDUSTRY, SUM(AMT_CREDIT) AS total_credit_amount
FROM loan_data
GROUP BY NAME_SELLER_INDUSTRY
ORDER BY total_credit_amount DESC
LIMIT 5;"""},

    {"id": 20, "category": "Financial Tracking", "title": "Approval percentage per contract type",
     "sql": """SELECT NAME_CONTRACT_TYPE,
       COUNT(*) AS total_applications,
       SUM(CASE WHEN NAME_CONTRACT_STATUS = 'Approved' THEN 1 ELSE 0 END) AS approved_applications,
       ROUND(100.0 * SUM(CASE WHEN NAME_CONTRACT_STATUS = 'Approved' THEN 1 ELSE 0 END) / COUNT(*), 2) AS approval_percentage
FROM loan_data
GROUP BY NAME_CONTRACT_TYPE
ORDER BY approval_percentage DESC;"""},
]


def write_sql_file(path="04_sql_queries.sql"):
    """Writes all 20 queries to a single .sql file (run this file directly if you wish)."""
    lines = ["-- Credit Risk Analysis: 20 SQL queries", "USE credit_risk_db;", ""]
    last = None
    for q in QUERIES:
        if q["category"] != last:
            lines += [f"-- ===== {q['category']} Queries =====", ""]
            last = q["category"]
        lines += [f"-- Q{q['id']}. {q['title']}", q["sql"], ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    write_sql_file()
    print("Written sql_queries.sql")
