
from pathlib import Path
from functools import lru_cache
import gc

import pandas as pd
import joblib

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)


BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / 'training_data'
MODEL_DIR = BASE_DIR / 'trained_models'

DATA_DIR.mkdir(exist_ok=True)
MODEL_DIR.mkdir(exist_ok=True)


def train_classifier(
    csv_name,
    model_name,
    features,
    target,
    min_rows=10
):
    """تدريب النموذج وتقييم كفاءته وحفظ نتائج التقييم."""

    file_path = DATA_DIR / csv_name

    if not file_path.exists():
        print(
            f'AI Training Error: File not found: {csv_name}',
            flush=True
        )
        return None

    try:
        data = pd.read_csv(file_path)

        required = features + [target]

        if not all(column in data.columns for column in required):
            print(
                f'AI Training Error: Missing columns in {csv_name}',
                flush=True
            )
            return None

        data = data[required].dropna()

        if len(data) < min_rows:
            print(
                f'AI Training Error: Insufficient rows in {csv_name}',
                flush=True
            )
            return None

        if data[target].nunique() < 2:
            print(
                f'AI Training Error: Target has only one class in {csv_name}',
                flush=True
            )
            return None

        X = data[features]
        y = data[target]

        # تقسيم البيانات إلى 80% تدريب و20% اختبار
        class_counts = y.value_counts()

        stratify_data = (
            y if class_counts.min() >= 2 else None
        )

        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y,
            test_size=0.20,
            random_state=42,
            stratify=stratify_data
        )

        # إنشاء نموذج التقييم
        evaluation_model = RandomForestClassifier(
            n_estimators=100,
            max_depth=8,
            random_state=42,
            class_weight='balanced',
            n_jobs=1
        )

        # التدريب على بيانات التدريب فقط
        evaluation_model.fit(
            X_train,
            y_train
        )

        # التنبؤ ببيانات الاختبار
        predictions = evaluation_model.predict(X_test)

        labels = sorted(
            y.unique().tolist(),
            key=str
        )

        # حساب مقاييس الكفاءة
        metrics = {
            'accuracy': round(
                accuracy_score(y_test, predictions),
                4
            ),
            'precision_weighted': round(
                precision_score(
                    y_test,
                    predictions,
                    average='weighted',
                    zero_division=0
                ),
                4
            ),
            'recall_weighted': round(
                recall_score(
                    y_test,
                    predictions,
                    average='weighted',
                    zero_division=0
                ),
                4
            ),
            'f1_weighted': round(
                f1_score(
                    y_test,
                    predictions,
                    average='weighted',
                    zero_division=0
                ),
                4
            ),
            'precision_macro': round(
                precision_score(
                    y_test,
                    predictions,
                    average='macro',
                    zero_division=0
                ),
                4
            ),
            'recall_macro': round(
                recall_score(
                    y_test,
                    predictions,
                    average='macro',
                    zero_division=0
                ),
                4
            ),
            'f1_macro': round(
                f1_score(
                    y_test,
                    predictions,
                    average='macro',
                    zero_division=0
                ),
                4
            ),
            'confusion_matrix': confusion_matrix(
                y_test,
                predictions,
                labels=labels
            ).tolist(),
            'classes': [
                str(label) for label in labels
            ],
            'training_samples': int(len(X_train)),
            'testing_samples': int(len(X_test)),
            'total_samples': int(len(data))
        }

        # طباعة نتائج التقييم
        print(
            f'\n========== AI MODEL EVALUATION: {model_name} ==========',
            flush=True
        )

        print(
            f"Accuracy: {metrics['accuracy']}",
            flush=True
        )

        print(
            f"Precision (Weighted): {metrics['precision_weighted']}",
            flush=True
        )

        print(
            f"Recall (Weighted): {metrics['recall_weighted']}",
            flush=True
        )

        print(
            f"F1-Score (Weighted): {metrics['f1_weighted']}",
            flush=True
        )

        print(
            f"Precision (Macro): {metrics['precision_macro']}",
            flush=True
        )

        print(
            f"Recall (Macro): {metrics['recall_macro']}",
            flush=True
        )

        print(
            f"F1-Score (Macro): {metrics['f1_macro']}",
            flush=True
        )

        print(
            f"Confusion Matrix: {metrics['confusion_matrix']}",
            flush=True
        )

        print(
            f"Training Samples: {metrics['training_samples']}",
            flush=True
        )

        print(
            f"Testing Samples: {metrics['testing_samples']}",
            flush=True
        )

        print(
            '=====================================================\n',
            flush=True
        )

        # إعادة تدريب النموذج على كامل البيانات
        # للاستفادة من جميع السجلات بعد انتهاء التقييم.
        model = RandomForestClassifier(
            n_estimators=100,
            max_depth=8,
            random_state=42,
            class_weight='balanced',
            n_jobs=1
        )

        model.fit(X, y)

        model_path = MODEL_DIR / model_name

        # حفظ النموذج وخصائصه ومقاييس تقييمه
        joblib.dump(
            {
                'model': model,
                'features': features,
                'target': target,
                'metrics': metrics
            },
            model_path,
            compress=3
        )

        _load_model_cached.cache_clear()

        del (
            data,
            X,
            y,
            X_train,
            X_test,
            y_train,
            y_test,
            evaluation_model,
            predictions,
            model
        )

        gc.collect()

        return load_model(model_name)['model']

    except Exception as error:
        print(
            f'AI Training Error ({model_name}): {error}',
            flush=True
        )
        gc.collect()
        return None


@lru_cache(maxsize=4)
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

    try:
        modified_time = model_path.stat().st_mtime_ns

        return _load_model_cached(
            model_name,
            modified_time
        )

    except Exception as error:
        print(
            f'AI Model Loading Error ({model_name}): {error}',
            flush=True
        )
        return None


def get_model_metrics(model_name):
    """استرجاع مقاييس تقييم النموذج المحفوظ."""

    saved = load_model(model_name)

    if saved is None:
        return None

    return saved.get('metrics')


def predict_probability(model_name, values):
    """حساب احتمالات التنبؤ باستخدام النموذج المدرب."""

    saved = load_model(model_name)

    if saved is None:
        return None

    try:
        model = saved['model']
        features = saved['features']

        X = pd.DataFrame(
            [[values.get(feature, 0) for feature in features]],
            columns=features
        )

        probabilities = model.predict_proba(X)[0]
        classes = model.classes_

        result = {}

        for index, class_name in enumerate(classes):
            result[str(class_name)] = round(
                float(probabilities[index]),
                4
            )

        return result

    except (ValueError, TypeError, KeyError) as error:
        print(
            f'AI Prediction Error ({model_name}): {error}',
            flush=True
        )
        return None

    except Exception as error:
        print(
            f'Unexpected AI Error ({model_name}): {error}',
            flush=True
        )
        return None
