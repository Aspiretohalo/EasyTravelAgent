package com.busymango.easytravel.user.model.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import lombok.Data;
import org.hibernate.validator.constraints.URL;

import java.io.Serializable;

/**
 * 更新用户信息请求 DTO
 */
@Data
public class UpdateUserInfoDTO implements Serializable {

    private static final long serialVersionUID = 1L;

    /**
     * 用户名，长度1-20字符，不能包含特殊字符
     */
    @Size(min = 1, max = 20, message = "用户名长度必须在1-20字符之间")
    @Pattern(regexp = "^[^<>'\"&]*$", message = "用户名包含非法字符")
    private String username;

    /**
     * 头像URL
     */
    @URL(message = "头像URL格式不正确")
    private String avatar;

    /**
     * 个人简介，长度0-100字符
     */
    @Size(max = 100, message = "个人简介长度不能超过100字符")
    private String profile;

    /**
     * 性别：0未知/保密 1男 2女
     */
    @Min(value = 0, message = "性别值无效")
    @Max(value = 2, message = "性别值无效")
    private Integer gender;

    /**
     * 生日，格式 yyyy-MM-dd
     */
    @Pattern(regexp = "^\\d{4}-\\d{2}-\\d{2}$", message = "生日格式不正确")
    private String birthday;
}
