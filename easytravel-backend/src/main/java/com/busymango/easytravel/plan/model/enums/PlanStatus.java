package com.busymango.easytravel.plan.model.enums;

import lombok.Getter;

@Getter
public enum PlanStatus {
    CREATED("已创建"),
    PROFILING("需求解析中"),
    RETRIEVING("动态检索中"),
    NORMALIZING_POI("POI标准化中"),
    BUILDING_ROUTE_MATRIX("通勤矩阵构建中"),
    OPTIMIZING_ROUTE("路线优化中"),
    AUDITING("质量审核中"),
    REPAIRING("自愈修复中"),
    PENDING_APPROVAL("待确认"),
    POLISHING("文案润色中"),
    FINISHED("已完成"),
    FAILED("规划失败"),
    FALLBACK("已降级"),

    // Backward-compatible aliases for existing persisted tasks.
    DRAFT("草稿"),
    IN_PROGRESS("规划中"),
    COMPLETED("已完成");

    private final String label;

    PlanStatus(String label) {
        this.label = label;
    }
}
