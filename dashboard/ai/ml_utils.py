from pathlib import Path
from functools import lru_cache

import pandas as pd
import joblib

from sklearn.ensemble import RandomForestClassifier


BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / 'training_data'
MODEL_DIR = BASE_DIR / 'trained_models'

DATA_DIR.mkdir(exist_ok=True)
MODEL_DIR.mkdir(exist_ok=True)


def train_classifier(csv_name, model_name, features, target, min_rows=10):
    """تدريب نموذج تصنيف باستخدام بيانات CSV."""

    file_path = DATA_DIR / csv_name

    if not file_path.exists():
        return None

    data = pd.read_csv(file_path)

    required = features + [target]

    if not all(column in data.columns for column in required):
        return None

    data = data[required].dropna()

    if len(data) < min_rows:
        return None

    if data[target].nunique() < 2:
        return None

    X = data[features]
    y = data[target]

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=8,
        random_state=42,
        class_weight='balanced',
        n_jobs=1
    )

    model.fit(X, y)

    model_path = MODEL_DIR / model_name

    joblib.dump(
        {
            'model': model,
            'features': features,
            'target': target
        },
        model_path
    )

    # إلغاء النسخة القديمة من الذاكرة بعد إعادة التدريب
    _load_model_cashed.cache_clear()

    return model


@lru_cache(maxsize=8)
def _load_model_cached(model_name, modified_time):
    """تحميل النموذج مرة واحدة وتخزينه مؤقتاً."""

    model_path = MODEL_DIR / model_name

    if not model_path.exists():
        return None

    return joblib.load(model_path)


def load_model(model_name):
    """تحميل النموذج مع الاستفادة من التخزين المؤقت."""

    model_path = MODEL_DIR / model_name

    if not model_path.exists():
        return None

    modified_time = model_path.stat().st_mtime_ns

    return _load_model_cached(model_name, modified_time)


def predict_probability(model_name, values):
    """حساب احتمالات التنبؤ باستخدام النموذج المدرب."""

    saved = load_model(model_name)

    if saved is None:
        return None

    model = saved['model']
    features = saved['features']

    try:
        X = pd.DataFrame(
            [values],
            columns=features
        )

        probabilities = model.predict_proba(X)[0]
        classes = model.classes_

        result = {}

        for index, class_name in enumerate(classes):
            result[str(class_name)] = round(
                float(probabilities[index]), 4
            )

        return result

    except (ValueError, TypeError, KeyError) as error:
        print(f'AI Prediction Error ({model_name}): {error}')
        return None

