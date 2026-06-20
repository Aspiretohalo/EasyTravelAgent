package com.busymango.easytravel.core.controller;

import cn.hutool.core.io.FileUtil;
import com.busymango.easytravel.core.common.BaseResponse;
import com.busymango.easytravel.core.common.ErrorCode;
import com.busymango.easytravel.core.common.ResultUtils;
import com.busymango.easytravel.core.exception.BusinessException;
import com.busymango.easytravel.core.manager.CosManager;
import com.busymango.easytravel.core.model.dto.file.UploadFileRequest;
import com.busymango.easytravel.core.model.enums.FileUploadBizEnum;
import com.busymango.easytravel.user.model.entity.User;
import com.busymango.easytravel.user.service.UserService;
import lombok.extern.slf4j.Slf4j;
import org.apache.commons.lang3.RandomStringUtils;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestPart;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

import jakarta.annotation.Resource;
import jakarta.servlet.http.HttpServletRequest;
import java.io.File;
import java.util.Arrays;

/**
 * 文件接口
 */
@RestController
@RequestMapping("/file")
@Slf4j
public class FileController {

    @Resource
    private UserService userService;

    @Resource
    private CosManager cosManager;

    @Value("${cos.client.region}")
    private String cosClientRegion;
    @Value("${cos.client.bucket}")
    private String cosClientBucket;

    /**
     * 文件上传
     *
     * @param multipartFile
     * @param uploadFileRequest
     * @param request
     * @return
     */
    @PostMapping("/upload")
    public BaseResponse<Object> uploadFile(@RequestPart("file") MultipartFile multipartFile,
                                           UploadFileRequest uploadFileRequest, HttpServletRequest request) {

        User loginUser = userService.getLoginUser();
        // 文件目录：根据业务、用户来划分
        String uuid = RandomStringUtils.randomAlphanumeric(8);
        String filename = uuid + "-" + multipartFile.getOriginalFilename();
        String filepath = String.format("/%s/%s", loginUser.getId(), filename);
        File file = null;
        try {
            // 上传文件
            file = File.createTempFile(filepath, null);
            multipartFile.transferTo(file);
            cosManager.putObject(filepath, file);
            // 返回可访问地址
            String url = "https://" + cosClientBucket + ".cos." + cosClientRegion + ".myqcloud.com" + filepath;
            return ResultUtils.success(url);
        } catch (Exception e) {
            log.error("file upload error, filepath = " + filepath, e);
            throw new BusinessException(ErrorCode.SYSTEM_ERROR, "上传失败");
        } finally {
            if (file != null) {
                // 删除临时文件
                boolean delete = file.delete();
                if (!delete) {
                    log.error("file delete error, filepath = {}", filepath);
                }
            }
        }
    }

    /**
     * 校验文件
     *
     * @param multipartFile
     * @param fileUploadBizEnum 业务类型
     */
    private void validFile(MultipartFile multipartFile, FileUploadBizEnum fileUploadBizEnum) {
        // 文件大小
        long fileSize = multipartFile.getSize();
        // 文件后缀
        String fileSuffix = FileUtil.getSuffix(multipartFile.getOriginalFilename());
        final long ONE_M = 1024 * 1024L;
        if (FileUploadBizEnum.USER_AVATAR.equals(fileUploadBizEnum)) {
            if (fileSize > ONE_M) {
                throw new BusinessException(ErrorCode.PARAMS_ERROR, "文件大小不能超过 1M");
            }
            if (!Arrays.asList("jpeg", "jpg", "svg", "png", "webp").contains(fileSuffix)) {
                throw new BusinessException(ErrorCode.PARAMS_ERROR, "文件类型错误");
            }
        }
        if (FileUploadBizEnum.INTERVIEW_AUDIO.equals(fileUploadBizEnum)) {
            if (fileSize > 50 * ONE_M) {
                throw new BusinessException(ErrorCode.PARAMS_ERROR, "音频大小不能超过 50M");
            }
            if (!Arrays.asList("mp3", "wav", "m4a", "webm", "ogg", "flac").contains(fileSuffix)) {
                throw new BusinessException(ErrorCode.PARAMS_ERROR, "不支持的音频格式，支持：mp3/wav/m4a/webm/ogg/flac");
            }
        }
    }
}
