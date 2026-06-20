package com.busymango.easytravel.user.model.dto.login;

import com.fasterxml.jackson.annotation.JsonSubTypes;
import com.fasterxml.jackson.annotation.JsonTypeInfo;

/** 登录请求基类 */
@JsonTypeInfo(
        use = JsonTypeInfo.Id.NAME,      // 用名字区分
        property = "channel"             // JSON 里的字段
)
@JsonSubTypes({
        @JsonSubTypes.Type(value = PhoneCodeLoginRequest.class, name = "PHONE_CODE"),
        @JsonSubTypes.Type(value = PasswordLoginRequest.class, name = "PASSWORD"),
        @JsonSubTypes.Type(value = WechatLoginRequest.class, name = "WECHAT")
})
public interface LoginRequest {
    String getChannel();   // "PHONE_CODE" / "WECHAT" / "PASSWORD"
}
