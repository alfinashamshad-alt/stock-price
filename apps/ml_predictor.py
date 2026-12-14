
from pathlib import Path
from datetime import date, datetime, timedelta

import duckdb
import numpy as np

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error


# =====================================
# COMPANY TICKERS
# =====================================

TICKERS = {
    "apple": "AAPL",
    "microsoft": "MSFT",
    "google": "GOOGL",
    "alphabet": "GOOGL",
    "amazon": "AMZN",
    "tesla": "TSLA",
    "nvidia": "NVDA",
    "meta": "META",
}


# =====================================
# DATASET PATH
# =====================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_DIR = BASE_DIR / "app" / "Dataset"

PARQUET_FILES = [
    str(DATASET_DIR / "train-00000-of-00004.parquet"),
    str(DATASET_DIR / "train-00001-of-00004.parquet"),
    str(DATASET_DIR / "train-00002-of-00004.parquet"),
    str(DATASET_DIR / "train-00003-of-00004.parquet"),
]


# =====================================
# FEATURES
# =====================================

FEATURES = [
    "close",
    "close_lag_1",
    "close_lag_2",
    "close_lag_3",
    "close_lag_4",
    "close_ma_5",
    "close_ma_10",
    "volume",
    "volume_lag_1",
    "volume_ma_5",
    "daily_return",
]


# =====================================
# DATE NORMALIZATION
# =====================================

def normalize_date(value):

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        return date.fromisoformat(value[:10])

    raise ValueError(f"Unsupported date format: {value}")


# =====================================
# GET TICKER
# =====================================

def get_ticker(company):

    name = company.strip()

    return TICKERS.get(name.lower(), name.upper())


# =====================================
# CHECK DATASET FILES
# =====================================

def check_dataset_files():

    missing_files = [
        file for file in PARQUET_FILES
        if not Path(file).is_file()
    ]

    if missing_files:
        raise FileNotFoundError(
            "Dataset files missing: "
            + ", ".join(missing_files)
        )


# =====================================
# LOAD PARQUET DATA
# =====================================

def get_stock_data(company):

    ticker = get_ticker(company)

    check_dataset_files()

    con = duckdb.connect()

    try:

        query = """
            SELECT
                date,
                open,
                high,
                low,
                close,
                volume
            FROM read_parquet(?)
            WHERE symbol = ?
              AND open IS NOT NULL
              AND high IS NOT NULL
              AND low IS NOT NULL
              AND close IS NOT NULL
              AND volume IS NOT NULL
              AND close > 0
              AND open > 0
              AND high > 0
              AND low > 0
              AND volume >= 0
            ORDER BY date
        """

        rows = con.execute(
            query,
            [PARQUET_FILES, ticker]
        ).fetchall()

    except Exception as error:

        raise ValueError(
            f"Dataset loading failed: {error}"
        )

    finally:

        con.close()

    # =================================
    # CLEAN DATA
    # =================================

    clean_records = []

    for row in rows:

        day = normalize_date(row[0])

        if day > date.today():
            continue

        try:

            numeric_values = [
                float(row[1]),
                float(row[2]),
                float(row[3]),
                float(row[4]),
                float(row[5]),
            ]

            if not np.all(np.isfinite(numeric_values)):
                continue

            if (
                numeric_values[0] <= 0
                or numeric_values[1] <= 0
                or numeric_values[2] <= 0
                or numeric_values[3] <= 0
                or numeric_values[4] < 0
            ):
                continue

            clean_records.append([
                day,
                *numeric_values
            ])

        except (ValueError, TypeError):
            continue

    # =================================
    # REMOVE DUPLICATE DATES
    # =================================

    unique_records = {}

    for row in clean_records:
        unique_records[row[0]] = row

    clean_records = [
        unique_records[day]
        for day in sorted(unique_records)
    ]

    # =================================
    # USE DATA FROM 2021 ONWARDS
    # =================================

    cutoff_date = date(2021, 1, 1)

    clean_records = [
        row for row in clean_records
        if row[0] >= cutoff_date
    ]

    # =================================
    # CHECK DATA COUNT
    # =================================

    if len(clean_records) < 60:

        raise ValueError(
            f"Only {len(clean_records)} records found for "
            f"{ticker} from 2021 onwards. "
            "At least 60 records are required."
        )

    dates = [
        row[0] for row in clean_records
    ]

    data = np.array(
        [row[1:] for row in clean_records],
        dtype=float
    )

    return dates, data, ticker


# =====================================
# BUILD FEATURE ROW
# =====================================

def build_feature_row(close, volume):

    if len(close) < 10 or len(volume) < 10:

        raise ValueError(
            "At least 10 historical records are required."
        )

    i = len(close) - 1

    daily_return = (
        close[i] / close[i - 1] - 1
        if close[i - 1] != 0
        else 0
    )

    return [
        close[i],
        close[i - 1],
        close[i - 2],
        close[i - 3],
        close[i - 4],
        np.mean(close[-5:]),
        np.mean(close[-10:]),
        volume[i],
        volume[i - 1],
        np.mean(volume[-5:]),
        daily_return,
    ]


# =====================================
# CREATE TRAINING FEATURES
# =====================================

def create_features(data):

    features = []
    targets = []

    close = data[:, 3]
    volume = data[:, 4]

    for i in range(10, len(data) - 1):

        row = build_feature_row(
            close[:i + 1],
            volume[:i + 1]
        )

        features.append(row)

        targets.append(close[i + 1])

    return (
        np.array(features, dtype=float),
        np.array(targets, dtype=float)
    )


# =====================================
# NYSE MARKET HOLIDAY CALENDAR
# =====================================

def nth_weekday(year, month, weekday, n):

    first_day = date(year, month, 1)

    offset = (weekday - first_day.weekday()) % 7

    return first_day + timedelta(
        days=offset + 7 * (n - 1)
    )


def last_weekday(year, month, weekday):

    if month == 12:

        last_day = date(year + 1, 1, 1) - timedelta(days=1)

    else:

        last_day = date(year, month + 1, 1) - timedelta(days=1)

    offset = (last_day.weekday() - weekday) % 7

    return last_day - timedelta(days=offset)


def easter_sunday(year):

    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451

    month = (h + l - 7 * m + 114) // 31

    day = ((h + l - 7 * m + 114) % 31) + 1

    return date(year, month, day)


def observed_holiday(day):

    if day.weekday() == 5:
        return day - timedelta(days=1)

    if day.weekday() == 6:
        return day + timedelta(days=1)

    return day


def get_nyse_holidays(year):

    holidays = set()

    # New Year's Day
    new_year = date(year, 1, 1)

    if new_year.weekday() == 6:
        holidays.add(date(year, 1, 2))

    elif new_year.weekday() != 5:
        holidays.add(new_year)

    # Martin Luther King Jr. Day
    holidays.add(
        nth_weekday(year, 1, 0, 3)
    )

    # Washington's Birthday
    holidays.add(
        nth_weekday(year, 2, 0, 3)
    )

    # Good Friday
    holidays.add(
        easter_sunday(year) - timedelta(days=2)
    )

    # Memorial Day
    holidays.add(
        last_weekday(year, 5, 0)
    )

    # Juneteenth (from 2022)
    if year >= 2022:

        holidays.add(
            observed_holiday(date(year, 6, 19))
        )

    # Independence Day
    holidays.add(
        observed_holiday(date(year, 7, 4))
    )

    # Labor Day
    holidays.add(
        nth_weekday(year, 9, 0, 1)
    )

    # Thanksgiving Day
    holidays.add(
        nth_weekday(year, 11, 3, 4)
    )

    # Christmas Day
    holidays.add(
        observed_holiday(date(year, 12, 25))
    )

    return holidays


def is_nyse_holiday(check_date):

    holidays = set()

    for year in range(
        check_date.year - 1,
        check_date.year + 2
    ):

        holidays.update(
            get_nyse_holidays(year)
        )

    return check_date in holidays


# =====================================
# NEXT TRADING DATE
# WEEKENDS + NYSE HOLIDAYS EXCLUDED
# =====================================

def next_trading_date(current_date):

    next_date = current_date + timedelta(days=1)

    while (
        next_date.weekday() >= 5
        or is_nyse_holiday(next_date)
    ):

        next_date += timedelta(days=1)

    return next_date


# =====================================
# RANDOM FOREST MODEL
# =====================================

def train_and_predict(company, prediction_days=1):

    if prediction_days not in [1, 7, 15, 30]:

        raise ValueError(
            "Choose 1, 7, 15 or 30 prediction days."
        )

    # =================================
    # LOAD DATA
    # =================================

    dates, data, ticker = get_stock_data(company)

    X, y = create_features(data)

    if len(X) < 50:

        raise ValueError(
            "Not enough data to train the model."
        )

    # =================================
    # CHRONOLOGICAL TRAIN / TEST SPLIT
    # =================================

    split = int(len(X) * 0.80)

    X_train = X[:split]
    X_test = X[split:]

    y_train = y[:split]
    y_test = y[split:]

    if len(X_test) == 0:

        raise ValueError(
            "Not enough testing records."
        )

    # =================================
    # EVALUATION MODEL
    # =================================

    evaluation_model = RandomForestRegressor(
        n_estimators=300,
        max_depth=10,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )

    evaluation_model.fit(X_train, y_train)

    test_predictions = evaluation_model.predict(X_test)

    mae = mean_absolute_error(
        y_test,
        test_predictions
    )

    rmse = np.sqrt(
        mean_squared_error(
            y_test,
            test_predictions
        )
    )

    # =================================
    # FINAL MODEL
    # =================================

    final_model = RandomForestRegressor(
        n_estimators=300,
        max_depth=10,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )

    final_model.fit(X, y)

    # =================================
    # FUTURE PREDICTIONS
    # =================================

    close = list(data[:, 3])

    volume = list(data[:, 4])

    current_price = float(close[-1])

    last_date = dates[-1]

    predictions = []

    for _ in range(prediction_days):

        features = build_feature_row(
            close,
            volume
        )

        predicted_price = float(
            final_model.predict(
                np.array([features], dtype=float)
            )[0]
        )

        predicted_price = max(
            0.01,
            predicted_price
        )

        future_date = next_trading_date(last_date)

        predictions.append({

            "date": future_date.strftime("%Y-%m-%d"),

            "price": round(predicted_price, 2),

        })

        close.append(predicted_price)

        # Future volume is unknown.
        # Latest known volume is reused as an assumption.

        volume.append(volume[-1])

        last_date = future_date

    # =================================
    # RETURN RESULTS
    # =================================

    return {

        "company": company,

        "ticker": ticker,

        "predicted_price": predictions[-1]["price"],

        "predictions": predictions,

        "last_close": round(current_price, 2),

        "last_date": str(dates[-1]),

        "total_records": int(len(data)),

        "training_records": int(len(X_train)),

        "testing_records": int(len(X_test)),

        "mae": round(float(mae), 4),

        "rmse": round(float(rmse), 4),

        "algorithm": "Random Forest Regression",

        "prediction_type": f"{prediction_days} Trading Days",

    }
