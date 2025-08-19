package com.code_intelligence.jazzer.sanitizers;

import com.code_intelligence.jazzer.api.HookType;
import com.code_intelligence.jazzer.api.Jazzer;
import com.code_intelligence.jazzer.api.MethodHook;
import com.code_intelligence.jazzer.sanitizers.utils.ReflectionUtils;

import java.lang.invoke.MethodHandle;
import java.util.ArrayList;

@SuppressWarnings("unused")
public class FreeMarkerInjection {
    public static final String ENV_KEY = "JAZZER_COMMAND_INJECTION";
    public static final String DEFAULT_SENTINEL = "jazze";
    public static final String SENTINEL =
            (System.getenv(ENV_KEY) == null || System.getenv(ENV_KEY).trim().length() == 0) ?
                    DEFAULT_SENTINEL : System.getenv(ENV_KEY);

    private static final String FREEMARKER_PAYLOAD = "${\"freemarker.template.utility.Execute\"?new()(\"" + SENTINEL + "\")}";

    /**
     * FreeMarker Template Injection
     */
    @MethodHook(
            type = HookType.BEFORE,
            targetClassName = "freemarker.core.Environment",
            targetMethod = "process",
            targetMethodDescriptor = "()V"
    )
    public static void processHook(MethodHandle handle, Object thisObject, Object[] args, int hookId) {
        Object template = ReflectionUtils.getFieldValue(thisObject.getClass().getSuperclass(), thisObject, "parent");
        ArrayList lines = (ArrayList) ReflectionUtils.getFieldValue(template, "lines");
        Jazzer.guideTowardsContainment(String.join("", lines), FREEMARKER_PAYLOAD, hookId);
    }
}
