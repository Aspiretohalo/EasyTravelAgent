package com.busymango.easytravel.agent.model.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.List;

@Data
@NoArgsConstructor
@AllArgsConstructor
public class AgentPlanRequest {
    private String destination;
    private Integer days;
    private List<String> tags;
    private List<String> avoid;

    @JsonProperty("free_text")
    private String freeText;

    @JsonProperty("user_id")
    private String userId;
}
