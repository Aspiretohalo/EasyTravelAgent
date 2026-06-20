package com.busymango.easytravel.plan.model.entity;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
@TableName("route_node")
public class RouteNode {
    @TableId(type = IdType.AUTO)
    private Long id;
    private String planId;
    private Integer dayIndex;
    private Integer orderIndex;
    private String spotName;
    private BigDecimal lng;
    private BigDecimal lat;
    private String startTime;
    private String endTime;
    private Integer durationMinutes;
    private String ticketPrice;
    private String crowdLevel;
    private String notes;
    private LocalDateTime createdAt;
}
