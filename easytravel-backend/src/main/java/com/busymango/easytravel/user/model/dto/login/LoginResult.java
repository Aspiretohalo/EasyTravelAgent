package com.busymango.easytravel.user.model.dto.login;

import lombok.AllArgsConstructor;
import lombok.Data;

/**
 * 登录结果
 */
@Data
@AllArgsConstructor
public class LoginResult {
    private Long userId;
    private String token;
    private boolean isNew;        // 是否首次注册
}