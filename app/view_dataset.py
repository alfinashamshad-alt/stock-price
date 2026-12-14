
import duckdb

files = [
    r"C:\Users\sfpla\Downloads\train-00000-of-00004.parquet",
    r"C:\Users\sfpla\Downloads\train-00001-of-00004.parquet",
    r"C:\Users\sfpla\Downloads\train-00002-of-00004.parquet",
    r"C:\Users\sfpla\Downloads\train-00003-of-00004.parquet",
]

con = duckdb.connect()

con.execute("""
    COPY (
        SELECT *
        FROM read_parquet(?)
        WHERE symbol = 'AAPL'
        ORDER BY date
    )
    TO 'app/Dataset/Apple_Data.csv'
    (HEADER, DELIMITER ',')
""", [files])

print("Apple CSV file created successfully!")

con.close()
