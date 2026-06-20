package com.busymango.easytravel.user.model.dto.login;

import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.io.Serial;
import java.io.Serializable;

/**
 * 发送验证码响应
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
public class SendCodeResponse implements Serializable {

    @Serial
    private static final long serialVersionUID = 1L;

    /**
     * 验证码有效期（秒）
     */
    private int expireSeconds;

    /**
     * 下次可发送的间隔时间（秒）
     */
    private int intervalSeconds;
}
