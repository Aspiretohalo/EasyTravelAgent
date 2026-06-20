package com.busymango.easytravel.user.model.dto;

import lombok.Data;

import java.io.Serial;
import java.io.Serializable;

/**
 * 用户创建请求
 *
 * @author caoyanghalo@qq.com
 */
@Data
public class UserAddRequest implements Serializable {

    /**
     * 用户昵称
     */
    private String username;

    /**
     * 账号
     */
    private String email;

    /**
     * 用户头像
     */
    private String avatar;

    @Serial
    private static final long serialVersionUID = 1L;
}