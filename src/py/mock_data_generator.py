"""饮食医嘱闭环追踪系统 - 模拟数据生成器

生成1000+条模拟患者日期记录，包含各类异常模式：
- 正常记录（70%）
- 饮食类型错误（10%）
- 遗漏送餐（5%）
- 进食记录缺失（8%）
- 多送餐（3%）
- 送餐时间异常（4%）
"""

import json
import random
from datetime import datetime, timedelta
from pathlib import Path

try:
    from .models import MealType
except ImportError:
    from models import MealType

# 科室列表
DEPARTMENTS = [
    "内分泌科",
    "心内科",
    "肾内科",
    "消化内科",
    "呼吸内科",
    "神经内科",
    "肿瘤内科",
    "老年病科",
]

# 饮食类型列表
DIET_TYPES = [
    "糖尿病饮食",
    "低盐饮食",
    "低脂饮食",
    "流质饮食",
    "半流质饮食",
    "高蛋白饮食",
    "低蛋白饮食",
    "普食",
]

# 异常比例配置
ANOMALY_RATES = {
    "normal": 0.70,           # 正常记录
    "type_mismatch": 0.10,   # 饮食类型错误
    "delivery_omission": 0.05,  # 遗漏送餐
    "eating_omission": 0.08,  # 进食记录缺失
    "multi_delivery": 0.03,   # 多送餐
    "delivery_time_abnormal": 0.04,  # 送餐时间异常
}

# 确保比例总和为1
assert sum(ANOMALY_RATES.values()) == 1.0, "异常比例总和必须为1"


def _random_date(start_date: datetime, end_date: datetime) -> datetime:
    """返回start_date和end_date之间的随机日期时间"""
    delta = end_date - start_date
    random_days = random.randint(0, delta.days)
    random_seconds = random.randint(0, 86399)  # 一天内的秒数
    return start_date + timedelta(days=random_days, seconds=random_seconds)


def _get_anomaly_type() -> str:
    """根据异常比例返回异常类型"""
    r = random.random()
    cumulative = 0.0
    for anomaly_type, rate in ANOMALY_RATES.items():
        cumulative += rate
        if r < cumulative:
            return anomaly_type
    return "normal"


def _generate_patient_records(
    patient_id: str,
    dept: str,
    base_date: datetime,
    anomaly_type: str,
    ordered_diet_type: str,
    meal_type: MealType,
) -> dict:
    """为单个患者生成一条记录的所有三个节点数据

    Returns:
        dict含 keys: order, delivery, eating（可能为None）
    """
    result = {
        "order": None,
        "deliveries": [],  # 可能多条（多送餐场景）
        "eating": None,
    }

    # 1. 生成饮食医嘱
    order_time = base_date.replace(hour=7, minute=0, second=0)
    result["order"] = {
        "patient_id": patient_id,
        "dept": dept,
        "order_time": order_time.isoformat(),
        "diet_type": ordered_diet_type,
        "meal_type": meal_type.value,
        "record_id": f"ORD_{patient_id}_{base_date.strftime('%Y%m%d')}_{meal_type.value}",
    }

    if anomaly_type == "normal":
        # 正常：送餐时间在医嘱后15-30分钟，进食在送餐后10-20分钟
        delivery_time = order_time + timedelta(minutes=random.randint(15, 30))
        eating_time = delivery_time + timedelta(minutes=random.randint(10, 20))

        delivered_diet_type = ordered_diet_type
        result["deliveries"].append({
            "patient_id": patient_id,
            "delivery_time": delivery_time.isoformat(),
            "diet_type": delivered_diet_type,
            "meal_type": meal_type.value,
            "delivery_id": f"DEL_{patient_id}_{base_date.strftime('%Y%m%d')}_{meal_type.value}",
            "dept": dept,
        })
        result["eating"] = {
            "patient_id": patient_id,
            "record_time": eating_time.isoformat(),
            "ate": True,
            "eating_ratio": random.choice([0.5, 0.75, 1.0, 1.0]),  # 偶有部分进食
            "meal_type": meal_type.value,
            "record_id": f"EAT_{patient_id}_{base_date.strftime('%Y%m%d')}_{meal_type.value}",
        }

    elif anomaly_type == "type_mismatch":
        # 饮食类型错误：送餐了，但类型不匹配
        delivery_time = order_time + timedelta(minutes=random.randint(15, 30))
        eating_time = delivery_time + timedelta(minutes=random.randint(10, 20))

        # 随机选一个不同的饮食类型
        other_diets = [d for d in DIET_TYPES if d != ordered_diet_type]
        delivered_diet_type = random.choice(other_diets)

        result["deliveries"].append({
            "patient_id": patient_id,
            "delivery_time": delivery_time.isoformat(),
            "diet_type": delivered_diet_type,
            "meal_type": meal_type.value,
            "delivery_id": f"DEL_{patient_id}_{base_date.strftime('%Y%m%d')}_{meal_type.value}",
            "dept": dept,
        })
        result["eating"] = {
            "patient_id": patient_id,
            "record_time": eating_time.isoformat(),
            "ate": True,
            "eating_ratio": 1.0,
            "meal_type": meal_type.value,
            "record_id": f"EAT_{patient_id}_{base_date.strftime('%Y%m%d')}_{meal_type.value}",
        }

    elif anomaly_type == "delivery_omission":
        # 遗漏送餐：有医嘱，无送餐，无进食
        result["deliveries"] = []
        result["eating"] = None

    elif anomaly_type == "eating_omission":
        # 进食记录缺失：有医嘱，有送餐，无进食记录
        delivery_time = order_time + timedelta(minutes=random.randint(15, 30))
        result["deliveries"].append({
            "patient_id": patient_id,
            "delivery_time": delivery_time.isoformat(),
            "diet_type": ordered_diet_type,
            "meal_type": meal_type.value,
            "delivery_id": f"DEL_{patient_id}_{base_date.strftime('%Y%m%d')}_{meal_type.value}",
            "dept": dept,
        })
        result["eating"] = None

    elif anomaly_type == "multi_delivery":
        # 多送餐：同一餐次送多次（以最后一次为准）
        delivery_time1 = order_time + timedelta(minutes=random.randint(10, 20))
        delivery_time2 = order_time + timedelta(minutes=random.randint(25, 40))
        eating_time = delivery_time2 + timedelta(minutes=random.randint(10, 20))

        result["deliveries"].append({
            "patient_id": patient_id,
            "delivery_time": delivery_time1.isoformat(),
            "diet_type": ordered_diet_type,
            "meal_type": meal_type.value,
            "delivery_id": f"DEL_{patient_id}_{base_date.strftime('%Y%m%d')}_{meal_type.value}_1",
            "dept": dept,
        })
        result["deliveries"].append({
            "patient_id": patient_id,
            "delivery_time": delivery_time2.isoformat(),
            "diet_type": ordered_diet_type,
            "meal_type": meal_type.value,
            "delivery_id": f"DEL_{patient_id}_{base_date.strftime('%Y%m%d')}_{meal_type.value}_2",
            "dept": dept,
        })
        result["eating"] = {
            "patient_id": patient_id,
            "record_time": eating_time.isoformat(),
            "ate": True,
            "eating_ratio": 1.0,
            "meal_type": meal_type.value,
            "record_id": f"EAT_{patient_id}_{base_date.strftime('%Y%m%d')}_{meal_type.value}",
        }

    elif anomaly_type == "delivery_time_abnormal":
        # 送餐时间异常：太早或太晚
        # 随机选择：太早（医嘱前）或太晚（医嘱后60分钟以上）
        if random.choice([True, False]):
            # 太早：送餐在医嘱之前
            delivery_time = order_time - timedelta(minutes=random.randint(10, 30))
        else:
            # 太晚：送餐在医嘱后60分钟以上
            delivery_time = order_time + timedelta(minutes=random.randint(60, 90))

        # 进食时间相应调整
        if delivery_time < order_time:
            eating_time = order_time + timedelta(minutes=random.randint(10, 20))
        else:
            eating_time = delivery_time + timedelta(minutes=random.randint(10, 20))

        result["deliveries"].append({
            "patient_id": patient_id,
            "delivery_time": delivery_time.isoformat(),
            "diet_type": ordered_diet_type,
            "meal_type": meal_type.value,
            "delivery_id": f"DEL_{patient_id}_{base_date.strftime('%Y%m%d')}_{meal_type.value}",
            "dept": dept,
        })
        result["eating"] = {
            "patient_id": patient_id,
            "record_time": eating_time.isoformat(),
            "ate": True,
            "eating_ratio": 1.0,
            "meal_type": meal_type.value,
            "record_id": f"EAT_{patient_id}_{base_date.strftime('%Y%m%d')}_{meal_type.value}",
        }

    return result


def generate_mock_data(
    num_patients: int = 200,
    days: int = 6,
    output_dir: str = "data",
) -> dict:
    """生成完整的模拟数据集

    Args:
        num_patients: 患者数量（默认200）
        days: 数据天数（默认6天，覆盖一周工作日）
        output_dir: 输出目录

    Returns:
        包含生成统计信息的字典
    """
    # 时间范围：最近days天
    end_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    start_date = end_date - timedelta(days=days - 1)

    # 存储所有数据
    all_orders = []
    all_deliveries = []
    all_eating_records = []

    # 统计信息
    stats = {k: 0 for k in ANOMALY_RATES.keys()}
    stats["total"] = 0

    # 按科室统计
    dept_stats = {dept: 0 for dept in DEPARTMENTS}

    # 生成数据
    for patient_idx in range(num_patients):
        patient_id = f"P{patient_idx + 1:04d}"
        dept = random.choice(DEPARTMENTS)
        dept_stats[dept] += 1

        # 为该患者生成days天的数据
        for day_offset in range(days):
            base_date = start_date + timedelta(days=day_offset)

            # 跳过周末（约20%概率跳过周六，50%概率跳过周日）
            weekday = base_date.weekday()
            if weekday == 5 and random.random() < 0.2:
                continue
            if weekday == 6 and random.random() < 0.5:
                continue

            # 随机选择餐次（每个患者每天可能有1-3餐）
            meal_types = random.sample(
                list(MealType),
                k=random.randint(1, 3)
            )

            for meal_type in meal_types:
                # 决定异常类型
                anomaly_type = _get_anomaly_type()
                stats[anomaly_type] += 1
                stats["total"] += 1

                # 随机选择饮食类型
                ordered_diet_type = random.choice(DIET_TYPES)

                # 生成记录
                record = _generate_patient_records(
                    patient_id=patient_id,
                    dept=dept,
                    base_date=base_date,
                    anomaly_type=anomaly_type,
                    ordered_diet_type=ordered_diet_type,
                    meal_type=meal_type,
                )

                # 添加到列表
                all_orders.append(record["order"])
                all_deliveries.extend(record["deliveries"])
                if record["eating"]:
                    all_eating_records.append(record["eating"])

    # 创建输出目录
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # 写入文件
    orders_file = output_path / "mock_orders.json"
    deliveries_file = output_path / "mock_deliveries.json"
    eating_file = output_path / "mock_eating_records.json"

    with open(orders_file, "w", encoding="utf-8") as f:
        json.dump(all_orders, f, ensure_ascii=False, indent=2)

    with open(deliveries_file, "w", encoding="utf-8") as f:
        json.dump(all_deliveries, f, ensure_ascii=False, indent=2)

    with open(eating_file, "w", encoding="utf-8") as f:
        json.dump(all_eating_records, f, ensure_ascii=False, indent=2)

    return {
        "stats": stats,
        "dept_stats": dept_stats,
        "files": {
            "orders": str(orders_file),
            "deliveries": str(deliveries_file),
            "eating_records": str(eating_file),
        },
        "record_counts": {
            "orders": len(all_orders),
            "deliveries": len(all_deliveries),
            "eating_records": len(all_eating_records),
        },
    }


def main():
    """CLI入口"""
    import argparse

    parser = argparse.ArgumentParser(description="生成模拟饮食医嘱数据")
    parser.add_argument(
        "--patients", type=int, default=200,
        help="患者数量（默认200）"
    )
    parser.add_argument(
        "--days", type=int, default=6,
        help="数据天数（默认6天）"
    )
    parser.add_argument(
        "--output-dir", type=str, default="data",
        help="输出目录（默认data）"
    )
    args = parser.parse_args()

    result = generate_mock_data(
        num_patients=args.patients,
        days=args.days,
        output_dir=args.output_dir,
    )

    print("=" * 60)
    print("模拟数据生成完成")
    print("=" * 60)
    print(f"患者数量: {args.patients}")
    print(f"数据天数: {args.days}")
    print(f"\n生成记录数:")
    print(f"  饮食医嘱: {result['record_counts']['orders']} 条")
    print(f"  送餐记录: {result['record_counts']['deliveries']} 条")
    print(f"  进食记录: {result['record_counts']['eating_records']} 条")
    print(f"\n异常分布:")
    for anomaly_type, count in result["stats"].items():
        if anomaly_type == "total":
            continue
        rate = count / result["stats"]["total"] * 100
        print(f"  {anomaly_type}: {count} ({rate:.1f}%)")
    print(f"\n输出文件:")
    for name, path in result["files"].items():
        print(f"  {name}: {path}")


if __name__ == "__main__":
    main()