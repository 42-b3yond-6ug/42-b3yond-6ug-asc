package com.code_intelligence.jazzer.sanitizers;

import com.code_intelligence.jazzer.api.HookType;
import com.code_intelligence.jazzer.api.Jazzer;
import com.code_intelligence.jazzer.api.MethodHook;
import com.code_intelligence.jazzer.sanitizers.utils.ReflectionUtils;

import java.lang.invoke.MethodHandle;

@SuppressWarnings("unused")
public class MVELInjection {
    private static final String MVEL_PAYLOAD = "jaz.Zer.el()";

    /**
     * MVEL Injection
     */
    @MethodHook(
            type = HookType.AFTER,
            targetClassName = "org.mvel2.MVELInterpretedRuntime",
            targetMethod = "<init>"
    )
    @MethodHook(
            type = HookType.AFTER,
            targetClassName = "org.mvel2.compiler.ExpressionCompiler",
            targetMethod = "<init>"
    )
    public static void runtimeHook(MethodHandle handle, Object thisObject, Object[] args, int hookId, Object returnValue) {
        char[] exprArray = (char[]) ReflectionUtils.getFieldValue(thisObject.getClass().getSuperclass(), thisObject, "expr");
        String expr = new String(exprArray);
        Jazzer.guideTowardsEquality(expr, MVEL_PAYLOAD, hookId);
    }
}
