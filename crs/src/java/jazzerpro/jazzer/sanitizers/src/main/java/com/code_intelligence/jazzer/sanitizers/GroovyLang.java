package com.code_intelligence.jazzer.sanitizers;

import com.code_intelligence.jazzer.api.HookType;
import com.code_intelligence.jazzer.api.Jazzer;
import com.code_intelligence.jazzer.api.MethodHook;
import com.code_intelligence.jazzer.sanitizers.utils.ReflectionUtils;

import java.lang.invoke.MethodHandle;

@SuppressWarnings("unused")
public class GroovyLang {
    private static final String GROOVY_PAYLOAD = "@groovy.transform.ASTTest({ assert new jaz.Zer() })a";
    /**
     * Groovy Remote Code Execution
     */
    @MethodHook(
            type = HookType.BEFORE,
            targetClassName = "groovy.lang.GroovyClassLoader",
            targetMethod = "doParseClass",
            targetMethodDescriptor = "(Lgroovy/lang/GroovyCodeSource;)Ljava/lang/Class;"
    )
    public static void parseClassHook(MethodHandle handle, Object thisObject, Object[] args, int hookId) {
        Object codeSource = args[0];
        String scriptText = (String) ReflectionUtils.getFieldValue(codeSource, "scriptText");
        Jazzer.guideTowardsEquality(scriptText, GROOVY_PAYLOAD, hookId);
    }
}
