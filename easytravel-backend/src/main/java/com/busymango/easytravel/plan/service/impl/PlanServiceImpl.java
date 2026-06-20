package com.busymango.easytravel.plan.service.impl;

import cn.hutool.json.JSONUtil;
import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.busymango.easytravel.core.common.ErrorCode;
import com.busymango.easytravel.core.exception.BusinessException;
import com.busymango.easytravel.plan.mapper.PlanTaskMapper;
import com.busymango.easytravel.plan.mapper.RouteNodeMapper;
import com.busymango.easytravel.plan.model.dto.PlanCreateRequest;
import com.busymango.easytravel.plan.model.dto.PlanResumeRequest;
import com.busymango.easytravel.plan.model.dto.PlanSaveRequest;
import com.busymango.easytravel.plan.model.entity.PlanTask;
import com.busymango.easytravel.plan.model.entity.RouteNode;
import com.busymango.easytravel.plan.model.enums.PlanStatus;
import com.busymango.easytravel.plan.model.vo.DayPlanVO;
import com.busymango.easytravel.plan.model.vo.PlanTaskVO;
import com.busymango.easytravel.plan.model.vo.RouteNodeVO;
import com.busymango.easytravel.plan.service.PlanService;
import jakarta.annotation.Resource;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.UUID;
import java.util.stream.Collectors;

@Service
public class PlanServiceImpl implements PlanService {

    @Resource
    private PlanTaskMapper planTaskMapper;

    @Resource
    private RouteNodeMapper routeNodeMapper;

    @Override
    @Transactional
    public PlanTaskVO createPlan(PlanCreateRequest request, Long userId) {
        PlanTask task = new PlanTask();
        task.setPlanId(UUID.randomUUID().toString());
        task.setUserId(userId);
        task.setDestination(request.getDestination());
        task.setDays(request.getDays());
        task.setTags(JSONUtil.toJsonStr(request.getTags()));
        task.setAvoidTags(JSONUtil.toJsonStr(request.getAvoid()));
        task.setStatus(PlanStatus.DRAFT.name());
        planTaskMapper.insert(task);

        return toVO(task);
    }

    @Override
    @Transactional
    public PlanTaskVO savePlanWithNodes(PlanSaveRequest request, Long userId) {
        // Check if plan already exists (update case)
        PlanTask task = planTaskMapper.selectOne(
                new LambdaQueryWrapper<PlanTask>()
                        .eq(PlanTask::getPlanId, request.getPlanId())
                        .eq(PlanTask::getUserId, userId)
        );

        if (task == null) {
            task = new PlanTask();
            task.setPlanId(request.getPlanId());
            task.setUserId(userId);
        }

        task.setDestination(request.getDestination());
        task.setDays(request.getDays());
        task.setTags(JSONUtil.toJsonStr(request.getTags()));
        task.setAvoidTags(JSONUtil.toJsonStr(request.getAvoid()));
        task.setOutline(JSONUtil.toJsonStr(request.getOutline()));
        task.setAgentEvents(JSONUtil.toJsonStr(request.getAgentEvents()));
        if (request.getRoutes() != null) {
            task.setRoutes(JSONUtil.toJsonStr(request.getRoutes()));
        }
        if (request.getPitfalls() != null) {
            task.setPitfalls(JSONUtil.toJsonStr(request.getPitfalls()));
        }
        task.setStatus(PlanStatus.COMPLETED.name());

        if (task.getId() == null) {
            planTaskMapper.insert(task);
        } else {
            planTaskMapper.updateById(task);
            // Delete old route nodes before re-inserting
            routeNodeMapper.delete(new LambdaQueryWrapper<RouteNode>()
                    .eq(RouteNode::getPlanId, request.getPlanId()));
        }

        // Insert route nodes
        if (request.getDayPlans() != null) {
            for (PlanSaveRequest.DayPlanItem day : request.getDayPlans()) {
                if (day.getSpots() == null) continue;
                for (int i = 0; i < day.getSpots().size(); i++) {
                    PlanSaveRequest.SpotItem spot = day.getSpots().get(i);
                    RouteNode node = new RouteNode();
                    node.setPlanId(request.getPlanId());
                    node.setDayIndex(day.getDayIndex());
                    node.setOrderIndex(i + 1);
                    node.setSpotName(spot.getName());
                    if (spot.getLng() != null) node.setLng(java.math.BigDecimal.valueOf(spot.getLng()));
                    if (spot.getLat() != null) node.setLat(java.math.BigDecimal.valueOf(spot.getLat()));
                    node.setStartTime(spot.getStartTime());
                    node.setEndTime(spot.getEndTime());
                    node.setDurationMinutes(spot.getDurationMinutes());
                    node.setTicketPrice(spot.getTicketPrice());
                    node.setCrowdLevel(spot.getCrowdLevel());
                    node.setNotes(spot.getNotes());
                    routeNodeMapper.insert(node);
                }
            }
        }

        return toVO(task);
    }

    @Override
    public PlanTaskVO getPlan(String planId, Long userId) {
        PlanTask task = planTaskMapper.selectOne(
                new LambdaQueryWrapper<PlanTask>()
                        .eq(PlanTask::getPlanId, planId)
                        .eq(PlanTask::getUserId, userId)
                        .isNull(PlanTask::getDeletedAt)
        );
        if (task == null) {
            throw new BusinessException(ErrorCode.NOT_FOUND_ERROR, "规划不存在");
        }

        PlanTaskVO vo = toVO(task);

        // Load route nodes
        List<RouteNode> nodes = routeNodeMapper.selectList(
                new LambdaQueryWrapper<RouteNode>()
                        .eq(RouteNode::getPlanId, planId)
                        .orderByAsc(RouteNode::getDayIndex, RouteNode::getOrderIndex)
        );

        vo.setDayPlans(buildDayPlans(nodes));
        return vo;
    }

    @Override
    public List<PlanTaskVO> listHistory(Long userId) {
        List<PlanTask> tasks = planTaskMapper.selectList(
                new LambdaQueryWrapper<PlanTask>()
                        .eq(PlanTask::getUserId, userId)
                        .isNull(PlanTask::getDeletedAt)
                        .orderByDesc(PlanTask::getCreatedAt)
        );
        return tasks.stream().map(this::toVO).collect(Collectors.toList());
    }

    @Override
    @Transactional
    public void deletePlan(String planId, Long userId) {
        PlanTask task = planTaskMapper.selectOne(
                new LambdaQueryWrapper<PlanTask>()
                        .eq(PlanTask::getPlanId, planId)
                        .eq(PlanTask::getUserId, userId)
        );
        if (task == null) {
            throw new BusinessException(ErrorCode.NOT_FOUND_ERROR, "规划不存在");
        }
        // Soft delete
        planTaskMapper.update(null, new LambdaUpdateWrapper<PlanTask>()
                .eq(PlanTask::getPlanId, planId)
                .set(PlanTask::getDeletedAt, LocalDateTime.now())
        );
    }

    @Override
    public PlanTaskVO updateFeedback(PlanResumeRequest request, Long userId) {
        PlanTask task = planTaskMapper.selectOne(
                new LambdaQueryWrapper<PlanTask>()
                        .eq(PlanTask::getPlanId, request.getPlanId())
                        .eq(PlanTask::getUserId, userId)
        );
        if (task == null) {
            throw new BusinessException(ErrorCode.NOT_FOUND_ERROR, "规划不存在");
        }

        if (!PlanStatus.PENDING_APPROVAL.name().equals(task.getStatus())) {
            throw new BusinessException(ErrorCode.PLAN_STATUS_ERROR);
        }

        task.setFeedback(request.getFeedback());
        task.setStatus(PlanStatus.IN_PROGRESS.name());
        planTaskMapper.updateById(task);

        return toVO(task);
    }

    // --- Helper methods ---

    private PlanTaskVO toVO(PlanTask task) {
        PlanTaskVO vo = new PlanTaskVO();
        vo.setId(task.getId());
        vo.setPlanId(task.getPlanId());
        vo.setDestination(task.getDestination());
        vo.setDays(task.getDays());
        vo.setTags(parseJsonList(task.getTags()));
        vo.setAvoidTags(parseJsonList(task.getAvoidTags()));
        vo.setStatus(task.getStatus());
        vo.setStatusLabel(getStatusLabel(task.getStatus()));
        vo.setAgentEvents(parseJson(task.getAgentEvents()));
        vo.setRoutes(parseJson(task.getRoutes()));
        vo.setPitfalls(parseJson(task.getPitfalls()));
        vo.setFeedback(task.getFeedback());
        vo.setErrorMessage(task.getErrorMessage());
        vo.setCreatedAt(task.getCreatedAt());
        vo.setUpdatedAt(task.getUpdatedAt());
        return vo;
    }

    private Object parseJson(String json) {
        if (json == null || json.isBlank()) return null;
        try {
            return JSONUtil.parse(json);
        } catch (Exception e) {
            return null;
        }
    }

    private List<String> parseJsonList(String json) {
        if (json == null || json.isBlank()) return Collections.emptyList();
        try {
            return JSONUtil.toList(json, String.class);
        } catch (Exception e) {
            return Collections.emptyList();
        }
    }

    private String getStatusLabel(String status) {
        try {
            return PlanStatus.valueOf(status).getLabel();
        } catch (Exception e) {
            return status;
        }
    }

    private List<DayPlanVO> buildDayPlans(List<RouteNode> nodes) {
        if (nodes == null || nodes.isEmpty()) return Collections.emptyList();

        return nodes.stream()
                .collect(Collectors.groupingBy(RouteNode::getDayIndex))
                .entrySet().stream()
                .map(entry -> {
                    DayPlanVO day = new DayPlanVO();
                    day.setDayIndex(entry.getKey());
                    day.setDateLabel("Day " + entry.getKey());
                    day.setSpots(entry.getValue().stream().map(this::toRouteNodeVO).collect(Collectors.toList()));
                    day.setTotalDuration(entry.getValue().stream()
                            .mapToInt(n -> n.getDurationMinutes() != null ? n.getDurationMinutes() : 0)
                            .sum());
                    return day;
                })
                .sorted((a, b) -> Integer.compare(a.getDayIndex(), b.getDayIndex()))
                .collect(Collectors.toList());
    }

    private RouteNodeVO toRouteNodeVO(RouteNode node) {
        RouteNodeVO vo = new RouteNodeVO();
        vo.setId(node.getId());
        vo.setDayIndex(node.getDayIndex());
        vo.setOrderIndex(node.getOrderIndex());
        vo.setSpotName(node.getSpotName());
        vo.setLng(node.getLng());
        vo.setLat(node.getLat());
        vo.setStartTime(node.getStartTime());
        vo.setEndTime(node.getEndTime());
        vo.setDurationMinutes(node.getDurationMinutes());
        vo.setTicketPrice(node.getTicketPrice());
        vo.setCrowdLevel(node.getCrowdLevel());
        vo.setNotes(node.getNotes());
        return vo;
    }
}
