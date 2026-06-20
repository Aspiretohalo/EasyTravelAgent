package com.busymango.easytravel.plan.service;

import com.busymango.easytravel.plan.model.dto.PlanCreateRequest;
import com.busymango.easytravel.plan.model.dto.PlanResumeRequest;
import com.busymango.easytravel.plan.model.dto.PlanSaveRequest;
import com.busymango.easytravel.plan.model.vo.PlanTaskVO;

import java.util.List;

public interface PlanService {

    PlanTaskVO createPlan(PlanCreateRequest request, Long userId);

    PlanTaskVO savePlanWithNodes(PlanSaveRequest request, Long userId);

    PlanTaskVO getPlan(String planId, Long userId);

    List<PlanTaskVO> listHistory(Long userId);

    void deletePlan(String planId, Long userId);

    PlanTaskVO updateFeedback(PlanResumeRequest request, Long userId);
}
