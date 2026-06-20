package com.busymango.easytravel.user.model.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDate;
import java.time.LocalDateTime;

/**
 * 已登录用户视图（脱敏）
 **/
@Data
public class LoginUserVO implements Serializable {

    /**
     * 用户ID，主键
     */
    private Long id;

    /**
     * 用户名（昵称）
     */
    private String username;

    /**
     * 用户个人简介
     */
    private String profile;

    /**
     * 邮箱
     */
    private String email;

    /**
     * 手机号（用于登录）
     */
    private String phone;

    /**
     * 微信 OpenID（用于微信登录）
     */
    private String wxOpenid;

    /**
     * 登录渠道：PHONE_CODE 手机号验证码登录，WECHAT 微信登录
     */
    private String loginChannel;

    /**
     * 头像 URL
     */
    private String avatar;

    /**
     * 性别：0未知 1男 2女
     */
    private Integer gender;

    /**
     * 出生日期
     */
    private LocalDate birthday;

    /**
     * 角色：USER 普通用户，ADMIN 管理员
     */
    private String role;

    /**
     * 状态：1正常 0禁用
     */
    private Integer status;

    /**
     * 最后登录时间
     */
    private LocalDateTime lastLoginTime;

    /**
     * 创建时间
     */
    private LocalDateTime createdAt;

    /**
     * 更新时间
     */
    private LocalDateTime updatedAt;

    /**
     * 登录成功返回的 JWT Token
     */
    private String token;

}
