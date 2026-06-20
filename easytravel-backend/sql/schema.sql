-- EasyTravel Plan Module Schema

CREATE TABLE IF NOT EXISTS plan_task (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
    plan_id VARCHAR(64) NOT NULL COMMENT '规划唯一标识(UUID)',
    user_id BIGINT NOT NULL COMMENT '用户ID',
    destination VARCHAR(255) NOT NULL COMMENT '目的地',
    days INT NOT NULL DEFAULT 1 COMMENT '行程天数',
    tags JSON COMMENT '偏好标签',
    avoid_tags JSON COMMENT '避讳标签',
    status VARCHAR(32) NOT NULL DEFAULT 'CREATED' COMMENT '状态: CREATED/PROFILING/RETRIEVING/NORMALIZING_POI/BUILDING_ROUTE_MATRIX/OPTIMIZING_ROUTE/AUDITING/REPAIRING/PENDING_APPROVAL/POLISHING/FINISHED/FAILED/FALLBACK',
    strategy VARCHAR(32) NOT NULL DEFAULT 'optimizer' COMMENT '规划策略: llm/geo/optimizer',
    outline JSON COMMENT '行程大纲',
    agent_events JSON COMMENT 'AI思考过程事件流',
    routes JSON COMMENT '多路线方案',
    pitfalls JSON COMMENT '避坑指南',
    audit_report JSON COMMENT '规则审核报告',
    metrics JSON COMMENT '路线质量指标',
    agent_thread_id VARCHAR(128) COMMENT 'Agent会话线程ID',
    feedback TEXT COMMENT '用户反馈',
    error_message TEXT COMMENT '错误信息',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    deleted_at DATETIME DEFAULT NULL COMMENT '逻辑删除',
    INDEX idx_user_id (user_id),
    INDEX idx_plan_id (plan_id),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='规划任务表';

CREATE TABLE IF NOT EXISTS travel_plan_snapshot (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
    task_id VARCHAR(64) NOT NULL COMMENT '关联规划ID',
    state_json JSON NOT NULL COMMENT 'LangGraph/Optimizer状态快照',
    version INT NOT NULL DEFAULT 1 COMMENT '快照版本',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_task_id (task_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='规划任务快照表';

CREATE TABLE IF NOT EXISTS travel_plan_result (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
    task_id VARCHAR(64) NOT NULL COMMENT '关联规划ID',
    itinerary_json JSON NOT NULL COMMENT '最终行程',
    audit_report_json JSON COMMENT '审核报告',
    metrics_json JSON COMMENT '质量指标',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    UNIQUE KEY uk_task_id (task_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='规划结果表';

CREATE TABLE IF NOT EXISTS route_node (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
    plan_id VARCHAR(64) NOT NULL COMMENT '关联规划ID',
    day_index INT NOT NULL COMMENT '第几天(从1开始)',
    order_index INT NOT NULL COMMENT '当天顺序(从1开始)',
    spot_name VARCHAR(255) NOT NULL COMMENT '景点名称',
    lng DECIMAL(10, 7) DEFAULT NULL COMMENT '经度',
    lat DECIMAL(10, 7) DEFAULT NULL COMMENT '纬度',
    start_time VARCHAR(8) COMMENT '开始时间(HH:mm)',
    end_time VARCHAR(8) COMMENT '结束时间(HH:mm)',
    duration_minutes INT DEFAULT NULL COMMENT '游览时长(分钟)',
    ticket_price VARCHAR(64) COMMENT '门票价格',
    crowd_level VARCHAR(16) COMMENT '人流等级',
    notes TEXT COMMENT '备注/游览建议',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_plan_id (plan_id),
    INDEX idx_plan_day (plan_id, day_index)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='路线节点表';
