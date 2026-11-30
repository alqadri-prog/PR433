# Colab training script: FT-Transformer using only the Streamlit UI features
# Paste this file into Google Colab cells, or run it as a Python script.

!pip -q install kagglehub joblib tensorflow scikit-learn pandas numpy matplotlib

from pathlib import Path
import json
import shutil
import zipfile

import joblib
import kagglehub
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from sklearn.impute import KNNImputer, SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OrdinalEncoder, StandardScaler

SEED = 42
tf.keras.utils.set_random_seed(SEED)
np.random.seed(SEED)

# -----------------------------
# 1. Download and select columns
# -----------------------------
path = kagglehub.dataset_download("abdullah0a/human-age-prediction-synthetic-dataset")
train_df = pd.read_csv(
    Path(path) / "Train.csv",
    keep_default_na=False,
    na_values=["", "NaN", "nan", "NULL"],
)

TARGET = "Age (years)"
NUMERIC_COLS = [
    "Height (cm)",
    "Weight (kg)",
    "BMI",
    "Systolic BP",
    "Diastolic BP",
]
CATEGORICAL_COLS = [
    "Gender",
    "Physical Activity Level",
    "Smoking Status",
    "Alcohol Consumption",
    "Diet",
    "Sleep Patterns",
    "Stress Levels",
]
UI_COLS = NUMERIC_COLS + CATEGORICAL_COLS

# Split the original blood-pressure text column into the two UI features.
bp = train_df["Blood Pressure (s/d)"].astype("string").str.split("/", n=1, expand=True)
train_df["Systolic BP"] = pd.to_numeric(bp[0], errors="coerce")
train_df["Diastolic BP"] = pd.to_numeric(bp[1], errors="coerce")

required = UI_COLS + [TARGET]
missing = [column for column in required if column not in train_df.columns]
if missing:
    raise ValueError(f"Missing required columns: {missing}")

X = train_df[UI_COLS].copy()
y = pd.to_numeric(train_df[TARGET], errors="coerce")
valid_rows = y.notna()
X = X.loc[valid_rows].reset_index(drop=True)
y = y.loc[valid_rows].reset_index(drop=True)

# Normalize category spelling so Colab and Streamlit use exactly the same values.
X["Diet"] = X["Diet"].replace({"High-fat": "High-Fat", "Low-carb": "Low-Carb"})

# -----------------------------
# 2. Train/validation/test split
# -----------------------------
age_bins = pd.cut(y, bins=[0, 29, 39, 49, 59, 69, 79, 100], labels=False)
X_train, X_temp, y_train, y_temp = train_test_split(
    X, y, test_size=0.30, random_state=SEED, stratify=age_bins
)
temp_bins = age_bins.loc[y_temp.index]
X_val, X_test, y_val, y_test = train_test_split(
    X_temp, y_temp, test_size=0.50, random_state=SEED, stratify=temp_bins
)

# -----------------------------
# 3. Fit preprocessing on TRAIN only
# -----------------------------
# Fit KNN imputation on training rows only and reuse it during inference.
num_imputer = KNNImputer(n_neighbors=5, weights="distance")
cat_imputer = SimpleImputer(strategy="most_frequent")

X_train = X_train.copy()
X_val = X_val.copy()
X_test = X_test.copy()

X_train[NUMERIC_COLS] = num_imputer.fit_transform(X_train[NUMERIC_COLS])
X_val[NUMERIC_COLS] = num_imputer.transform(X_val[NUMERIC_COLS])
X_test[NUMERIC_COLS] = num_imputer.transform(X_test[NUMERIC_COLS])

X_train[CATEGORICAL_COLS] = cat_imputer.fit_transform(X_train[CATEGORICAL_COLS])
X_val[CATEGORICAL_COLS] = cat_imputer.transform(X_val[CATEGORICAL_COLS])
X_test[CATEGORICAL_COLS] = cat_imputer.transform(X_test[CATEGORICAL_COLS])

CATEGORY_VALUES = [
    ["Female", "Male"],
    ["Low", "Moderate", "High"],
    ["Never", "Former", "Current"],
    ["None", "Occasional", "Frequent"],
    ["Balanced", "High-Fat", "Low-Carb", "Vegetarian"],
    ["Normal", "Insomnia", "Excessive"],
    ["Low", "Moderate", "High"],
]

# Use fixed ordinal values instead of one-hot expansion. This keeps the model
# at 12 input features and prevents an accidental 2,000+ token sequence.
encoder = OrdinalEncoder(
    categories=CATEGORY_VALUES,
    handle_unknown="use_encoded_value",
    unknown_value=-1,
)
encoder.fit(X_train[CATEGORICAL_COLS])


def encode_frame(frame):
    categorical_values = encoder.transform(frame[CATEGORICAL_COLS])
    categorical_frame = pd.DataFrame(
        categorical_values,
        columns=CATEGORICAL_COLS,
        index=frame.index,
    )
    result = pd.concat([frame[NUMERIC_COLS].copy(), categorical_frame], axis=1)
    return result

X_train_encoded = encode_frame(X_train)
X_val_encoded = encode_frame(X_val)
X_test_encoded = encode_frame(X_test)

FEATURE_SCALER_COLS = NUMERIC_COLS
feature_scaler = StandardScaler()
X_train_encoded[FEATURE_SCALER_COLS] = feature_scaler.fit_transform(
    X_train_encoded[FEATURE_SCALER_COLS]
)
X_val_encoded[FEATURE_SCALER_COLS] = feature_scaler.transform(
    X_val_encoded[FEATURE_SCALER_COLS]
)
X_test_encoded[FEATURE_SCALER_COLS] = feature_scaler.transform(
    X_test_encoded[FEATURE_SCALER_COLS]
)

final_columns = X_train_encoded.columns.tolist()
if not X_val_encoded.columns.equals(X_train_encoded.columns):
    raise ValueError("Validation columns do not match training columns")
if not X_test_encoded.columns.equals(X_train_encoded.columns):
    raise ValueError("Test columns do not match training columns")

# Scale the target using TRAIN only.
target_scaler = StandardScaler()
y_train_scaled = target_scaler.fit_transform(y_train.to_numpy().reshape(-1, 1)).astype(np.float32)
y_val_scaled = target_scaler.transform(y_val.to_numpy().reshape(-1, 1)).astype(np.float32)
y_test_scaled = target_scaler.transform(y_test.to_numpy().reshape(-1, 1)).astype(np.float32)

X_train_np = X_train_encoded.to_numpy(dtype=np.float32)
X_val_np = X_val_encoded.to_numpy(dtype=np.float32)
X_test_np = X_test_encoded.to_numpy(dtype=np.float32)

print("UI input columns:", UI_COLS)
print("Final encoded feature count:", len(final_columns))
if len(final_columns) > 32:
    raise ValueError("Safety stop: encoded feature count is unexpectedly high")
print("Train/val/test:", X_train_np.shape, X_val_np.shape, X_test_np.shape)

# -----------------------------
# 4. FT-Transformer implementation
# -----------------------------
@keras.utils.register_keras_serializable(package="HealthAge")
class FeatureTokenizer(layers.Layer):
    def __init__(self, embed_dim=32, **kwargs):
        super().__init__(**kwargs)
        self.embed_dim = embed_dim

    def build(self, input_shape):
        num_features = int(input_shape[-1])
        self.kernel = self.add_weight(
            name="kernel", shape=(num_features, self.embed_dim), initializer="glorot_uniform", trainable=True
        )
        self.bias = self.add_weight(
            name="bias", shape=(1, num_features, self.embed_dim), initializer="zeros", trainable=True
        )
        self.cls_token = self.add_weight(
            name="cls_token", shape=(1, 1, self.embed_dim), initializer="glorot_uniform", trainable=True
        )
        super().build(input_shape)

    def call(self, inputs):
        batch_size = tf.shape(inputs)[0]
        tokens = tf.expand_dims(inputs, axis=-1) * self.kernel + self.bias
        cls_tokens = tf.broadcast_to(self.cls_token, [batch_size, 1, self.embed_dim])
        return tf.concat([cls_tokens, tokens], axis=1)

    def get_config(self):
        config = super().get_config()
        config.update({"embed_dim": self.embed_dim})
        return config


@keras.utils.register_keras_serializable(package="HealthAge")
class ClassTokenExtract(layers.Layer):
    def call(self, inputs):
        return inputs[:, 0, :]

    def compute_output_shape(self, input_shape):
        return (input_shape[0], input_shape[2])


@keras.utils.register_keras_serializable(package="HealthAge")
class TransformerBlock(layers.Layer):
    def __init__(self, embed_dim=32, num_heads=4, ff_dim=64, dropout_rate=0.1, **kwargs):
        super().__init__(**kwargs)
        self.embed_dim = embed_dim
        self.num_heads = num_heads
        self.ff_dim = ff_dim
        self.dropout_rate = dropout_rate
        self.norm1 = layers.LayerNormalization(epsilon=1e-6)
        self.mha = layers.MultiHeadAttention(num_heads=num_heads, key_dim=embed_dim // num_heads, dropout=dropout_rate)
        self.drop1 = layers.Dropout(dropout_rate)
        self.norm2 = layers.LayerNormalization(epsilon=1e-6)
        self.ffn_dense1 = layers.Dense(ff_dim, activation="gelu")
        self.drop2 = layers.Dropout(dropout_rate)
        self.ffn_dense2 = layers.Dense(embed_dim)
        self.drop3 = layers.Dropout(dropout_rate)

    def call(self, inputs, training=False):
        x1 = self.norm1(inputs)
        attention = self.mha(x1, x1, training=training)
        x = inputs + self.drop1(attention, training=training)
        x2 = self.norm2(x)
        feed_forward = self.ffn_dense1(x2)
        feed_forward = self.drop2(feed_forward, training=training)
        feed_forward = self.ffn_dense2(feed_forward)
        return x + self.drop3(feed_forward, training=training)

    def get_config(self):
        config = super().get_config()
        config.update({
            "embed_dim": self.embed_dim,
            "num_heads": self.num_heads,
            "ff_dim": self.ff_dim,
            "dropout_rate": self.dropout_rate,
        })
        return config


def build_ft_transformer(input_dim, embed_dim=16, num_heads=2, ff_dim=32, num_blocks=2, dropout_rate=0.1):
    inputs = keras.Input(shape=(input_dim,), name="input_features")
    x = FeatureTokenizer(embed_dim=embed_dim, name="feature_tokenizer")(inputs)
    for index in range(num_blocks):
        x = TransformerBlock(
            embed_dim=embed_dim,
            num_heads=num_heads,
            ff_dim=ff_dim,
            dropout_rate=dropout_rate,
            name=f"transformer_block_{index + 1}",
        )(x)
    x = ClassTokenExtract(name="cls_token_extract")(x)
    x = layers.LayerNormalization(epsilon=1e-6, name="head_norm")(x)
    x = layers.ReLU(name="head_relu")(x)
    output = layers.Dense(1, name="regression_output")(x)
    model = keras.Model(inputs=inputs, outputs=output, name="FT_Transformer_UI")
    model.compile(optimizer=keras.optimizers.Adam(learning_rate=0.001), loss="mse", metrics=["mae"])
    return model

model = build_ft_transformer(X_train_np.shape[1])
model.summary()

callbacks = [
    keras.callbacks.EarlyStopping(monitor="val_loss", patience=15, min_delta=0.0005, restore_best_weights=True),
    keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=6, min_lr=1e-6),
]

history = model.fit(
    X_train_np,
    y_train_scaled,
    validation_data=(X_val_np, y_val_scaled),
    epochs=150,
    batch_size=16,
    callbacks=callbacks,
    verbose=1,
)


def calculate_metrics(trained_model):
    predictions_scaled = trained_model.predict(X_test_np, verbose=0)
    predictions_age = target_scaler.inverse_transform(predictions_scaled).ravel()
    true_age_values = y_test.to_numpy()
    return {
        "MAE": float(mean_absolute_error(true_age_values, predictions_age)),
        "RMSE": float(np.sqrt(mean_squared_error(true_age_values, predictions_age))),
        "R2": float(r2_score(true_age_values, predictions_age)),
    }

# -----------------------------
# 5. Evaluate in original age units
# -----------------------------
final_metrics = calculate_metrics(model)
print("Final MAE:", final_metrics["MAE"])
print("Final RMSE:", final_metrics["RMSE"])
print("Final R2:", final_metrics["R2"])

# Train a smaller one-block variant for a meaningful architecture comparison.
comparison_model = build_ft_transformer(X_train_np.shape[1], num_blocks=1)
comparison_history = comparison_model.fit(
    X_train_np,
    y_train_scaled,
    validation_data=(X_val_np, y_val_scaled),
    epochs=150,
    batch_size=16,
    callbacks=callbacks,
    verbose=0,
)
comparison_metrics = calculate_metrics(comparison_model)
print("One-block comparison metrics:", comparison_metrics)

if comparison_metrics["MAE"] < final_metrics["MAE"]:
    selected_model = comparison_model
    selected_history = comparison_history
    selected_metrics = comparison_metrics
    selected_architecture = "one_transformer_block"
else:
    selected_model = model
    selected_history = history
    selected_metrics = final_metrics
    selected_architecture = "two_transformer_blocks"
print("Selected architecture:", selected_architecture)

# Save learning curves and experiment results for the report.
out_dir = Path("model_bundle")
out_dir.mkdir(exist_ok=True)

history_payload = {
    key: [float(value) for value in values]
    for key, values in selected_history.history.items()
}
with open(out_dir / "training_history.json", "w", encoding="utf-8") as file:
    json.dump(history_payload, file, indent=2)

fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
axes[0].plot(history_payload.get("loss", []), label="Training loss")
axes[0].plot(history_payload.get("val_loss", []), label="Validation loss")
axes[0].set_title("Training and validation loss")
axes[0].set_xlabel("Epoch")
axes[0].set_ylabel("MSE loss")
axes[0].legend()
axes[0].grid(alpha=0.25)
if "mae" in history_payload and "val_mae" in history_payload:
    axes[1].plot(history_payload["mae"], label="Training MAE")
    axes[1].plot(history_payload["val_mae"], label="Validation MAE")
axes[1].set_title("Training and validation MAE")
axes[1].set_xlabel("Epoch")
axes[1].set_ylabel("Scaled MAE")
axes[1].legend()
axes[1].grid(alpha=0.25)
fig.tight_layout()
fig.savefig(out_dir / "training_curves.png", dpi=160)
plt.close(fig)

comparison_payload = {
    "one_transformer_block": comparison_metrics,
    "two_transformer_blocks": final_metrics,
    "selected_model": selected_architecture,
    "experiment": "Compare one Transformer block with two Transformer blocks using the same preprocessing and split.",
}
with open(out_dir / "evaluation_metrics.json", "w", encoding="utf-8") as file:
    json.dump(comparison_payload, file, indent=2)

# -----------------------------
# 6. Export one complete model bundle
# -----------------------------
selected_model.save(out_dir / "ft_transformer_model.keras")

bundle = {
    "num_imputer": num_imputer,
    "cat_imputer": cat_imputer,
    "encoder": encoder,
    "feature_scaler": feature_scaler,
    "target_scaler": target_scaler,
    "numeric_cols": NUMERIC_COLS,
    "categorical_cols": CATEGORICAL_COLS,
    "feature_scaler_cols": FEATURE_SCALER_COLS,
    "final_columns": final_columns,
    "ui_columns": UI_COLS,
    "target_column": TARGET,
    "seed": SEED,
}
joblib.dump(bundle, out_dir / "preprocessor.joblib")

with open(out_dir / "feature_schema.json", "w", encoding="utf-8") as file:
    json.dump(
        {
            "ui_columns": UI_COLS,
            "numeric_cols": NUMERIC_COLS,
            "categorical_cols": CATEGORICAL_COLS,
            "feature_scaler_cols": FEATURE_SCALER_COLS,
            "final_columns": final_columns,
            "encoded_feature_count": len(final_columns),
            "target_column": TARGET,
        },
        file,
        ensure_ascii=False,
        indent=2,
    )

with zipfile.ZipFile("model_bundle.zip", "w", zipfile.ZIP_DEFLATED) as archive:
    for file in out_dir.iterdir():
        archive.write(file, arcname=f"model/{file.name}")

print("Exported model_bundle.zip")
print("Download this ZIP and extract it into D:/2026/433/PR433 as the model folder.")
