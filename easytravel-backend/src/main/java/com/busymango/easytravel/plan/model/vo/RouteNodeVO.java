package com.busymango.easytravel.plan.model.vo;

import lombok.Data;
import java.math.BigDecimal;

@Data
public class RouteNodeVO {
    private Long id;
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
}
