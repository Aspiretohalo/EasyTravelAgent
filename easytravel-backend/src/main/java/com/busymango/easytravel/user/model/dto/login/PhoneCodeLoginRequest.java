package com.busymango.easytravel.user.model.dto.login;

import lombok.Data;

import java.io.Serializable;

/**
 * 手机号+验证码
 */
@Data
public class PhoneCodeLoginRequest implements LoginRequest, Serializable {
    private String phone;
    private String code;

    @Override
    public String getChannel() {
        return "PHONE_CODE";
    }
}
