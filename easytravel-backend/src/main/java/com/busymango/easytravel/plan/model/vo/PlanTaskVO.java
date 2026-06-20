package com.busymango.easytravel.plan.model.vo;

import lombok.Data;
import java.time.LocalDateTime;
import java.util.List;

@Data
public class PlanTaskVO {
    private Long id;
    private String planId;
    private String destination;
    private Integer days;
    private List<String> tags;
    private List<String> avoidTags;
    private String status;
    private String statusLabel;
    private Object outline;
    private Object agentEvents;
    private Object routes;
    private Object pitfalls;
    private List<DayPlanVO> dayPlans;
    private String feedback;
    private String errorMessage;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;
}
