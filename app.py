from flask import Flask, jsonify
from flask_cors import CORS

import pandas as pd
import numpy as np

from forecasting_model import (
    SalesForecastingSystem,
    load_and_preprocess_uploaded_data
)


# ============================================================
# FLASK APP
# ============================================================

app = Flask(__name__)

CORS(app)


# ============================================================
# DATASET
# ============================================================

DATASET_PATH = "stores_sales_forecasting.csv"


# ============================================================
# LOAD DATA
# ============================================================

print("Loading dataset...")

train_data, test_data = (
    load_and_preprocess_uploaded_data(
        DATASET_PATH
    )
)

print("Dataset loaded successfully.")

print(
    "Training records:",
    len(train_data)
)

print(
    "Testing records:",
    len(test_data)
)


# ============================================================
# LOAD RAW DATA FOR DASHBOARD METRICS
# ============================================================

print(
    "Loading raw dataset for dashboard metrics..."
)

raw_data = pd.read_csv(
    DATASET_PATH,
    encoding="latin1"
)

raw_data = raw_data.rename(
    columns={
        "Order Date": "date",
        "Product ID": "item_id",
        "Sales": "sales_revenue"
    }
)

raw_data["date"] = pd.to_datetime(
    raw_data["date"],
    format="mixed"
)

print(
    "Raw dataset loaded successfully."
)


# ============================================================
# TRAIN MODEL
# ============================================================

print(
    "Training SalesForecast AI model..."
)

forecaster = SalesForecastingSystem(
    history_threshold=5
)

forecaster.fit(
    train_data
)

print(
    "Model trained successfully."
)


# ============================================================
# HEALTH CHECK
# ============================================================

@app.route(
    "/health",
    methods=["GET"]
)
def health():

    return jsonify({

        "status": "healthy",

        "message":
            "SalesForecast AI backend is running"

    })


# ============================================================
# FORECAST
# ============================================================

@app.route(
    "/forecast/<path:item_id>",
    methods=["POST"]
)
def forecast(item_id):

    try:

        item_id = str(item_id).strip()


        # ====================================================
        # SEARCH ITEM
        # ====================================================

        item_data = test_data[
            test_data["item_id"]
            .astype(str)
            == item_id
        ].copy()


        if item_data.empty:

            item_data = train_data[
                train_data["item_id"]
                .astype(str)
                == item_id
            ].copy()


        if item_data.empty:

            return jsonify({

                "error":
                    "Item ID not found",

                "item_id":
                    item_id

            }), 404


        # ====================================================
        # MODEL PREDICTION
        # ====================================================

        predictions = (
            forecaster.predict(
                item_data
            )
        )

        predicted_sales = float(
            predictions[-1]
        )

        predicted_sales = max(
            0.0,
            predicted_sales
        )


        # ====================================================
        # WARM / COLD PATH
        # ====================================================

        if item_id in forecaster.warm_items_:

            path = "warm"

        else:

            path = "cold"


        # ====================================================
        # RAW ITEM DATA
        # ====================================================

        raw_item_data = raw_data[
            raw_data["item_id"]
            .astype(str)
            == item_id
        ].copy()


        if raw_item_data.empty:

            return jsonify({

                "error":
                    "Item exists in model data but no raw dashboard data was found.",

                "item_id":
                    item_id

            }), 404


        raw_item_data = (
            raw_item_data
            .sort_values("date")
        )


        # ====================================================
        # TOTAL REVENUE
        # ====================================================

        total_revenue = float(
            raw_item_data[
                "sales_revenue"
            ].sum()
        )


        # ====================================================
        # MONTHLY SALES
        # ====================================================

        monthly_sales_data = (
            raw_item_data
            .set_index("date")
            ["sales_revenue"]
            .resample("ME")
            .sum()
        )


        if len(monthly_sales_data) > 0:

            monthly_sales = float(
                monthly_sales_data.iloc[-1]
            )

        else:

            monthly_sales = total_revenue


        # ====================================================
        # REVENUE GROWTH
        # ====================================================

        if len(monthly_sales_data) >= 2:

            previous_month = float(
                monthly_sales_data.iloc[-2]
            )

            current_month = float(
                monthly_sales_data.iloc[-1]
            )

            if previous_month != 0:

                growth_rate = (
                    (
                        current_month
                        - previous_month
                    )
                    / previous_month
                ) * 100

            else:

                growth_rate = 0.0

        else:

            growth_rate = 0.0


        # ====================================================
        # TOTAL ORDERS
        # ====================================================

        total_orders = int(
            len(raw_item_data)
        )


        # ====================================================
        # PROFIT MARGIN
        # ====================================================

        if "Profit" in raw_item_data.columns:

            total_profit = float(
                raw_item_data["Profit"].sum()
            )

            if total_revenue != 0:

                profit_margin = (
                    total_profit
                    / total_revenue
                ) * 100

            else:

                profit_margin = 0.0

        else:

            profit_margin = None


        # ====================================================
        # HISTORICAL GRAPH DATA
        # ====================================================

        daily_sales = (
            raw_item_data
            .groupby("date")[
                "sales_revenue"
            ]
            .sum()
            .sort_index()
            .tail(10)
        )


        history_dates = [

            date.strftime(
                "%Y-%m-%d"
            )

            for date in daily_sales.index

        ]


        history_sales = [

            round(
                float(value),
                2
            )

            for value in daily_sales.values

        ]


        # ====================================================
        # FORECAST DATE
        # ====================================================

        if len(daily_sales) > 0:

            last_date = daily_sales.index[-1]

            forecast_date = (
                last_date
                + pd.Timedelta(days=1)
            )

            history_dates.append(
                forecast_date.strftime(
                    "%Y-%m-%d"
                )
            )


        # ====================================================
        # RESPONSE
        # ====================================================

        return jsonify({

            "success": True,

            "item_id":
                item_id,

            "predicted_sales":
                round(
                    predicted_sales,
                    2
                ),

            "forecast_revenue":
                round(
                    predicted_sales,
                    2
                ),

            "total_revenue":
                round(
                    total_revenue,
                    2
                ),

            "monthly_sales":
                round(
                    monthly_sales,
                    2
                ),

            "growth_rate":
                round(
                    float(growth_rate),
                    2
                ),

            "total_orders":
                total_orders,

            "profit_margin":
                (
                    round(
                        float(profit_margin),
                        2
                    )
                    if profit_margin is not None
                    else None
                ),

            "path":
                path,

            "history_dates":
                history_dates,

            "history_sales":
                history_sales

        })


    except Exception as e:

        print(
            "Forecast Error:",
            e
        )

        return jsonify({

            "success":
                False,

            "error":
                str(e),

            "item_id":
                item_id

        }), 500


# ============================================================
# RUN SERVER
# ============================================================

if __name__ == "__main__":

    print("")

    print(
        "======================================"
    )

    print(
        "      SalesForecast AI Backend"
    )

    print(
        "======================================"
    )

    print(
        "Server running at:"
    )

    print(
        "http://127.0.0.1:5000"
    )

    print(
        "======================================"
    )

    print("")


    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )