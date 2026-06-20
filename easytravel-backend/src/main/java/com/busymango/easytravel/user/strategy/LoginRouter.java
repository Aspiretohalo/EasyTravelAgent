package com.busymango.easytravel.user.strategy;

import com.busymango.easytravel.core.common.ErrorCode;
import com.busymango.easytravel.core.exception.BusinessException;
import com.busymango.easytravel.user.model.dto.login.LoginRequest;
import com.busymango.easytravel.user.model.dto.login.LoginResult;
import jakarta.annotation.PostConstruct;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Component
@RequiredArgsConstructor
public class LoginRouter {
    private final List<LoginStrategy> strategies;

    private Map<String, LoginStrategy> strategyMap;

    @PostConstruct
    public void init() {
        strategyMap = strategies.stream()
                .collect(Collectors.toMap(LoginStrategy::getChannel, s -> s));
    }

    public LoginResult route(LoginRequest request) {
        LoginStrategy strategy = strategyMap.get(request.getChannel());
        if (strategy == null) throw new BusinessException(ErrorCode.PARAMS_ERROR, "不支持的登录渠道");
        return strategy.login(request);
    }
}
