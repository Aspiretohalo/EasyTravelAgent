package com.busymango.easytravel.user.model.dto.login;

import io.swagger.annotations.ApiModelProperty;
import lombok.Data;

import java.io.Serial;
import java.io.Serializable;

@Data
public class PasswordLoginRequest implements LoginRequest, Serializable {

    @Serial
    private static final long serialVersionUID = 1L;

    @ApiModelProperty("手机号不能为空")
    private String phone;

    @ApiModelProperty("密码不能为空")
    private String password;   // 明文，后续会 MD5+Salt 校验

    @Override
    public String getChannel() {
        return "PASSWORD";
    }
}
