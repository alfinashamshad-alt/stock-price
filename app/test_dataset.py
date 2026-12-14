
import duckdb

files = [
    r"C:\Users\sfpla\Downloads\train-00000-of-00004.parquet",
    r"C:\Users\sfpla\Downloads\train-00001-of-00004.parquet",
    r"C:\Users\sfpla\Downloads\train-00002-of-00004.parquet",
    r"C:\Users\sfpla\Downloads\train-00003-of-00004.parquet"
]

con = duckdb.connect()

for file in files:

    print("\n==========================")
    print("CHECKING:", file)

    try:
        result = con.execute(
            "SELECT * FROM read_parquet(?) LIMIT 5",
            [file]
        )

        print("\nCOLUMNS:")

        columns = [col[0] for col in result.description]
        print(columns)

        print("\nFIRST 5 ROWS:")

        for row in result.fetchall():
            print(row)

        print("\nSTATUS: SUCCESS")

    except Exception as e:
        print("ERROR:", e)

con.close()
