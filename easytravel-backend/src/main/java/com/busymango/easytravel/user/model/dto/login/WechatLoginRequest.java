package com.busymango.easytravel.user.model.dto.login;

import lombok.Data;

import java.io.Serializable;

/**
 * 微信授权
 */
@Data
public class WechatLoginRequest implements LoginRequest, Serializable {
    private String code;          // 小程序临时code

    @Override
    public String getChannel() {
        return "WECHAT";
    }
}