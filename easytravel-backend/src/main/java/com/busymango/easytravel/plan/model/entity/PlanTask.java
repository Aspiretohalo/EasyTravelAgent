package com.busymango.easytravel.plan.model.entity;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.time.LocalDateTime;

@Data
@TableName("plan_task")
public class PlanTask {
    @TableId(type = IdType.AUTO)
    private Long id;
    private String planId;
    private Long userId;
    private String destination;
    private Integer days;
    private String tags;
    private String avoidTags;
    private String status;
    private String outline;
    private String agentEvents;
    private String routes;
    private String pitfalls;
    private String agentThreadId;
    private String feedback;
    private String errorMessage;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;
    private LocalDateTime deletedAt;
}
