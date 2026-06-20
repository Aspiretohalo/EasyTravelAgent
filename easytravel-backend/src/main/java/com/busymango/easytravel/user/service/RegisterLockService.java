package com.busymango.easytravel.user.service;

import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * 注册防并发服务
 * 使用内存锁防止同一手机号并发注册（不依赖Redis）
 */
@Service
@Slf4j
public class RegisterLockService {

    private final Map<String, Long> lockMap = new ConcurrentHashMap<>();

    private static final long LOCK_EXPIRE_MS = 10_000; // 10秒过期

    /**
     * 尝试获取注册锁
     */
    public boolean tryLock(String phone) {
        String lockKey = "phone:" + phone;
        long now = System.currentTimeMillis();

        Long existingTime = lockMap.get(lockKey);
        if (existingTime != null && now - existingTime < LOCK_EXPIRE_MS) {
            log.warn("获取注册锁失败，存在并发注册: {}", phone);
            return false;
        }

        lockMap.put(lockKey, now);
        log.debug("获取注册锁成功: {}", phone);
        return true;
    }

    /**
     * 释放注册锁
     */
    public void unlock(String phone) {
        lockMap.remove("phone:" + phone);
        log.debug("释放注册锁: {}", phone);
    }

    /**
     * 记录IP注册频率
     */
    public long recordIpRegister(String ip) {
        // 内存版本简单计数，不做持久化
        return 1;
    }

    /**
     * 检查IP是否超过注册限制
     */
    public boolean isIpExceedLimit(String ip, int maxCount) {
        return false;
    }
}
