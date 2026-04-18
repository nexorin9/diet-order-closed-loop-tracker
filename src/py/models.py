"""饮食医嘱闭环追踪系统 - 数据模型定义"""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class MealType(str, Enum):
    """餐次枚举"""
    BREAKFAST = "breakfast"      # 早餐
    LUNCH = "lunch"              # 午餐
    DINNER = "dinner"            # 晚餐
    NIGHT = "night"               # 夜宵


class AnomalyType(str, Enum):
    """异常类型枚举"""
    TYPE_MISMATCH = "type_mismatch"           # 饮食类型错误
    DELIVERY_OMISSION = "delivery_omission" # 遗漏送餐
    EATING_OMISSION = "eating_omission"     # 进食记录缺失
    MULTI_DELIVERY = "multi_delivery"       # 多送餐（同一餐次多次送餐）
    DELIVERY_TIME_ABNORMAL = "delivery_time_abnormal"  # 送餐时间异常


class Severity(str, Enum):
    """严重程度枚举"""
    NORMAL = "normal"           # 正常
    WARNING = "warning"         # 警告（轻微异常）
    ERROR = "error"             # 错误（严重异常）


class DietOrder(BaseModel):
    """饮食医嘱模型

    对应HIS系统中的饮食医嘱记录。
    """
    patient_id: str = Field(..., description="患者ID")
    dept: str = Field(..., description="科室名称")
    order_time: datetime = Field(..., description="医嘱开立时间")
    diet_type: str = Field(..., description="饮食类型（如：糖尿病饮食、低盐饮食等）")
    meal_type: MealType = Field(..., description="餐次")
    record_id: Optional[str] = Field(None, description="HIS记录ID")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class MealDelivery(BaseModel):
    """送餐记录模型

    对应营养科订餐系统的送餐确认记录。
    """
    patient_id: str = Field(..., description="患者ID")
    delivery_time: datetime = Field(..., description="送餐时间")
    diet_type: str = Field(..., description="实际送餐的饮食类型")
    meal_type: MealType = Field(..., description="餐次")
    delivery_id: Optional[str] = Field(None, description="送餐记录ID")
    dept: Optional[str] = Field(None, description="科室名称（来自订餐系统）")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class EatingRecord(BaseModel):
    """进食记录模型

    对应护理记录系统中的实际进食记录。
    """
    patient_id: str = Field(..., description="患者ID")
    record_time: datetime = Field(..., description="记录时间")
    ate: bool = Field(..., description="是否进食")
    eating_ratio: float = Field(default=1.0, ge=0.0, le=1.0, description="进食比例（0.0-1.0）")
    meal_type: MealType = Field(..., description="餐次")
    record_id: Optional[str] = Field(None, description="护理记录ID")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class Anomaly(BaseModel):
    """异常记录模型"""
    patient_id: str = Field(..., description="患者ID")
    dept: str = Field(..., description="科室名称")
    date: str = Field(..., description="记录日期（YYYY-MM-DD）")
    anomaly_type: AnomalyType = Field(..., description="异常类型")
    severity: Severity = Field(..., description="严重程度")
    description: str = Field(..., description="异常描述")
    order_diet_type: Optional[str] = Field(None, description="医嘱饮食类型")
    delivered_diet_type: Optional[str] = Field(None, description="实际送餐饮食类型")
    meal_type: Optional[MealType] = Field(None, description="餐次")
    reference: Optional[str] = Field(None, description="原始数据引用")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class PatientDayRecord(BaseModel):
    """患者日记录模型（三个节点对齐后的结果）

    以患者ID+日期为key，对齐「饮食医嘱→送餐确认→实际进食」三个节点。
    """
    patient_id: str = Field(..., description="患者ID")
    dept: str = Field(..., description="科室名称")
    date: str = Field(..., description="记录日期（YYYY-MM-DD）")

    # 饮食医嘱节点
    order: Optional[DietOrder] = Field(None, description="饮食医嘱")
    has_order: bool = Field(False, description="是否有饮食医嘱")

    # 送餐节点
    delivery: Optional[MealDelivery] = Field(None, description="送餐记录")
    has_delivery: bool = Field(False, description="是否有送餐记录")
    delivery_count: int = Field(0, description="送餐次数（检测多送餐）")

    # 进食节点
    eating: Optional[EatingRecord] = Field(None, description="进食记录")
    has_eating: bool = Field(False, description="是否有进食记录")

    # 对齐状态
    aligned: bool = Field(False, description="三节点是否全部对齐")
    anomalies: List[Anomaly] = Field(default_factory=list, description="检测到的异常列表")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AlignmentResult(BaseModel):
    """对齐结果模型"""
    total_records: int = Field(0, description="总记录数")
    aligned_count: int = Field(0, description="成功对齐的记录数")
    unaligned_records: List[PatientDayRecord] = Field(default_factory=list, description="未对齐记录")


class DetectionResult(BaseModel):
    """检测结果模型"""
    total_records: int = Field(0, description="检测的记录总数")
    anomaly_count: int = Field(0, description="异常记录总数")
    anomalies: List[Anomaly] = Field(default_factory=list, description="所有异常记录")
    anomaly_by_type: dict = Field(default_factory=dict, description="按类型统计的异常数")
    anomaly_by_dept: dict = Field(default_factory=dict, description="按科室统计的异常数")
    aligned_count: int = Field(0, description="三节点对齐记录数")


class DeptStats(BaseModel):
    """科室统计数据模型"""
    dept: str = Field(..., description="科室名称")
    total_orders: int = Field(0, description="总医嘱数")
    aligned_count: int = Field(0, description="三节点对齐数")
    execution_rate: float = Field(0.0, ge=0.0, le=1.0, description="执行率")
    anomaly_count: int = Field(0, description="异常记录数")
    type_mismatch_count: int = Field(0, description="类型错误数")
    delivery_omission_count: int = Field(0, description="遗漏送餐数")
    eating_omission_count: int = Field(0, description="进食记录缺失数")
    rank: Optional[int] = Field(None, description="执行率排名（升序，低为先）")


class MonthlyStats(BaseModel):
    """月度统计数据模型"""
    month: str = Field(..., description="月份（YYYY-MM）")
    total_orders: int = Field(0, description="总医嘱数")
    execution_rate: float = Field(0.0, ge=0.0, le=1.0, description="执行率")
    anomaly_count: int = Field(0, description="异常记录数")


class AnalysisOutput(BaseModel):
    """分析输出模型（CLI JSON输出格式）"""
    detection_result: DetectionResult = Field(..., description="异常检测结果")
    dept_stats: List[DeptStats] = Field(default_factory=list, description="科室统计列表")
    monthly_stats: List[MonthlyStats] = Field(default_factory=list, description="月度统计列表")
    overall_execution_rate: float = Field(0.0, ge=0.0, le=1.0, description="整体执行率")
    analysis_time: str = Field(..., description="分析时间")
    data_summary: dict = Field(default_factory=dict, description="数据摘要")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
