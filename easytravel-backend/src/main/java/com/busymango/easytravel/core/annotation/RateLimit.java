package com.busymango.easytravel.core.annotation;

import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

/**
 * 接口限流注解
 * 基于Redis滑动窗口算法实现
 */
@Target(ElementType.METHOD)
@Retention(RetentionPolicy.RUNTIME)
public @interface RateLimit {

    /**
     * 时间窗口内允许的最大请求数
     */
    int maxRequests() default 10;

    /**
     * 时间窗口大小（秒）
     */
    int windowSeconds() default 1;

    /**
     * 限流维度
     */
    LimitType type() default LimitType.IP;

    /**
     * 限流标识前缀
     */
    String prefix() default "rate:limit:";

    /**
     * 限流维度类型
     */
    enum LimitType {
        /**
         * 按客户端IP限流
         */
        IP,
        /**
         * 按用户ID限流
         */
        USER,
        /**
         * 全局限流
         */
        GLOBAL
    }
}
