"""Inference adapter for the UI-trained FT-Transformer bundle.

The adapter uses the saved preprocessing objects and final column schema from
Colab. It returns None when the real bundle is not installed, so app.py can
show its clearly-labelled demo estimate during development.
"""
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

MODEL_DIR = Path(__file__).parent / "model"
MODEL_PATH = MODEL_DIR / "ft_transformer_model.keras"
BUNDLE_PATH = MODEL_DIR / "preprocessor.joblib"


@lru_cache(maxsize=1)
def load_artifacts():
    if not MODEL_PATH.exists() or not BUNDLE_PATH.exists():
        return None, None

    import joblib
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers

    @keras.utils.register_keras_serializable(package="HealthAge")
    class FeatureTokenizer(layers.Layer):
        def __init__(self, embed_dim=32, **kwargs):
            super().__init__(**kwargs)
            self.embed_dim = embed_dim

        def build(self, input_shape):
            num_features = int(input_shape[-1])
            self.kernel = self.add_weight(name="kernel", shape=(num_features, self.embed_dim), initializer="glorot_uniform", trainable=True)
            self.bias = self.add_weight(name="bias", shape=(1, num_features, self.embed_dim), initializer="zeros", trainable=True)
            self.cls_token = self.add_weight(name="cls_token", shape=(1, 1, self.embed_dim), initializer="glorot_uniform", trainable=True)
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
            config.update({"embed_dim": self.embed_dim, "num_heads": self.num_heads, "ff_dim": self.ff_dim, "dropout_rate": self.dropout_rate})
            return config

    custom_objects = {
        "FeatureTokenizer": FeatureTokenizer,
        "ClassTokenExtract": ClassTokenExtract,
        "TransformerBlock": TransformerBlock,
    }
    # safe_mode=False is retained for compatibility with older exported files.
    model = tf.keras.models.load_model(
        MODEL_PATH,
        custom_objects=custom_objects,
        compile=False,
        safe_mode=False,
    )
    bundle = joblib.load(BUNDLE_PATH)
    return model, bundle


def build_input_frame(profile: Dict[str, Any], bundle: Dict[str, Any]) -> pd.DataFrame:
    """Build exactly the UI schema used by the Colab training script."""
    defaults = {
        "height": 170, "weight": 70, "bmi": 24.2,
        "systolic_bp": 120, "diastolic_bp": 80,
        "gender": "Female", "activity_level": "Moderate",
        "smoking": "Never", "alcohol": "None", "diet": "Balanced",
        "sleep": "Normal", "stress": "Low",
    }
    data = {key: profile.get(key, default) for key, default in defaults.items()}
    row = {
        "Height (cm)": data["height"], "Weight (kg)": data["weight"], "BMI": data["bmi"],
        "Systolic BP": data["systolic_bp"], "Diastolic BP": data["diastolic_bp"],
        "Gender": data["gender"], "Physical Activity Level": data["activity_level"],
        "Smoking Status": data["smoking"], "Alcohol Consumption": data["alcohol"],
        "Diet": data["diet"], "Sleep Patterns": data["sleep"], "Stress Levels": data["stress"],
    }
    return pd.DataFrame([row], columns=bundle["ui_columns"])


def transform_input(profile: Dict[str, Any], bundle: Dict[str, Any]) -> np.ndarray:
    frame = build_input_frame(profile, bundle)
    numeric_cols = bundle["numeric_cols"]
    categorical_cols = bundle["categorical_cols"]
    frame[numeric_cols] = bundle["num_imputer"].transform(frame[numeric_cols])
    frame[categorical_cols] = bundle["cat_imputer"].transform(frame[categorical_cols])
    encoded_values = bundle["encoder"].transform(frame[categorical_cols])
    encoded_categories = pd.DataFrame(encoded_values, columns=categorical_cols, index=frame.index)
    encoded = pd.concat([frame[numeric_cols].copy(), encoded_categories], axis=1)
    encoded = encoded.reindex(columns=bundle["final_columns"], fill_value=0)
    scale_cols = bundle["feature_scaler_cols"]
    encoded[scale_cols] = bundle["feature_scaler"].transform(encoded[scale_cols])
    return encoded.to_numpy(dtype=np.float32)


def _predict_age_raw(profile: Dict[str, Any], model, bundle: Dict[str, Any]) -> float:
    x_user = transform_input(profile, bundle)
    prediction_scaled = model.predict(x_user, verbose=0)
    predicted_age = bundle["target_scaler"].inverse_transform(prediction_scaled).ravel()[0]
    return float(np.clip(predicted_age, 18.0, 100.0))


def estimate_influential_factors(profile: Dict[str, Any], model, bundle: Dict[str, Any], base_age: float):
    """Estimate factor importance by changing one input at a time.

    This is a model-sensitivity explanation, not a causal medical conclusion.
    """
    scenarios = []
    height = float(profile.get("height") or 170)
    current_bmi = float(profile.get("bmi") or 24.0)
    target_weight = 22.5 * (height / 100.0) ** 2
    if abs(current_bmi - 22.5) > 0.1:
        bmi_case = dict(profile)
        bmi_case["weight"] = round(target_weight, 1)
        bmi_case["bmi"] = 22.5
        scenarios.append(("BMI", bmi_case))
    if profile.get("activity_level") != "High":
        activity_case = dict(profile)
        activity_case["activity_level"] = "High"
        scenarios.append(("Physical activity", activity_case))
    if profile.get("sleep") != "Normal":
        sleep_case = dict(profile)
        sleep_case["sleep"] = "Normal"
        scenarios.append(("Sleep quality", sleep_case))
    if profile.get("stress") != "Low":
        stress_case = dict(profile)
        stress_case["stress"] = "Low"
        scenarios.append(("Stress level", stress_case))
    if profile.get("smoking") != "Never":
        smoking_case = dict(profile)
        smoking_case["smoking"] = "Never"
        scenarios.append(("Smoking", smoking_case))
    if profile.get("diet") != "Balanced":
        diet_case = dict(profile)
        diet_case["diet"] = "Balanced"
        scenarios.append(("Diet", diet_case))

    effects = []
    for name, scenario in scenarios:
        scenario_age = _predict_age_raw(scenario, model, bundle)
        effects.append((name, abs(scenario_age - base_age), scenario_age - base_age))
    effects.sort(key=lambda item: item[1], reverse=True)
    max_effect = max((item[1] for item in effects), default=0.0)
    if max_effect == 0:
        return []
    return [(name, round(effect / max_effect, 3)) for name, effect, _ in effects[:5]]


def predict_with_model(profile: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    model, bundle = load_artifacts()
    if model is None or bundle is None:
        return None
    x_user = transform_input(profile, bundle)
    expected_features = int(model.input_shape[-1])
    if x_user.shape[1] != expected_features:
        raise ValueError(f"Feature mismatch: adapter produced {x_user.shape[1]}, model expects {expected_features}")
    predicted_age = _predict_age_raw(profile, model, bundle)
    factors = estimate_influential_factors(profile, model, bundle, predicted_age)
    return {"predicted_age": round(predicted_age, 1), "factors": factors, "demo": False}
