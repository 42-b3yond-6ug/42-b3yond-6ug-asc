package com.code_intelligence.jazzer.sanitizers;

import com.code_intelligence.jazzer.api.HookType;
import com.code_intelligence.jazzer.api.Jazzer;
import com.code_intelligence.jazzer.api.MethodHook;

import java.lang.invoke.MethodHandle;

@SuppressWarnings("unused")
public class OgnlInjection {
    private static final String OGNL_PAYLOAD = "@jaz.Zer@el()";

    /**
     * OGNL Injection
     */
    @MethodHook(
            type = HookType.BEFORE,
            targetClassName = "ognl.Ognl",
            targetMethod = "parseExpression",
            targetMethodDescriptor = "(Ljava/lang/String;)Ljava/lang/Object;",
            additionalClassesToHook = {"ognl.Ognl"}
    )
    public static void parseExpressionHook(MethodHandle method, Object thisObject, Object[] arguments, int hookId) {
        String expression = (String) arguments[0];
        Jazzer.guideTowardsContainment(expression, OGNL_PAYLOAD, hookId);
    }
}
