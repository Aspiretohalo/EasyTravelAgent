package com.busymango.easytravel.user.model.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDate;
import java.time.LocalDateTime;

/**
 * 用户信息 VO（用于获取当前用户详情）
 */
@Data
public class UserInfoVO implements Serializable {

    private static final long serialVersionUID = 1L;

    /**
     * 用户ID
     */
    private Long id;

    /**
     * 用户名/昵称
     */
    private String username;

    /**
     * 个人简介
     */
    private String profile;

    /**
     * 邮箱
     */
    private String email;

    /**
     * 手机号（脱敏显示）
     */
    private String phone;

    /**
     * 微信openid
     */
    private String wxOpenid;

    /**
     * 最近登录渠道
     */
    private String loginChannel;

    /**
     * 头像URL
     */
    private String avatar;

    /**
     * 性别：0未知 1男 2女
     */
    private Integer gender;

    /**
     * 生日 yyyy-MM-dd
     */
    private LocalDate birthday;

    /**
     * 角色：USER普通用户 ADMIN管理员
     */
    private String role;

    /**
     * 状态：0禁用 1正常
     */
    private Integer status;

    /**
     * 最后登录时间
     */
    private LocalDateTime lastLoginTime;

    /**
     * 注册时间
     */
    private LocalDateTime createdAt;

    /**
     * 更新时间
     */
    private LocalDateTime updatedAt;
}
