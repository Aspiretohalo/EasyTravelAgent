package com.busymango.easytravel.plan.model.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.Data;

import java.util.List;
import java.util.Map;

@Data
public class PlanSaveRequest {

    @NotBlank
    private String planId;

    @NotBlank
    private String destination;

    @NotNull
    private Integer days;

    private List<String> tags;
    private List<String> avoid;

    /** Outline from plan:outline SSE event */
    private Map<String, Object> outline;

    /** Multi-route alternatives */
    private List<Map<String, Object>> routes;

    /** Pitfalls/warnings for spots */
    private List<Map<String, Object>> pitfalls;

    /** AI thought process events from SSE stream */
    private List<Map<String, Object>> agentEvents;

    /** Full day-by-day itinerary from plan:day_update events */
    private List<DayPlanItem> dayPlans;

    @Data
    public static class DayPlanItem {
        private Integer dayIndex;
        private String dateLabel;
        private String theme;
        private List<SpotItem> spots;
        private Integer totalDuration;
        private Integer commuteTime;
    }

    @Data
    public static class SpotItem {
        private String name;
        private Double lng;
        private Double lat;
        private String startTime;
        private String endTime;
        private Integer durationMinutes;
        private String ticketPrice;
        private String crowdLevel;
        private String notes;
    }
}
