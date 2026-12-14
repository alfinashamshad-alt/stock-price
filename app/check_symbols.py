import duckdb

con = duckdb.connect()

files = [
    r"C:\Users\sfpla\Downloads\train-00000-of-00004.parquet",
    r"C:\Users\sfpla\Downloads\train-00001-of-00004.parquet",
    r"C:\Users\sfpla\Downloads\train-00002-of-00004.parquet",
    r"C:\Users\sfpla\Downloads\train-00003-of-00004.parquet",
]

query = """
SELECT symbol, COUNT(*) AS total_rows
FROM read_parquet(?)
WHERE symbol IN ('AAPL', 'MSFT', 'GOOGL', 'AMZN',
                 'TSLA', 'NVDA', 'META')
GROUP BY symbol
ORDER BY symbol
"""

result = con.execute(query, [files]).fetchall()

for row in result:
    print(row)

con.close()