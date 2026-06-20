package com.busymango.easytravel.user.model.vo;

import lombok.Data;

import java.io.Serializable;

/**
 * 头像上传结果 VO
 */
@Data
public class AvatarUploadVO implements Serializable {

    private static final long serialVersionUID = 1L;

    /**
     * 图片访问URL
     */
    private String url;

    /**
     * 图片宽度（像素）
     */
    private Integer width;

    /**
     * 图片高度（像素）
     */
    private Integer height;
}
