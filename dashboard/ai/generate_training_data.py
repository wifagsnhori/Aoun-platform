from pathlib import Path
import numpy as np
import pandas as pd

# تحديد مجلد البيانات
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / 'training_data'

DATA_DIR.mkdir(exist_ok=True)

np.random.seed(42)

ROWS = 500


# ==================================
# 1. بيانات تصنيف الأيتام
# ==================================

def generate_orphan_data():

    age = np.random.randint(1, 18, ROWS)
    gender = np.random.randint(0, 2, ROWS)
    pending_needs = np.random.randint(0, 8, ROWS)
    health_needs = np.random.randint(0, 4, ROWS)
    total_cost = np.random.randint(0, 150000, ROWS)

    need_level = []

    for i in range(ROWS):

        if health_needs[i] >= 1 or pending_needs[i] >= 4:
            level = 'HIGH'

        elif pending_needs[i] >= 2 or total_cost[i] >= 50000:
            level = 'MEDIUM'

        else:
            level = 'LOW'

        need_level.append(level)

    return pd.DataFrame({
        'age': age,
        'gender': gender,
        'pending_needs': pending_needs,
        'health_needs': health_needs,
        'total_cost': total_cost,
        'need_level': need_level
    })


# ==================================
# 2. بيانات التنبؤ بالاحتياجات
# ==================================

def generate_needs_data():

    age = np.random.randint(1, 18, ROWS)
    gender = np.random.randint(0, 2, ROWS)
    pending_needs = np.random.randint(0, 8, ROWS)
    health_needs = np.random.randint(0, 4, ROWS)
    total_cost = np.random.randint(0, 150000, ROWS)
    education_needs = np.random.randint(0, 5, ROWS)
    food_needs = np.random.randint(0, 5, ROWS)

    high_need = []

    for i in range(ROWS):

        score = (
            pending_needs[i]
            + health_needs[i] * 2
            + education_needs[i]
            + food_needs[i]
        )

        high_need.append(
            1 if score >= 7 or total_cost[i] >= 100000 else 0
        )

    return pd.DataFrame({
        'age': age,
        'gender': gender,
        'pending_needs': pending_needs,
        'health_needs': health_needs,
        'total_cost': total_cost,
        'education_needs': education_needs,
        'food_needs': food_needs,
        'high_need_next_period': high_need
    })


# ==================================
# 3. بيانات تحليل الكفلاء
# ==================================

def generate_sponsor_data():

    total_sponsorships = np.random.randint(0, 10, ROWS)
    active_sponsorships = np.array([
        np.random.randint(0, n + 1)
        for n in total_sponsorships
    ])

    completed_payments = np.random.randint(0, 25, ROWS)
    pending_payments = np.random.randint(0, 10, ROWS)
    failed_payments = np.random.randint(0, 10, ROWS)

    total = (
        completed_payments
        + pending_payments
        + failed_payments
    )

    payment_rate = np.divide(
        completed_payments,
        total,
        out=np.zeros(ROWS, dtype=float),
        where=total != 0
    )

    will_continue = []

    for i in range(ROWS):

        score = (
            payment_rate[i] * 0.7
            + (active_sponsorships[i] > 0) * 0.3
            - failed_payments[i] * 0.025
        )

        will_continue.append(
            1 if score >= 0.45 else 0
        )

    return pd.DataFrame({
        'total_sponsorships': total_sponsorships,
        'active_sponsorships': active_sponsorships,
        'completed_payments': completed_payments,
        'pending_payments': pending_payments,
        'failed_payments': failed_payments,
        'payment_rate': payment_rate,
        'will_continue': will_continue
    })


# ==================================
# 4. بيانات المطابقة الذكية
# ==================================

def generate_matching_data():

    need_priority = np.random.randint(1, 4, ROWS)
    pending_needs = np.random.randint(0, 8, ROWS)
    health_needs = np.random.randint(0, 4, ROWS)
    total_cost = np.random.randint(0, 150000, ROWS)
    sponsor_load = np.random.randint(0, 8, ROWS)
    payment_rate = np.random.random(ROWS)
    active_sponsorships = np.random.randint(0, 8, ROWS)

    successful_match = []

    for i in range(ROWS):

        score = (
            need_priority[i] * 0.25
            + payment_rate[i] * 0.40
            + (sponsor_load[i] <= 2) * 0.20
            + (active_sponsorships[i] <= 2) * 0.15
        )

        successful_match.append(
            1 if score >= 0.65 else 0
        )

    return pd.DataFrame({
        'need_priority': need_priority,
        'pending_needs': pending_needs,
        'health_needs': health_needs,
        'total_cost': total_cost,
        'sponsor_load': sponsor_load,
        'payment_rate': payment_rate,
        'active_sponsorships': active_sponsorships,
        'successful_match': successful_match
    })


# ==================================
# حفظ ملفات التدريب
# ==================================

datasets = {
    'orphan_training.csv': generate_orphan_data(),
    'needs_training.csv': generate_needs_data(),
    'sponsor_training.csv': generate_sponsor_data(),
    'matching_training.csv': generate_matching_data()
}

for filename, data in datasets.items():

    data.to_csv(
        DATA_DIR / filename,
        index=False
    )

    print(
        f'{filename}: {len(data)} records created'
    )

print('\nAll training datasets created successfully.')
