import numpy as np
import pandas as pd

from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

from statsmodels.tsa.seasonal import seasonal_decompose

import xgboost as xgb


# ============================================================
# RESEARCH DECOMPOSER
# ============================================================

class ResearchDecomposer:

    def __init__(self, period=7):
        self.period = period

    def fit_transform(self, df, target_col):

        df = df.copy()

        df = df.sort_values(
            by=["item_id", "date"]
        ).reset_index(drop=True)

        df["trend_component"] = 0.0
        df["seasonal_component"] = 0.0
        df["residual_component"] = 0.0

        for item in df["item_id"].unique():

            item_mask = df["item_id"] == item
            item_data = df[item_mask]

            if len(item_data) > self.period * 2:

                try:

                    res = seasonal_decompose(
                        item_data[target_col],
                        model="additive",
                        period=self.period,
                        extrapolate_trend="freq"
                    )

                    df.loc[
                        item_mask,
                        "trend_component"
                    ] = res.trend.fillna(
                        item_data[target_col].mean()
                    ).values

                    df.loc[
                        item_mask,
                        "seasonal_component"
                    ] = res.seasonal.fillna(0).values

                    df.loc[
                        item_mask,
                        "residual_component"
                    ] = res.resid.fillna(0).values

                except Exception:

                    df.loc[
                        item_mask,
                        "trend_component"
                    ] = item_data[target_col].mean()

            else:

                df.loc[
                    item_mask,
                    "trend_component"
                ] = item_data[target_col].mean()

        return df


# ============================================================
# CONTRASTIVE COLD START REGRESSOR
# ============================================================

class ContrastiveColdStartRegressor(
    BaseEstimator,
    RegressorMixin
):

    def __init__(
        self,
        n_neighbors=3,
        max_depth=6,
        learning_rate=0.1,
        n_estimators=100
    ):

        self.n_neighbors = n_neighbors
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.n_estimators = n_estimators

        self.nn_model = NearestNeighbors(
            n_neighbors=self.n_neighbors,
            metric="euclidean"
        )

        self.gbdt_delta = xgb.XGBRegressor(
            max_depth=self.max_depth,
            learning_rate=self.learning_rate,
            n_estimators=self.n_estimators,
            objective="reg:squarederror"
        )

        self.scaler = StandardScaler()

    def fit(self, X_train, y_train):

        self.train_items_ = X_train["item_id"].unique()

        item_profiles = []

        for item in self.train_items_:

            item_mask = X_train["item_id"] == item

            item_rows = X_train[item_mask]

            static_feats = (
                item_rows[
                    [
                        "price",
                        "product_category_encoded",
                        "store_count"
                    ]
                ]
                .iloc[0]
                .to_dict()
            )

            static_feats["item_id"] = item

            static_feats["mean_sales"] = float(
                y_train[item_mask].mean()
            )

            item_profiles.append(static_feats)

        self.catalog_df_ = pd.DataFrame(item_profiles)

        static_matrix = self.catalog_df_[
            [
                "price",
                "product_category_encoded",
                "store_count"
            ]
        ]

        scaled_static = self.scaler.fit_transform(
            static_matrix
        )

        neighbor_count = min(
            self.n_neighbors,
            len(self.catalog_df_)
        )

        self.nn_model = NearestNeighbors(
            n_neighbors=neighbor_count,
            metric="euclidean"
        )

        self.nn_model.fit(scaled_static)

        contrastive_features = []
        contrastive_targets = []

        for idx, row in self.catalog_df_.iterrows():

            current_scaled = (
                scaled_static[idx]
                .reshape(1, -1)
            )

            distances, indices = (
                self.nn_model.kneighbors(
                    current_scaled,
                    n_neighbors=neighbor_count
                )
            )

            neighbor_idx = (
                indices[0][1]
                if len(indices[0]) > 1
                else indices[0][0]
            )

            neighbor_row = (
                self.catalog_df_.iloc[neighbor_idx]
            )

            feat_delta = (
                row[
                    [
                        "price",
                        "product_category_encoded",
                        "store_count"
                    ]
                ].values.astype(float)
                -
                neighbor_row[
                    [
                        "price",
                        "product_category_encoded",
                        "store_count"
                    ]
                ].values.astype(float)
            )

            target_delta = (
                float(row["mean_sales"])
                -
                float(neighbor_row["mean_sales"])
            )

            contrastive_features.append(
                feat_delta
            )

            contrastive_targets.append(
                target_delta
            )

        if len(contrastive_features) > 0:

            self.gbdt_delta.fit(
                np.array(contrastive_features),
                np.array(contrastive_targets)
            )

        return self

    def predict(self, X_test):

        predictions = []

        for _, row in X_test.iterrows():

            test_static = (
                row[
                    [
                        "price",
                        "product_category_encoded",
                        "store_count"
                    ]
                ]
                .values
                .astype(float)
                .reshape(1, -1)
            )

            scaled_test = self.scaler.transform(
                test_static
            )

            _, indices = (
                self.nn_model.kneighbors(
                    scaled_test,
                    n_neighbors=1
                )
            )

            closest_neighbor_idx = indices[0][0]

            neighbor_profile = (
                self.catalog_df_.iloc[
                    closest_neighbor_idx
                ]
            )

            feat_delta = (
                test_static
                -
                neighbor_profile[
                    [
                        "price",
                        "product_category_encoded",
                        "store_count"
                    ]
                ]
                .values
                .astype(float)
                .reshape(1, -1)
            )

            pred_delta = (
                self.gbdt_delta
                .predict(feat_delta)[0]
            )

            reconstructed_forecast = max(
                0.0,
                float(
                    neighbor_profile["mean_sales"]
                ) + float(pred_delta)
            )

            predictions.append(
                reconstructed_forecast
            )

        return np.array(predictions)


# ============================================================
# SALES FORECASTING SYSTEM
# ============================================================

class SalesForecastingSystem:

    def __init__(
        self,
        history_threshold=5
    ):

        self.history_threshold = history_threshold

        self.decomposer = ResearchDecomposer(
            period=7
        )

        self.warm_model = xgb.XGBRegressor(
            max_depth=5,
            learning_rate=0.08,
            n_estimators=120,
            objective="reg:squarederror"
        )

        self.cold_model = (
            ContrastiveColdStartRegressor()
        )

        self.warm_items_ = set()

    # ========================================================
    # FEATURE ENGINEERING
    # ========================================================

    def engineer_features(
        self,
        df,
        is_training=True
    ):

        df = df.copy()

        df["day_of_week"] = (
            df["date"].dt.dayofweek
        )

        df["month"] = (
            df["date"].dt.month
        )

        df["is_weekend"] = (
            df["day_of_week"]
            .isin([5, 6])
            .astype(int)
        )

        df = df.sort_values(
            by=["item_id", "date"]
        ).reset_index(drop=True)

        df["lag_7"] = (
            df.groupby("item_id")[
                "sales_revenue"
            ].shift(7)
        )

        df["rolling_mean_7"] = (
            df.groupby("item_id")[
                "sales_revenue"
            ]
            .transform(
                lambda x:
                x.shift(1)
                .rolling(7)
                .mean()
            )
        )

        default_value = (
            df["sales_revenue"].mean()
            if is_training
            else 0.0
        )

        df["lag_7"] = df["lag_7"].fillna(0.0)

        df["rolling_mean_7"] = (
            df["rolling_mean_7"]
            .fillna(default_value)
        )

        return df

    # ========================================================
    # TRAIN
    # ========================================================

    def fit(self, train_df):

        item_counts = (
            train_df["item_id"]
            .value_counts()
        )

        self.warm_items_ = set(
            item_counts[
                item_counts >=
                self.history_threshold
            ].index
        )

        decomposed_df = (
            self.decomposer.fit_transform(
                train_df,
                "sales_revenue"
            )
        )

        processed_df = (
            self.engineer_features(
                decomposed_df,
                is_training=True
            )
        )

        warm_mask = (
            processed_df["item_id"]
            .isin(self.warm_items_)
        )

        warm_data = processed_df[warm_mask]

        cold_data = processed_df[~warm_mask]

        features = [

            "price",
            "product_category_encoded",
            "store_count",
            "day_of_week",
            "month",
            "is_weekend",
            "lag_7",
            "rolling_mean_7",
            "trend_component",
            "seasonal_component"

        ]

        if not warm_data.empty:

            self.warm_model.fit(
                warm_data[features],
                warm_data["sales_revenue"]
            )

        if not cold_data.empty:

            self.cold_model.fit(
                cold_data,
                cold_data["sales_revenue"]
            )

        else:

            self.cold_model.fit(
                processed_df,
                processed_df["sales_revenue"]
            )

        return self

    # ========================================================
    # PREDICT
    # ========================================================

    def predict(self, test_df):

        test_df = test_df.copy()

        processed_test = (
            self.engineer_features(
                test_df,
                is_training=False
            )
        )

        processed_test[
            "trend_component"
        ] = 0.0

        processed_test[
            "seasonal_component"
        ] = 0.0

        predictions = np.zeros(
            len(processed_test)
        )

        features = [

            "price",
            "product_category_encoded",
            "store_count",
            "day_of_week",
            "month",
            "is_weekend",
            "lag_7",
            "rolling_mean_7",
            "trend_component",
            "seasonal_component"

        ]

        for idx, row in (
            processed_test.iterrows()
        ):

            if (
                row["item_id"]
                in self.warm_items_
            ):

                pred_row = pd.DataFrame(
                    [row[features]]
                )

                predictions[idx] = (
                    self.warm_model
                    .predict(pred_row)[0]
                )

            else:

                pred_row = pd.DataFrame(
                    [row]
                )

                predictions[idx] = (
                    self.cold_model
                    .predict(pred_row)[0]
                )

        return predictions


# ============================================================
# LOAD DATA
# ============================================================

def load_and_preprocess_uploaded_data(
    filepath="stores_sales_forecasting.csv"
):

    print("-> Reading dataset...")

    df = pd.read_csv(
        filepath,
        encoding="latin1"
    )

    rename_map = {
        "Order Date": "date",
        "Product ID": "item_id",
        "Sales": "sales_revenue",
        "Postal Code": "store_count"
    }

    df = df.rename(
        columns=rename_map
    )

    df["date"] = pd.to_datetime(
        df["date"],
        format="mixed"
    )

    df["store_count"] = (
        df["store_count"]
        .fillna(0)
        .astype(int)
    )

    df["product_category_encoded"] = (
        df["Category"]
        .astype("category")
        .cat.codes
    )

    df["price"] = np.where(
        df["Quantity"] > 0,
        df["sales_revenue"] / df["Quantity"],
        df["sales_revenue"]
    )

    required_cols = [

        "date",
        "item_id",
        "price",
        "product_category_encoded",
        "store_count",
        "sales_revenue"

    ]

    df_cleaned = (
        df[required_cols]
        .dropna()
        .copy()
    )

    df_cleaned = (
        df_cleaned
        .sort_values(by="date")
        .reset_index(drop=True)
    )

    split_idx = int(
        len(df_cleaned) * 0.80
    )

    df_train = (
        df_cleaned
        .iloc[:split_idx]
        .copy()
    )

    df_test = (
        df_cleaned
        .iloc[split_idx:]
        .copy()
    )

    return df_train, df_test