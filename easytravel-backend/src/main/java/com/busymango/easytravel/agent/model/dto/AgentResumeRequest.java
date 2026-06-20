package com.busymango.easytravel.agent.model.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@NoArgsConstructor
@AllArgsConstructor
public class AgentResumeRequest {
    @JsonProperty("plan_id")
    private String planId;

    private String action;

    private String feedback;

    @JsonProperty("day_index")
    private Integer dayIndex;

    @JsonProperty("spot_name")
    private String spotName;
}
