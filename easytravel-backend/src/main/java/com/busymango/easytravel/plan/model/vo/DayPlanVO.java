package com.busymango.easytravel.plan.model.vo;

import lombok.Data;
import java.util.List;

@Data
public class DayPlanVO {
    private Integer dayIndex;
    private String dateLabel;
    private String theme;
    private List<RouteNodeVO> spots;
    private Integer totalDuration;
    private Integer commuteTime;
}
