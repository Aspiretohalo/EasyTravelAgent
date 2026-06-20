package com.busymango.easytravel.user.strategy;

import com.busymango.easytravel.user.model.dto.login.LoginRequest;
import com.busymango.easytravel.user.model.dto.login.LoginResult;

public interface LoginStrategy {

    /** 支持的通道 */
    String getChannel();

    /** 登录/注册并返回用户信息 */
    LoginResult login(LoginRequest request);
}
