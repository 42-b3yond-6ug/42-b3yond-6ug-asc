package com.code_intelligence.jazzer.sanitizers;

import com.code_intelligence.jazzer.api.HookType;
import com.code_intelligence.jazzer.api.Jazzer;
import com.code_intelligence.jazzer.api.MethodHook;

import java.lang.invoke.MethodHandle;

@SuppressWarnings("unused")
public class SpELInjection {
    private static final String SPEL_PAYLOAD = "T(jaz.Zer).el()";
    private static final String SPEL_TEMPLATE_PAYLOAD = "#{" + SPEL_PAYLOAD + "}";

    /**
     * Spring Expression Language (SpEL) Injection
     *
     * detect SpEL Injection when using StandardEvaluationContext as the evaluation context
     */
    @MethodHook(
            type = HookType.BEFORE,
            targetClassName = "org.springframework.expression.ExpressionParser",
            targetMethod = "parseExpression",
            targetMethodDescriptor = "(Ljava/lang/String;)Lorg/springframework/expression/Expression;"
    )
    public static void parseExpressionHook(MethodHandle handle, Object thisObject, Object[] args, int hookId) {
        String expression = (String) args[0];
        Jazzer.guideTowardsContainment(expression, SPEL_PAYLOAD, hookId);
    }

    @MethodHook(
            type = HookType.BEFORE,
            targetClassName = "org.springframework.expression.ExpressionParser",
            targetMethod = "parseExpression",
            targetMethodDescriptor = "(Ljava/lang/String;Lorg/springframework/expression/ParserContext;)Lorg/springframework/expression/Expression;"
    )
    public static void parseExpressionWithContextHook(MethodHandle handle, Object thisObject, Object[] args, int hookId) {
        String expression = (String) args[0];
        Jazzer.guideTowardsContainment(expression, SPEL_TEMPLATE_PAYLOAD, hookId);
    }
}
